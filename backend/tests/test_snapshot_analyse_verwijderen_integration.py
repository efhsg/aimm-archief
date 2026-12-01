"""Een snapshot of analyse verwijderen, tegen PostgreSQL en als `aimm_app`.

Risico's: een afhankelijke rij die achterblijft (variant op een ander snapshot, advies, citaat,
beslissing, opdracht), een rij die ten onrechte verdwijnt (losse analyse, snapshot, document,
ander aandeel), een half gewiste analyse na een fout of via een rechtstreekse functieaanroep, een
lopende opdracht die na het wissen nog schrijft, en een run zonder snapshot bij overlap met een
aanmaak. Opzet en controles als eigenaar `aimm_test`; het verwijderen als `aimm_app`.
"""

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_security_delete_integration import _HEADERS, _KEY, _app_url, _dump, _execute, _upload
from test_security_identity import AHOLD, ASML

from aimm.analytics.run_contracts import Run
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.securities.contracts import Security

pytestmark = pytest.mark.integration

_NOW = "2026-11-30T12:00:00+00:00"


class _Dossier:
    """De ID's van de proefanalyses van het eerste aandeel en van het tweede aandeel."""

    def __init__(self, ahold: Security, asml: Security) -> None:
        self.ahold, self.asml = ahold, asml
        self.s1, self.s2, self.asml_snapshot = uuid4(), uuid4(), uuid4()
        self.a, self.b, self.c, self.asml_run = uuid4(), uuid4(), uuid4(), uuid4()
        self.advies_a, self.advies_b = uuid4(), uuid4()
        # Per aanbeveling een onderbouwings- en een aannamecitaat.
        self.citaten_a, self.citaten_b = (uuid4(), uuid4()), (uuid4(), uuid4())
        self.opdracht_b = uuid4()
        self.document = self.los_document = UUID(int=0)


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


def _client(runtime: Runtime) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost")
    return TestClient(build_app(runtime, auth))


@pytest.fixture
def app_runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    """Dezelfde database, maar elke verbinding als `aimm_app`, zoals de dienst `api`."""
    runtime = Runtime(
        Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path / "docs")
    )
    yield runtime
    runtime.dispose()


@pytest.fixture
def app(app_runtime: Runtime) -> TestClient:
    return _client(app_runtime)


def _snapshot(url: str, snapshot_id: UUID, company: UUID, dag: str) -> None:
    _execute(
        url,
        """
        INSERT INTO evidence.snapshots
            (id, company_id, reference_date, catalog_version, outcome, fingerprint,
             snapshot_values, completeness, recorded_at)
        VALUES (:id, :company, :dag, 1, 'volledig', md5(CAST(:id AS text)), '[]',
                '{"outcome": "volledig", "combinations": [], "concepts": []}', :now)
        """,
        id=snapshot_id,
        company=company,
        dag=dag,
        now=_NOW,
    )


def _run(url: str, run_id: UUID, security: UUID, snapshot: UUID, ouder: UUID | None) -> None:
    _execute(
        url,
        """
        INSERT INTO analytics.runs
            (id, security_id, snapshot_id, parent_id, assumptions, resolved_input, output,
             calculation_version, contract_version, input_hash, recorded_at)
        VALUES (:id, :security, :snapshot, :ouder, '{}', '{}', '{}', 8, '1.0',
                CAST(:id AS text), now())
        """,
        id=run_id,
        security=security,
        snapshot=snapshot,
        ouder=ouder,
    )


def _bronnen(document: UUID, citaat: UUID) -> list[dict[str, object]]:
    return [{"document_id": str(document), "positie": 1, "citaat_id": str(citaat)}]


def _advies(
    url: str, advies: UUID, run_id: UUID, documenten: tuple[UUID, UUID], citaten: tuple[UUID, UUID]
) -> None:
    """Per aanbeveling een onderbouwingscitaat op het eerste en een aannamecitaat op het tweede
    document."""
    onderbouwing, aanname = citaten
    _execute(
        url,
        """
        INSERT INTO evidence.citations
            (id, document_id, position, extraction_run, location, text, cited_at)
        VALUES (:onderbouwing, :document, 1, gen_random_uuid(), 'passage 1', 'Proef', :now),
               (:aanname, :aanname_document, 1, gen_random_uuid(), 'passage 1', 'Proef', :now);
        INSERT INTO equity_intelligence.recommendations
            (id, run_id, tijdstip, uitkomst, these, dragende_aannames, tegenbewijs, auteur,
             onderbouwing, aannames)
        VALUES (:advies, :run, :now, 'HOUDEN', 'Proefthese', ARRAY['Proefaanname'],
            'Proeftegenbewijs', 'Proef', CAST(:regels AS jsonb), CAST(:aannames AS jsonb));
        INSERT INTO equity_intelligence.decisions
            (id, run_id, tijdstip, keuze, reden, aanbeveling_id)
        VALUES (gen_random_uuid(), :run, :now, 'HOUDEN', 'Proefreden', :advies)
        """,
        onderbouwing=onderbouwing,
        aanname=aanname,
        document=documenten[0],
        aanname_document=documenten[1],
        advies=advies,
        run=run_id,
        now=_NOW,
        regels=json.dumps(
            [
                {
                    "veld": "these",
                    "tekst": "t",
                    "datum": None,
                    "drempel": None,
                    "bronnen": _bronnen(documenten[0], onderbouwing),
                }
            ]
        ),
        aannames=json.dumps([{"aanname": "a", "bronnen": _bronnen(documenten[1], aanname)}]),
    )


@pytest.fixture
def dossier(runtime: Runtime, test_database_url: str) -> _Dossier:
    """Bij het eerste aandeel A op snapshot 1, A's variant B en losse analyse C op snapshot 2.
    A en B hebben elk een aanbeveling met citaten en een beslissing, B ook een lopende opdracht.
    Het losse document heeft één verwijzing: het onderbouwingscitaat van A. Het tweede aandeel
    heeft een eigen snapshot en analyse."""
    url = test_database_url
    ahold = use_cases.create_security(runtime.securities, AHOLD)
    asml = use_cases.create_security(runtime.securities, ASML)
    d = _Dossier(ahold, asml)
    client = _client(runtime)
    d.document = _upload(client, ahold.id, b"Jaarverslag met passages.\n")
    d.los_document = _upload(client, ahold.id, b"Alleen door A geciteerd.\n")
    _snapshot(url, d.s1, ahold.company_id, "2026-06-30")
    _snapshot(url, d.s2, ahold.company_id, "2026-09-30")
    _snapshot(url, d.asml_snapshot, asml.company_id, "2026-09-30")
    _run(url, d.a, ahold.id, d.s1, None)
    _run(url, d.b, ahold.id, d.s2, d.a)
    _run(url, d.c, ahold.id, d.s2, None)
    _run(url, d.asml_run, asml.id, d.asml_snapshot, None)
    _advies(url, d.advies_a, d.a, (d.los_document, d.document), d.citaten_a)
    _advies(url, d.advies_b, d.b, (d.document, d.document), d.citaten_b)
    _execute(
        url,
        """
        INSERT INTO application.aanbevelingsopdrachten (run_id, id, gestart, status, provider)
        VALUES (:run, :id, :now, 'bezig', 'codex')
        """,
        run=d.b,
        id=d.opdracht_b,
        now=_NOW,
    )
    return d


def _stand(url: str) -> dict[str, set[str]]:
    """Elke rij van de dossierschema's plus de aanbevelingsopdrachten."""
    stand = _dump(url)
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            stand["application.aanbevelingsopdrachten"] = set(
                connection.execute(
                    text("SELECT to_jsonb(t)::text FROM application.aanbevelingsopdrachten t")
                ).scalars()
            )
    finally:
        engine.dispose()
    return stand


def _ids(url: str, sql: str) -> set[UUID]:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return set(connection.execute(text(sql)).scalars())
    finally:
        engine.dispose()


def _weg(before: dict[str, set[str]], after: dict[str, set[str]]) -> dict[str, int]:
    """Per tabel het aantal verdwenen rijen; geen rij mag veranderen of bijkomen."""
    for table, rows in after.items():
        assert rows <= before[table], f"{table}: een rij is veranderd of bijgekomen"
    return {
        table: len(before[table] - after[table]) for table in before if before[table] - after[table]
    }


def _delete(client: TestClient, pad: str, *analyses: UUID) -> Any:
    return client.delete(pad, params={"analyses": [str(a) for a in analyses]}, headers=_HEADERS)


def test_deleting_a_snapshot_takes_its_analyses_and_their_variants(
    dossier: _Dossier, app: TestClient, test_database_url: str
) -> None:
    d, url = dossier, test_database_url
    before = _stand(url)
    pad = f"/api/v1/securities/{d.ahold.id}/snapshots/{d.s1}"

    response = _delete(app, pad, d.a, d.b)

    assert response.status_code == 204, response.text
    assert _weg(before, _stand(url)) == {
        "evidence.snapshots": 1,
        "analytics.runs": 2,
        "equity_intelligence.recommendations": 2,
        "equity_intelligence.decisions": 2,
        "evidence.citations": 4,
        "application.aanbevelingsopdrachten": 1,
    }
    assert _ids(url, "SELECT id FROM analytics.runs") == {d.c, d.asml_run}
    assert _ids(url, "SELECT id FROM evidence.snapshots") == {d.s2, d.asml_snapshot}
    assert app.get(pad, headers=_HEADERS).status_code == 404
    # Een snapshot zonder analyses: een lege bevestiging.
    leeg = uuid4()
    _snapshot(url, leeg, d.ahold.company_id, "2026-10-31")
    assert _delete(app, f"/api/v1/securities/{d.ahold.id}/snapshots/{leeg}").status_code == 204


def test_another_list_or_another_security_refuses_and_changes_nothing(
    dossier: _Dossier, app: TestClient, test_database_url: str
) -> None:
    d, url = dossier, test_database_url
    before = _stand(url)
    eigen = f"/api/v1/securities/{d.ahold.id}"

    onvolledig = _delete(app, f"{eigen}/snapshots/{d.s1}", d.a)

    assert onvolledig.status_code == 409
    assert [a["id"] for a in onvolledig.json()["analyses"]] == [str(d.a), str(d.b)]
    assert _stand(url) == before


def _nieuwe_run(d: _Dossier, snapshot: UUID) -> Run:
    return Run(
        uuid4(), d.ahold.id, snapshot, None, {}, {}, {}, 8, "1.0", "proef", datetime.now(UTC)
    )


_RUNS = "SELECT analytics.delete_runs(:s, CAST(:runs AS uuid[]))"
