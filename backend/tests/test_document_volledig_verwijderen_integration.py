"""Een document volledig verwijderen tegen PostgreSQL, als `aimm_app`.

Risico's: een document dat verdwijnt terwijl een keuze, snapshot of citaat het nog gebruikt;
meer verlies dan bevestigd of een bevestigd intrekken dat stil verwijderen wordt; rijen die
achterblijven of bij het andere aandeel of gedeelde bestand verdwijnen; een lopende cijferrun,
keuze of snapshot die na het verwijderen toch iets vastlegt; en een rechtstreekse aanroep of
`DELETE` die een onvolledige verwijdering commit.
"""

import json
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session
from test_documentcijfers_integration import _LEASE_TEXT, ScriptedReader, _lease, _values
from test_security_delete_integration import _HEADERS, _KEY, _app_url, _dump
from test_security_identity import AHOLD, ASML
from test_snapshot_analyse_verwijderen_integration import _advies, _run, _snapshot
from test_waarneming_integration import _calendar

from aimm.application import use_cases, verwijderen
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import prepare_document
from aimm.evidence.contracts import (
    ChoiceInput,
    DocumentUpload,
    InvalidChoiceError,
    ObservationInput,
)
from aimm.securities.contracts import Security

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 30, 12, tzinfo=UTC)
_TABELLEN = (
    "documents",
    "document_origins",
    "document_withdrawals",
    "figure_runs",
    "manual_observations",
    "observation_withdrawals",
    "choices",
    "choice_withdrawals",
)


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
            if o.concept == "leaseaflossingen"
        )
        return lease.id


def _kies(runtime: Runtime, security: Security, lease: UUID) -> UUID:
    return use_cases.record_choice(
        runtime.securities,
        runtime.evidence,
        security.id,
        ChoiceInput("leaseaflossingen", "2025-Q1", "document", "proef", str(lease)),
        _NOW,
    ).id


@pytest.fixture
def opzet(runtime: Runtime, reader: ScriptedReader) -> _Opzet:
    ahold = use_cases.create_security(runtime.securities, AHOLD)
    asml = use_cases.create_security(runtime.securities, ASML)
    for security in (ahold, asml):
        _calendar(runtime, security.id)
    document = _document(runtime, reader, ahold)
    ander = _document(runtime, reader, asml)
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
    te_laag = (
        None,
        gevolgen | {"uitkomst": "intrekken"},
        gevolgen | {"waarnemingen": 1},
        gevolgen | {"ingetrokken_keuzes": 0},
    )
    for bevestigd in te_laag:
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
    }
    # Het andere aandeel houdt zijn document met cijferruns, waarnemingen en het gedeelde bestand.
    assert _gevolgen(app, opzet.asml, opzet.ander) == ander
    assert _bestanden(tmp_path) == bestanden
    assert app.get(_pad(opzet.asml, opzet.ander), headers=_HEADERS).content == _LEASE_TEXT
    assert _verwijder(app, opzet.ahold, opzet.document, gevolgen).status_code == 404


def test_een_gestarte_cijferrun_legt_na_verwijderen_niets_vast(
    opzet: _Opzet,
    runtime: Runtime,
    app: TestClient,
    reader: ScriptedReader,
    test_database_url: str,
) -> None:
    run = use_cases.start_figure_run(
        runtime.evidence, opzet.ahold.id, opzet.document, "claude", _NOW
    )
    gevolgen = _gevolgen(app, opzet.ahold, opzet.document)
    assert _verwijder(app, opzet.ahold, opzet.document, gevolgen).status_code == 204
    voor = _dump(test_database_url)

    reader.script.append(_values(_lease()))
    afgerond = use_cases.run_figure_run(
        runtime.securities,
        runtime.evidence,
        runtime.figure_reader,
        opzet.ahold.id,
        opzet.document,
        run.id,
        lambda: datetime.now(UTC),
        recovery=runtime.figure_run_recovery,
    )

    assert afgerond is None
    assert _dump(test_database_url) == voor


def _tegenhouder(
    soort: str, opzet: _Opzet, runtime: Runtime, url: str
) -> tuple[list[dict[str, object]], Callable[[], None]]:
    """Maak een tegenhouder van deze soort; geeft de verwachte velden en het wegnemen."""
    ahold = opzet.ahold
    if soort == "keuze":
        keuze = _kies(runtime, ahold, opzet.lease)

        def intrekken() -> None:
            use_cases.withdraw_choice(runtime.securities, runtime.evidence, ahold.id, keuze, "p")

        return [{"begrip": "leaseaflossingen", "periode": "2025-Q1"}], intrekken
    if soort == "snapshot":
        # Het snapshot neemt de gekozen leasewaarde op; na intrekken van de keuze blijft het.
        keuze = _kies(runtime, ahold, opzet.lease)
        snapshot = use_cases.make_snapshot(
            runtime.securities, runtime.evidence, ahold.id, _NOW.date(), _NOW
        ).snapshot
        use_cases.withdraw_choice(runtime.securities, runtime.evidence, ahold.id, keuze, "p")

        def snapshot_weg() -> None:
            verwijderen.snapshot_verwijderen(runtime.dossier, ahold.id, snapshot.id, frozenset())

        return [{"peildatum": _NOW.date().isoformat()}], snapshot_weg
    snapshot_id, run = uuid4(), uuid4()
    _snapshot(url, snapshot_id, ahold.company_id, "2026-09-30")
    _run(url, run, ahold.id, snapshot_id, None)
    _advies(url, uuid4(), run, (opzet.document, opzet.document), (uuid4(), uuid4()))

    def analyse_weg() -> None:
        verwijderen.analyse_verwijderen(runtime.dossier, ahold.id, run, frozenset({run}))

    return [{"analysenummer": 1}] * 2, analyse_weg


@pytest.mark.parametrize("soort", ["keuze", "snapshot", "citaat"])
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


def _wacht_op_een_lock(url: str) -> None:
    """Tot een andere transactie op een rijlock wacht (hooguit vijf seconden)."""
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if _rijen(url, "SELECT count(*) FROM pg_locks WHERE NOT granted"):
            return
        time.sleep(0.05)


def _snapshot_met_bron(
    url: str, company: UUID, waarneming: UUID, vastgelegd: threading.Event
) -> UUID:
    """Als aimm_app een snapshot dat de waarneming zonder keuze opneemt (zoals bij een
    documentwaarde die een leverancierswaarde bevestigt); de transactie blijft open tot
    iemand op een lock wacht."""
    snapshot = uuid4()
    waarde = {
        "concept": "leaseaflossingen",
        "sources": [{"source": "document", "origin": str(waarneming)}],
    }
    engine = create_engine(_app_url(url), hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO evidence.snapshots (id, company_id, reference_date, "
                    "catalog_version, outcome, fingerprint, snapshot_values, completeness, "
                    "recorded_at) VALUES (:id, :company, '2026-11-30', 1, 'onvolledig', "
                    "CAST(:id AS text), CAST(:waarden AS jsonb), '{}', now())"
                ),
                {"id": snapshot, "company": company, "waarden": json.dumps([waarde])},
            )
            vastgelegd.set()
            _wacht_op_een_lock(url)
    finally:
        engine.dispose()
    return snapshot


@pytest.mark.parametrize("eerst", ["tegenhouder", "verwijderen"])
@pytest.mark.parametrize("soort", ["keuze", "snapshot"])
def test_bij_overlap_wint_wat_eerst_is_vastgelegd(  # noqa: PLR0913, PLR0917 — fixtures
    soort: str,
    eerst: str,
    opzet: _Opzet,
    app_runtime: Runtime,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    """Wie eerst vastlegt, houdt zijn transactie open tot de ander op de documentlock wacht."""
    url = test_database_url
    runtime = app_runtime
    uitkomsten: dict[str, object] = {}
    vastgelegd = threading.Event()
    if soort == "keuze" or eerst == "verwijderen":
        methode = "add_choice" if eerst == "tegenhouder" else "delete_document"
        origineel = getattr(PostgresEvidenceStore, methode)

        def vast_en_wacht(store: PostgresEvidenceStore, *args: object) -> object:
            gedaan = origineel(store, *args)
            vastgelegd.set()
            _wacht_op_een_lock(url)
            return gedaan

        monkeypatch.setattr(PostgresEvidenceStore, methode, vast_en_wacht)

    def tegenhouder() -> None:
        try:
            if soort == "keuze":
                uitkomsten["tegenhouder"] = _kies(runtime, opzet.ahold, opzet.lease)
            else:
                uitkomsten["tegenhouder"] = _snapshot_met_bron(
                    url, opzet.ahold.company_id, opzet.lease, vastgelegd
                )
        except (InvalidChoiceError, IntegrityError) as error:
            uitkomsten["tegenhouder"] = error

    def verwijder() -> None:
        uitkomsten["verwijderen"] = verwijderen.document_verwijderen(
            runtime.dossier,
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            opzet.ahold.id,
            opzet.document,
            verwijderen.Bevestiging("verwijderen", 2, 1),
        )

    volgorde = (tegenhouder, verwijder) if eerst == "tegenhouder" else (verwijder, tegenhouder)
    eerste, tweede = (threading.Thread(target=f) for f in volgorde)
    eerste.start()
    assert vastgelegd.wait(30)
    tweede.start()
    eerste.join(30)
    tweede.join(30)

    document = "SELECT count(*) FROM evidence.documents WHERE id = :id"
    if eerst == "tegenhouder":
        ingetrokken = uitkomsten["verwijderen"]
        assert isinstance(ingetrokken, verwijderen.Ingetrokken)
        assert [t.id for t in ingetrokken.tegenhouders] == [uitkomsten["tegenhouder"]]
        assert _rijen(url, document, id=opzet.document) == 1
    else:
        assert uitkomsten["verwijderen"] is None
        fout = uitkomsten["tegenhouder"]
        if soort == "keuze":
            assert isinstance(fout, InvalidChoiceError)
        else:
            assert isinstance(fout, IntegrityError) and "document_source" in str(fout)
        assert _rijen(url, document, id=opzet.document) == 0
        assert _rijen(url, "SELECT count(*) FROM evidence.snapshots") == 0
        actief = (
            "SELECT count(*) FROM evidence.choices c WHERE c.company_id = :c AND NOT EXISTS "
            "(SELECT 1 FROM evidence.choice_withdrawals w WHERE w.choice_id = c.id)"
        )
        assert _rijen(url, actief, c=opzet.ahold.company_id) == 0


def test_een_keuze_ingetrokken_tijdens_de_beslissing_geeft_409_zonder_wijziging(
    opzet: _Opzet,
    runtime: Runtime,
    app: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    """Erwin bevestigde de gevolgen van vóór een nieuwe keuze; die keuze wordt ingetrokken
    precies tussen de telling en de toets op tegenhouders (R2-F1)."""
    url = test_database_url
    bevestigd = _gevolgen(app, opzet.ahold, opzet.document)
    keuze = _kies(runtime, opzet.ahold, opzet.lease)
    origineel = Session.execute
    tellingen: list[int] = []

    def na_de_telling(session: Session, statement: Any, *args: Any, **kwargs: Any) -> Any:
        resultaat = origineel(session, statement, *args, **kwargs)
        if "evidence.choice_withdrawals w ON" in str(statement) and not tellingen:
            tellingen.append(1)
            # Een andere sessie trekt in en commit; de documentlock houdt dat niet tegen.
            use_cases.withdraw_choice(
                runtime.securities, runtime.evidence, opzet.ahold.id, keuze, "elders"
            )
        return resultaat

    voor = _dump(url)
    monkeypatch.setattr(Session, "execute", na_de_telling)
    response = _verwijder(app, opzet.ahold, opzet.document, bevestigd)
    monkeypatch.undo()

    assert tellingen == [1]
    actueel = bevestigd | {"ingetrokken_keuzes": bevestigd["ingetrokken_keuzes"] + 1}
    assert (response.status_code, response.json()["gevolgen"]) == (409, actueel)
    na = _dump(url)
    assert na.pop("evidence.choice_withdrawals") - voor.pop("evidence.choice_withdrawals")
    assert _weg(voor, na) == {}
    assert _rijen(url, "SELECT count(*) FROM evidence.choices WHERE id = :id", id=keuze) == 1
    assert _verwijder(app, opzet.ahold, opzet.document, actueel).status_code == 204


def test_rechtstreeks_wissen_of_een_ander_aandeel_wijzigt_niets(
    opzet: _Opzet, runtime: Runtime, app: TestClient, test_database_url: str
) -> None:
    url = test_database_url
    _kies(runtime, opzet.ahold, opzet.lease)
    voor = _dump(url)
    engine = create_engine(_app_url(url), hide_parameters=True)
    params = {
        "security": opzet.ahold.id,
        "document": opzet.document,
        "ander": opzet.ander,
        "waarnemingen": 9,
        "keuzes": 9,
    }
    functie = "SELECT * FROM evidence.delete_document(:security, :{}, :waarnemingen, :keuzes)"
    try:
        # Met een tegenhouder weigert de functie.
        with pytest.raises(DBAPIError, match="nog gebruikt"), engine.begin() as connection:
            connection.execute(text(functie.format("document")), params)
        # Meer verlies dan bevestigd: niets terug en niets gewist.
        with engine.begin() as connection:
            assert not connection.execute(
                text(functie.format("ander")),
                params | {"security": opzet.asml.id, "waarnemingen": 0},
            ).all()
        # Een fout na de aanroep draait alles terug.
        with pytest.raises(RuntimeError), engine.begin() as connection:
            (gewist,) = connection.execute(
                text(functie.format("ander")), params | {"security": opzet.asml.id}
            ).all()
            assert gewist
            raise RuntimeError("opgewekte fout")
        with pytest.raises(DBAPIError, match="permission denied"), engine.begin() as connection:
            connection.execute(text("DELETE FROM evidence.documents WHERE id = :ander"), params)
        rechten = [
            _rijen(url, f"SELECT has_table_privilege('aimm_app', 'evidence.{t}', 'DELETE')::int")
            for t in _TABELLEN
        ]
    finally:
        engine.dispose()
    # Het document van ASML via Ahold, en dat van Ahold via ASML.
    vreemd = (
        _verwijder(
            app,
            opzet.ahold,
            opzet.ander,
            {"uitkomst": "verwijderen", "waarnemingen": 9, "ingetrokken_keuzes": 9},
        ),
        _verwijder(app, opzet.asml, opzet.document, None),
    )

    assert rechten == [0] * len(_TABELLEN)
    assert [r.status_code for r in vreemd] == [404, 404]
    assert _dump(url) == voor


@pytest.mark.parametrize("test_database_url", ["0032"], indirect=True)
@pytest.mark.schema_wijziging
def test_een_database_op_0032_krijgt_bij_upgrade_de_toets_op_bevestigd_verlies(
    runtime: Runtime, app: TestClient, test_database_url: str
) -> None:
    url = test_database_url
    # Oud schema vullen via zijn eigen SQL-contract; de huidige adapter vereist 0034.
    ahold = use_cases.create_security(runtime.securities, AHOLD)
    document_id = uuid4()
    document = prepare_document(DocumentUpload("oud.txt", "text/plain", b"Oude bron", "statistiek"))
    storage_ref = runtime.document_storage.store(document)
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                INSERT INTO evidence.documents
                    (id, security_id, filename, media_type, size_bytes, sha256,
                     storage_ref, added_at, source_type)
                VALUES (:id, :security, 'oud.txt', 'text/plain', :size, :sha,
                        :ref, :now, 'statistiek')
            """),
                {
                    "id": document_id,
                    "security": ahold.id,
                    "size": len(document.content),
                    "sha": document.sha256,
                    "ref": storage_ref,
                    "now": _NOW,
                },
            )
            for _ in range(2):
                connection.execute(
                    text("""
                    INSERT INTO evidence.manual_observations
                        (id, company_id, concept, period_kind, period_label, period_end,
                         value, unit, currency, document_id, position, reason, recorded_at)
                    VALUES (:id, :company, 'netto_omzet', 'boekjaar', '2025', '2025-12-28',
                            1000, 'bedrag', 'EUR', :doc, 1, 'oude bron', :now)
                """),
                    {"id": uuid4(), "company": ahold.company_id, "doc": document_id, "now": _NOW},
                )
    finally:
        engine.dispose()
    functies = (
        "SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
        "WHERE n.nspname = 'evidence' AND p.proname = 'delete_document' AND p.pronargs = :n"
    )
    assert (_rijen(url, functies, n=2), _rijen(url, functies, n=4)) == (1, 0)

    command.upgrade(Config("alembic.ini"), "head")

    assert (_rijen(url, functies, n=2), _rijen(url, functies, n=4)) == (0, 1)
    gevolgen = _gevolgen(app, ahold, document_id)
    voor = _dump(url)
    response = _verwijder(app, ahold, document_id, gevolgen | {"waarnemingen": 1})
    assert response.status_code == 409
    assert _dump(url) == voor
    assert _verwijder(app, ahold, document_id, gevolgen).status_code == 204
    assert (
        _rijen(url, "SELECT count(*) FROM evidence.documents WHERE id = :id", id=document_id) == 0
    )
