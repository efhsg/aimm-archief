"""Een snapshot of analyse verwijderen, tegen PostgreSQL en als `aimm_app`.

Risico's: een afhankelijke rij die achterblijft (variant op een ander snapshot, advies, citaat,
beslissing, opdracht), een rij die ten onrechte verdwijnt (losse analyse, snapshot, document,
ander aandeel), een half gewiste analyse na een fout of via een rechtstreekse functieaanroep, een
lopende opdracht die na het wissen nog schrijft, en een run zonder snapshot bij overlap met een
aanmaak. Opzet en controles als eigenaar `aimm_test`; het verwijderen als `aimm_app`.
"""

import json
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from test_security_delete_integration import _HEADERS, _KEY, _app_url, _dump, _execute, _upload
from test_security_identity import AHOLD, ASML

from aimm.analytics.adapters.postgres import PostgresRunStore
from aimm.analytics.run_contracts import Run, RunBronOntbreektError
from aimm.application import aanbevelingsopdracht, use_cases, verwijderen
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.analysis_read import AnalysisNotFoundError
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import HeadlessReading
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


def test_deleting_an_analysis_takes_its_variant_and_dependents_only(
    dossier: _Dossier, app: TestClient, test_database_url: str
) -> None:
    d, url = dossier, test_database_url
    before = _stand(url)
    pad = f"/api/v1/securities/{d.ahold.id}/analyses/{d.a}"

    response = _delete(app, pad, d.a, d.b)

    assert response.status_code == 204, response.text
    assert _weg(before, _stand(url)) == {
        "analytics.runs": 2,
        "equity_intelligence.recommendations": 2,
        "equity_intelligence.decisions": 2,
        "evidence.citations": 4,
        "application.aanbevelingsopdrachten": 1,
    }
    assert _ids(url, "SELECT id FROM analytics.runs") == {d.c, d.asml_run}
    assert _ids(url, "SELECT id FROM evidence.snapshots") == {d.s1, d.s2, d.asml_snapshot}
    # Het document met alleen het gewiste citaat blijft staan en is daarna zelf te verwijderen.
    assert d.los_document in _ids(url, "SELECT id FROM evidence.documents")
    document = f"/api/v1/securities/{d.ahold.id}/documents/{d.los_document}"
    bevestigd: dict[str, str | int] = {
        "uitkomst": "verwijderen",
        "waarnemingen": 0,
        "ingetrokken_keuzes": 0,
    }
    assert app.delete(document, params=bevestigd, headers=_HEADERS).status_code == 204
    assert d.los_document not in _ids(url, "SELECT id FROM evidence.documents")
    assert app.get(pad, headers=_HEADERS).status_code == 404
    assert _delete(app, pad, d.a, d.b).status_code == 404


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
    analyse = _delete(app, f"{eigen}/analyses/{d.a}", d.a)
    vreemde_run = _delete(app, f"{eigen}/analyses/{d.asml_run}", d.asml_run)
    vreemd_snapshot = _delete(app, f"{eigen}/snapshots/{d.asml_snapshot}", d.asml_run)
    onbekend = _delete(app, f"/api/v1/securities/{uuid4()}/analyses/{d.a}", d.a, d.b)

    assert onvolledig.status_code == analyse.status_code == 409
    for antwoord in (onvolledig, analyse):
        assert [a["id"] for a in antwoord.json()["analyses"]] == [str(d.a), str(d.b)]
        assert [a["nummer"] for a in antwoord.json()["analyses"]] == [1, 2]
    assert vreemde_run.status_code == vreemd_snapshot.status_code == onbekend.status_code == 404
    assert _stand(url) == before


def test_a_running_order_of_a_deleted_variant_writes_nothing_and_searches_no_more(
    dossier: _Dossier, runtime: Runtime, app: TestClient, test_database_url: str
) -> None:
    d, url = dossier, test_database_url
    opdracht = Aanbevelingsopdracht(
        d.b, d.opdracht_b, datetime.fromisoformat(_NOW), "bezig", None, "codex"
    )
    assert (
        _delete(app, f"/api/v1/securities/{d.ahold.id}/analyses/{d.a}", d.a, d.b).status_code == 204
    )
    na = _stand(url)

    # Een extra zoekbeurt start niet meer: de opdracht is met haar run gewist.
    gestart = use_cases.start_aanbeveling_report_search(
        runtime.dossier, d.ahold.id, opdracht, "codex", datetime.now(UTC), extra=True
    )
    # Het advies van de lopende beurt: geen advies, citaat of status.
    advies = AanbevelingInput("HOUDEN", "These", ("Aanname",), "Tegenbewijs", "AIMM")
    with pytest.raises(AnalysisNotFoundError):
        aanbeveling_vastleggen(runtime.dossier, d.b, advies, opdracht_id=d.opdracht_b, passages={})
    # De opdracht zelf stopt vóór elke zoekbeurt of adviesbeurt.
    aangeroepen: list[str] = []

    class Schrijver:
        provider = "codex"

        def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
            aangeroepen.append("advies")
            raise AssertionError

    aanbevelingsopdracht.uitvoer(
        runtime.dossier, opdracht, Schrijver(), lambda extra: aangeroepen.append(f"zoek {extra}")
    )

    assert gestart is None
    assert aangeroepen == []
    assert _stand(url) == na


def _app_session(url: str) -> tuple[Engine, Session]:
    engine = create_engine(_app_url(url), hide_parameters=True)
    return engine, Session(engine)


def _nieuwe_run(d: _Dossier, snapshot: UUID) -> Run:
    return Run(
        uuid4(), d.ahold.id, snapshot, None, {}, {}, {}, 8, "1.0", "proef", datetime.now(UTC)
    )


def test_creating_a_run_on_a_snapshot_being_deleted_never_leaves_a_run_without_snapshot(
    dossier: _Dossier, app_runtime: Runtime, test_database_url: str
) -> None:
    """Beide volgordes bij overlap. Wissen eerst: de aanmaak faalt. Aanmaak eerst: het wissen
    weigert met de actuele lijst; bevestigd met die lijst gaat de run mee."""
    d, url = dossier, test_database_url

    # Wissen eerst: de aanmaak las het snapshot al, het wissen commit, dan de INSERT.
    engine, session = _app_session(url)
    try:
        with pytest.raises(RunBronOntbreektError), session.begin():
            PostgresEvidenceStore(session).snapshot(d.s1)
            verwijderen.snapshot_verwijderen(
                app_runtime.dossier, d.ahold.id, d.s1, frozenset({d.a, d.b})
            )
            PostgresRunStore(session).add(_nieuwe_run(d, d.s1))
    finally:
        session.close()
        engine.dispose()
    assert d.s1 not in _ids(url, "SELECT id FROM evidence.snapshots")
    assert _ids(url, "SELECT id FROM analytics.runs") == {d.c, d.asml_run}

    # Aanmaak eerst: de run staat nog open als het wissen van snapshot 2 begint.
    nieuw = _nieuwe_run(d, d.s2)
    fouten: list[BaseException] = []

    def wis() -> None:
        try:
            verwijderen.snapshot_verwijderen(
                app_runtime.dossier, d.ahold.id, d.s2, frozenset({d.c})
            )
        except BaseException as error:
            fouten.append(error)

    before = _stand(url)
    engine, session = _app_session(url)
    try:
        with session.begin():
            PostgresRunStore(session).add(nieuw)
            thread = threading.Thread(target=wis)
            thread.start()
            time.sleep(1)
        thread.join(timeout=30)
    finally:
        session.close()
        engine.dispose()
    assert not thread.is_alive()
    [fout] = fouten
    assert isinstance(fout, verwijderen.AnalysesGewijzigdError)
    assert {a.id for a in fout.analyses} == {d.c, nieuw.id}
    na = _stand(url)
    assert _weg(na, before) == {"analytics.runs": 1}  # alleen de nieuwe run kwam erbij
    assert nieuw.id in _ids(url, "SELECT id FROM analytics.runs WHERE snapshot_id IS NOT NULL")

    verwijderen.snapshot_verwijderen(
        app_runtime.dossier, d.ahold.id, d.s2, frozenset({d.c, nieuw.id})
    )
    assert _ids(url, "SELECT id FROM analytics.runs") == {d.asml_run}
    assert (
        _ids(
            url,
            "SELECT r.id FROM analytics.runs r "
            "WHERE NOT EXISTS (SELECT 1 FROM evidence.snapshots s WHERE s.id = r.snapshot_id)",
        )
        == set()
    )


def test_a_repeated_creation_overlapping_a_deletion_finds_its_run_or_fails_as_not_found(
    dossier: _Dossier, app_runtime: Runtime, test_database_url: str
) -> None:
    """Herhaalde aanmaak (zelfde ouder en snapshot als A): zonder wissen komt A terug. Commit het
    wissen van snapshot 1 tussen de deduplicerende INSERT en het opzoeken van A, dan faalt de
    aanmaak als niet-gevonden (HTTP 404) en blijft er geen run zonder snapshot."""
    d, url = dossier, test_database_url
    herhaald = Run(
        uuid4(), d.ahold.id, d.s1, None, {}, {}, {}, 8, "1.0", str(d.a), datetime.now(UTC)
    )
    engine, session = _app_session(url)
    try:
        with session.begin():
            made = PostgresRunStore(session).add(herhaald)
        assert (made.created, made.run.id) == (False, d.a)

        uitvoeren = session.execute

        def wis_na_insert(statement: Any, *args: Any, **kwargs: Any) -> Any:
            resultaat = uitvoeren(statement, *args, **kwargs)
            if "INSERT INTO analytics.runs" in str(statement):
                verwijderen.snapshot_verwijderen(
                    app_runtime.dossier, d.ahold.id, d.s1, frozenset({d.a, d.b})
                )
            return resultaat

        session.execute = wis_na_insert  # type: ignore[method-assign]
        with pytest.raises(RunBronOntbreektError), session.begin():
            PostgresRunStore(session).add(herhaald)
    finally:
        session.close()
        engine.dispose()
    assert d.s1 not in _ids(url, "SELECT id FROM evidence.snapshots")
    assert _ids(url, "SELECT id FROM analytics.runs") == {d.c, d.asml_run}


def test_a_failure_in_the_last_module_deletes_nothing(
    dossier: _Dossier,
    app_runtime: Runtime,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    d, url = dossier, test_database_url
    before = _stand(url)

    def failing(self: PostgresEvidenceStore, company_id: UUID, snapshot_id: UUID) -> bool:
        raise RuntimeError("opgewekte fout")

    monkeypatch.setattr(PostgresEvidenceStore, "delete_snapshot", failing)
    with pytest.raises(RuntimeError, match="opgewekte fout"):
        verwijderen.snapshot_verwijderen(
            app_runtime.dossier, d.ahold.id, d.s1, frozenset({d.a, d.b})
        )

    assert _stand(url) == before


_EI = "SELECT * FROM equity_intelligence.delete_analyses(:s, CAST(:runs AS uuid[]))"
_RUNS = "SELECT analytics.delete_runs(:s, CAST(:runs AS uuid[]))"
_CITATEN = "SELECT evidence.delete_citations(:s, CAST(:citaten AS uuid[]))"
_SNAPSHOT = "SELECT evidence.delete_snapshot(:c, :snapshot)"


def test_direct_calls_or_deletes_cannot_commit_an_incomplete_deletion(
    dossier: _Dossier, test_database_url: str
) -> None:
    """Als `aimm_app`: elke onvolledige combinatie van de functies faalt en wijzigt niets; een
    rechtstreekse DELETE op de tabellen ook. Alleen de volledige combinatie wist."""
    d, url = dossier, test_database_url
    before = _stand(url)
    a: dict[str, object] = {"s": d.ahold.id, "runs": [d.a]}
    ab: dict[str, object] = {"s": d.ahold.id, "runs": [d.a, d.b]}
    citaten = {"s": d.ahold.id, "citaten": [*d.citaten_a, *d.citaten_b]}
    snapshot: dict[str, object] = {"c": d.ahold.company_id, "snapshot": d.s1}
    engine = create_engine(_app_url(url), hide_parameters=True)

    def refused(*steps: tuple[str, dict[str, object]]) -> None:
        with pytest.raises(DBAPIError), engine.begin() as connection:
            for statement, params in steps:
                connection.execute(text(statement), params)
        assert _stand(url) == before

    try:
        for table in (
            "analytics.runs",
            "evidence.snapshots",
            "evidence.citations",
            "equity_intelligence.recommendations",
            "equity_intelligence.decisions",
        ):
            with engine.begin() as connection, pytest.raises(DBAPIError) as error:
                connection.execute(text(f"DELETE FROM {table}"))  # noqa: S608 — vaste lijst
            assert "permission denied" in str(error.value), table
        assert _stand(url) == before

        refused((_EI, ab))  # adviezen zonder hun runs
        refused((_EI, ab), (_RUNS, ab))  # runs zonder de citaten van hun adviezen
        refused((_RUNS, ab))  # runs met adviezen
        refused((_EI, a), (_RUNS, a), (_CITATEN, {"s": d.ahold.id, "citaten": list(d.citaten_a)}))
        refused((_CITATEN, citaten))  # citaten die een advies nog gebruikt
        refused((_SNAPSHOT, snapshot))  # een snapshot met analyses
        refused(
            (_EI, ab), (_RUNS, ab), (_CITATEN, citaten), (_SNAPSHOT, {**snapshot, "snapshot": d.s2})
        )

        with engine.begin() as connection:
            for statement, params in (
                (_EI, ab),
                (_RUNS, ab),
                (_CITATEN, citaten),
                (_SNAPSHOT, snapshot),
            ):
                connection.execute(text(statement), params)
    finally:
        engine.dispose()
    assert _ids(url, "SELECT id FROM analytics.runs") == {d.c, d.asml_run}
    assert _ids(url, "SELECT id FROM evidence.snapshots") == {d.s2, d.asml_snapshot}
