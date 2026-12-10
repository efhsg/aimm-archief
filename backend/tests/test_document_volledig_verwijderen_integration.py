"""Een document volledig verwijderen tegen PostgreSQL, als `aimm_app`.

Risico's: een document dat verdwijnt terwijl een keuze, snapshot of citaat het nog gebruikt;
meer verlies dan bevestigd of een bevestigd intrekken dat stil verwijderen wordt; rijen die
achterblijven of bij het andere aandeel of gedeelde bestand verdwijnen; een lopende cijferrun,
keuze of snapshot die na het verwijderen toch iets vastlegt; en een rechtstreekse aanroep of
`DELETE` die een onvolledige verwijdering commit.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_documentcijfers_integration import _LEASE_TEXT, ScriptedReader, _lease, _values
from test_security_delete_integration import _HEADERS, _KEY, _app_url, _dump
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _calendar, _esef

from aimm.application import use_cases, verwijderen
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.contracts import (
    ChoiceInput,
    ObservationInput,
)
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.securities.contracts import Security

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 30, 12, tzinfo=UTC)


@dataclass(frozen=True, slots=True)
class _Opzet:
    """Per aandeel een document met een cijferrun (leasewaarde, opnieuw geleverd) en een
    handmatige, ingetrokken waarneming; bij Ahold ook een ingetrokken keuze op de leasewaarde.
    ASML heeft hetzelfde bestand."""

    ahold: Security
    asml: Security
    document: UUID
    ander: UUID
    lease: UUID


@pytest.fixture
def reader() -> ScriptedReader:
    return ScriptedReader()


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path, reader: ScriptedReader) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(
        Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"), figures=reader
    )
    yield runtime
    runtime.dispose()


@pytest.fixture
def app_runtime(
    test_database_url: str, tmp_path: Path, reader: ScriptedReader
) -> Iterator[Runtime]:
    """Dezelfde database, maar elke verbinding als `aimm_app`, zoals de dienst `api`."""
    runtime = Runtime(
        Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path / "docs"),
        figures=reader,
    )
    yield runtime
    runtime.dispose()


def _client(runtime: Runtime) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost")
    return TestClient(build_app(runtime, auth))


@pytest.fixture
def app(app_runtime: Runtime) -> TestClient:
    return _client(app_runtime)


def _pad(security: Security, document: UUID | None = None) -> str:
    return f"/api/v1/securities/{security.id}/documents" + (f"/{document}" if document else "")


def _document(runtime: Runtime, reader: ScriptedReader, security: Security) -> UUID:
    """Een jaarverslag; de upload leest de tekst en daarna de leasewaarde."""
    reader.script.append(_values(_lease()))
    response = _client(runtime).post(
        _pad(security),
        params={"filename": "proef.txt", "source_type": "jaarverslag"},
        content=_LEASE_TEXT,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code == 201, response.text
    document = UUID(response.json()["id"])
    reader.script.append(_values(_lease()))  # identiek opnieuw geleverd: een herlevering
    response = _client(runtime).post(
        f"{_pad(security, document)}/figures",
        headers=_HEADERS | {"Origin": "http://aimm-test.localhost"},
    )
    assert response.status_code == 202, response.text
    handmatig = use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security.id,
        ObservationInput("netto_omzet", "2025", "1234000000", "EUR", document, 2, "handmatig"),
        _NOW,
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    use_cases.withdraw_observation(
        runtime.securities, runtime.evidence, security.id, handmatig.id, "proef"
    )
    return document


def _lease_id(runtime: Runtime, security: Security) -> UUID:
    with runtime.evidence() as evidence:
        (lease,) = (
            o
            for o in evidence.manual_observations(security.company_id)
            if o.concept == "leasebetalingen"
        )
        return lease.id


def _kies(runtime: Runtime, security: Security, lease: UUID) -> UUID:
    return use_cases.record_choice(
        runtime.securities,
        runtime.evidence,
        security.id,
        ChoiceInput("leasebetalingen", "2025", "document", "proef", str(lease)),
        _NOW,
    ).id


@pytest.fixture
def opzet(runtime: Runtime, reader: ScriptedReader) -> _Opzet:
    ahold = use_cases.create_security(runtime.securities, AHOLD)
    asml = use_cases.create_security(runtime.securities, ASML)
    _calendar(runtime, ahold.id)
    _calendar(runtime, asml.id, "724500TEST0000000001")
    document = _document(runtime, reader, ahold)
    ander = _document(runtime, reader, asml)
    # Een latere filing wijkt af van de leasewaarde uit het document: een conflict, te kiezen.
    _esef(
        runtime, ahold.id, filing=("26", "2026-04-01 10:00:00"),
        PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities="1000",
    )  # fmt: skip
    lease = _lease_id(runtime, ahold)
    keuze = _kies(runtime, ahold, lease)
    use_cases.withdraw_choice(runtime.securities, runtime.evidence, ahold.id, keuze, "proef")
    return _Opzet(ahold, asml, document, ander, lease)


def _gevolgen(client: TestClient, security: Security, document: UUID) -> dict[str, Any]:
    response = client.get(_pad(security), headers=_HEADERS)
    assert response.status_code == 200, response.text
    (gevonden,) = (d for d in response.json() if d["id"] == str(document))
    gevolgen: dict[str, Any] = gevonden["gevolgen"]
    return gevolgen


def _verwijder(
    client: TestClient, security: Security, document: UUID, gevolgen: dict[str, Any] | None
) -> Any:
    params = (
        {}
        if gevolgen is None
        else {k: gevolgen[k] for k in ("uitkomst", "waarnemingen", "ingetrokken_keuzes")}
    )
    return client.delete(_pad(security, document), params=params, headers=_HEADERS)


def _weg(before: dict[str, set[str]], after: dict[str, set[str]]) -> dict[str, int]:
    """Per tabel het aantal verdwenen rijen; geen rij mag veranderen of bijkomen."""
    for table, rows in after.items():
        assert rows <= before[table], f"{table}: een rij is veranderd of bijgekomen"
    return {t: len(before[t] - after[t]) for t in before if before[t] - after[t]}


def _rijen(url: str, sql: str, **params: object) -> int:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return int(connection.execute(text(sql), params).scalar_one())
    finally:
        engine.dispose()


def _bestanden(tmp_path: Path) -> list[Path]:
    return sorted(p for p in (tmp_path / "docs").rglob("*") if p.is_file())


def test_zonder_tegenhouder_weigert_te_weinig_bevestiging_en_wist_daarna_alles_erop(
    opzet: _Opzet, app: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    url = test_database_url
    gevolgen = _gevolgen(app, opzet.ahold, opzet.document)
    assert gevolgen == {
        "uitkomst": "verwijderen",
        "waarnemingen": 2,
        "ingetrokken_keuzes": 1,
        "tegenhouders": [],
    }
    voor = _dump(url)
    bestanden = _bestanden(tmp_path)
    ander = _gevolgen(app, opzet.asml, opzet.ander)
    assert ander["waarnemingen"] > 0
    for bevestigd in (gevolgen | {"waarnemingen": 1},):
        response = _verwijder(app, opzet.ahold, opzet.document, bevestigd)
        assert response.status_code == 409, bevestigd
        assert response.json()["gevolgen"] == gevolgen
    assert _dump(url) == voor

    assert _verwijder(app, opzet.ahold, opzet.document, gevolgen).status_code == 204

    weg = _weg(voor, _dump(url))
    assert weg.pop("evidence.document_passages") > 0
    assert weg == {
        "evidence.documents": 1,
        "evidence.document_extractions": 1,
        "evidence.figure_runs": 2,
        "evidence.figure_redeliveries": 1,
        "evidence.manual_observations": gevolgen["waarnemingen"],
        "evidence.observation_withdrawals": 1,
        "evidence.choices": gevolgen["ingetrokken_keuzes"],
        "evidence.choice_withdrawals": 1,
        # Het citaat van de handmatige waarneming gaat mee (documentketen 2b).
        "evidence.citations": 1,
    }
    # Het andere aandeel houdt zijn document met cijferruns, waarnemingen en het gedeelde bestand.
    assert _gevolgen(app, opzet.asml, opzet.ander) == ander
    assert _bestanden(tmp_path) == bestanden
    assert app.get(_pad(opzet.asml, opzet.ander), headers=_HEADERS).content == _LEASE_TEXT
    assert _verwijder(app, opzet.ahold, opzet.document, gevolgen).status_code == 404


def _tegenhouder(
    soort: str, opzet: _Opzet, runtime: Runtime, url: str
) -> tuple[list[dict[str, object]], Callable[[], None]]:
    """Maak een tegenhouder van deze soort; geeft de verwachte velden en het wegnemen."""
    ahold = opzet.ahold
    if soort == "snapshot":
        # Het snapshot neemt de gekozen leasewaarde op; na intrekken van de keuze blijft het.
        keuze = _kies(runtime, ahold, opzet.lease)
        snapshot = use_cases.make_snapshot(
            runtime.securities, runtime.evidence, ahold.id, _NOW.date(), _NOW
        ).snapshot
        # Spec 34: de gekozen documentwaarde (oorsprong is de waarneming) is beschikbaar op
        # de toevoegdatum van haar document, dat geen publicatiedatum heeft.
        with runtime.evidence() as evidence:
            (document,) = (d for d in evidence.documents(ahold.id) if d.id == opzet.document)
        (lease,) = (
            v
            for v in snapshot.values
            if v.concept == "leasebetalingen" and v.period is not None and v.period.label == "2025"
        )
        assert [s.available_on for s in lease.sources if s.source == "document"] == [
            document.added_at.astimezone(LOKALE_ZONE).date()
        ], lease
        use_cases.withdraw_choice(runtime.securities, runtime.evidence, ahold.id, keuze, "p")

        def snapshot_weg() -> None:
            verwijderen.snapshot_verwijderen(runtime.dossier, ahold.id, snapshot.id, frozenset())

        return [{"peildatum": _NOW.date().isoformat()}], snapshot_weg
    raise AssertionError(soort)


@pytest.mark.parametrize("soort", ["snapshot"])
def test_een_tegenhouder_trekt_in_en_na_wegnemen_volgt_verwijderen(
    soort: str, opzet: _Opzet, runtime: Runtime, app: TestClient, test_database_url: str
) -> None:
    url = test_database_url
    velden, wegnemen = _tegenhouder(soort, opzet, runtime, url)
    gevolgen = _gevolgen(app, opzet.ahold, opzet.document)
    assert gevolgen["uitkomst"] == "intrekken"
    leeg = {"begrip": None, "periode": None, "peildatum": None, "analysenummer": None}
    assert [{k: v for k, v in t.items() if k != "id"} for t in gevolgen["tegenhouders"]] == [
        {"soort": soort, **leeg, **veld} for veld in velden
    ]
    voor = _dump(url)

    eerste = _verwijder(app, opzet.ahold, opzet.document, gevolgen)
    tweede = _verwijder(app, opzet.ahold, opzet.document, None)

    assert (eerste.status_code, tweede.status_code) == (200, 200)
    assert eerste.json()["tegenhouders"] == gevolgen["tegenhouders"]
    assert eerste.json()["withdrawn_at"] == tweede.json()["withdrawn_at"] is not None
    na = _dump(url)
    assert na.pop("evidence.document_withdrawals") - voor.pop("evidence.document_withdrawals")
    assert _weg(voor, na) == {}

    wegnemen()
    actueel = _gevolgen(app, opzet.ahold, opzet.document)
    assert (actueel["uitkomst"], actueel["tegenhouders"]) == ("verwijderen", [])
    if soort == "snapshot":
        # Het laatste snapshot viel weg: een bevestiging om in te trekken verwijdert niet.
        stand = _dump(url)
        weigering = _verwijder(
            app, opzet.ahold, opzet.document, actueel | {"uitkomst": "intrekken"}
        )
        assert (weigering.status_code, weigering.json()["gevolgen"]) == (409, actueel)
        assert _dump(url) == stand
    assert _verwijder(app, opzet.ahold, opzet.document, actueel).status_code == 204
    assert (
        _rijen(url, "SELECT count(*) FROM evidence.documents WHERE id = :id", id=opzet.document)
        == 0
    )
