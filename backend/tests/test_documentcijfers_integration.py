"""Cijfers uit documenten (documentcijfers) tegen PostgreSQL, met een testlezer in plaats van
de Codex CLI.

Risico's: een herleesrun die een waarde intrekt die ze niet vervangt (onder dezelfde
catalogusversie), een oude automatische waarde die na een nieuwe catalogusversie blijft
tellen of door een keuze blijft staan, een keuze die mee wordt ingetrokken, een handmatige
waarneming of een identiek opnieuw geleverde waarde die mee wordt ingetrokken, een
automatische waarneming die met de hand wordt ingetrokken, "Alle cijfers opnieuw lezen" dat
een ander document leest, een ongeldige start of een teruggedraaide start bij een
gelijktijdige documentwijziging, een ingehaalde run die het model toch aanroept of toch
schrijft, een run van een vorig proces die na een herstart blijft blokkeren, een ingetrokken
rapport of een intussen als presentatie gecorrigeerd document dat toch cijfers levert, twee
actieve automatische waarden voor één combinatie, bewijs dat met een nieuwe tekstextractie
verandert, een mislukte run die waarnemingen wijzigt of een 500 geeft, en een
waarde voor een niet-gevraagde combinatie die toch wordt opgeslagen. Bij cijfers bijwerken
(bugfix 01): een run voor een document dat al onder de huidige catalogusversie is gelezen, of
een start zonder `AIMM_AI_PROVIDER`.
"""

from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager, contextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from threading import Event
from uuid import UUID

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Connection, create_engine, make_url, text
from sqlalchemy.exc import OperationalError
from test_waarneming_integration import _HEADERS, _calendar, _client, _documents, _security, _upload

from aimm.application import cli, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.use_cases import Dossier
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import Evidence, FigureReader
from aimm.evidence.catalog import CATALOG_VERSION
from aimm.evidence.completeness import current_choices
from aimm.evidence.contracts import (
    ChoiceInput,
    FigureProposal,
    FigureProvider,
    FigureReading,
    FigureRequest,
    FigureRun,
    FiscalPeriodInput,
    ManualObservation,
    ObservationInput,
)

pytestmark = pytest.mark.integration

_TEXT = (
    "Koninklijke Ahold Delhaize N.V., kwartaalbericht, synthetisch.\n\n€ million            2025\n"
    "Net sales           1,234\nNet sales restated  1,235\n"
).encode()


class ScriptedReader:
    """Geeft per beurt de volgende uitkomst; een uitzondering wordt opgeworpen. Leest als
    Claude, zodat een run aantoonbaar de provider van de lezer vastlegt."""

    provider: FigureProvider = "claude"

    def __init__(self) -> None:
        self.script: list[FigureReading | Exception] = []
        self.requests: list[FigureRequest] = []

    def read(self, request: FigureRequest) -> FigureReading:
        self.requests.append(request)
        found = self.script.pop(0)
        if isinstance(found, Exception):
            raise found
        return found


def _values(*proposals: FigureProposal) -> FigureReading:
    return FigureReading("0.169.0", "testmodel", proposals, ("reasoning", "agent_message"))


def _sales(label: str = "Net sales", shown: str = "1,234", period: str = "2025") -> FigureProposal:
    return FigureProposal("netto_omzet", period, 2, label, "2025", shown, 1_000_000, "EUR")


@pytest.fixture
def reader() -> ScriptedReader:
    return ScriptedReader()


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path, reader: ScriptedReader) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    url = make_url(test_database_url).update_query_dict(
        {"application_name": "aimm_documentcijfers"}
    )
    settings = Settings(
        database_url=url.render_as_string(hide_password=False), documents_dir=tmp_path / "docs"
    )
    runtime = Runtime(settings, figures=reader)
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _automatic(runtime: Runtime, security_id: UUID) -> list[ManualObservation]:
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        return [o for o in evidence.manual_observations(company_id) if o.figure is not None]


def _figures(client: TestClient, security_id: UUID, document_id: str) -> dict[str, object]:
    response = client.get(_documents(security_id), headers=_HEADERS)
    assert response.status_code == 200, response.text
    (document,) = [d for d in response.json() if d["id"] == document_id]
    figures: dict[str, object] = document["figures"]
    return figures


def _reread(client: TestClient, security_id: UUID, document_id: str) -> None:
    response = client.post(
        f"{_documents(security_id, document_id)}/figures",
        headers=_HEADERS | {"Origin": "http://aimm-test.localhost"},
    )
    assert response.status_code == 202, response.text


def test_ma5_herlezen_raakt_alleen_vervangen_waarden_en_een_ingehaalde_run_schrijft_niet(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    # Run A bij het toevoegen: één geldige waarde en één voor een niet-gevraagde periode.
    reader.script.append(_values(_sales(), _sales(period="2019")))
    document_id = _upload(client, security_id, _TEXT)

    (first,) = _automatic(runtime, security_id)
    run_a = _figures(client, security_id, document_id)
    assert (run_a["status"], run_a["accepted"], run_a["rejected"]) == ("gereed", 1, 1)
    assert first.value == 1_234_000_000
    assert first.figure is not None
    assert first.figure.line == "Net sales 1,234"
    assert {q.period for q in reader.requests[0].questions} >= {"2025"}

    # Run B levert niets voor 2025: de waarde blijft dezelfde actieve waarneming. De eigen
    # waarde wordt wel opnieuw gevraagd, zodat een herlezing haar kan vervangen.
    reader.script.append(_values())
    _reread(client, security_id, document_id)
    assert [(o.id, o.withdrawn_at) for o in _automatic(runtime, security_id)] == [(first.id, None)]
    assert "2025" in {q.period for q in reader.requests[1].questions}

    # Een nieuwe tekstextractie verandert het bewaarde bewijs niet; de run daarna levert niets.
    reader.script.append(_values())
    response = client.post(
        f"{_documents(security_id, document_id)}/extraction",
        headers=_HEADERS | {"Origin": "http://aimm-test.localhost"},
    )
    assert response.status_code == 202, response.text

    # Run C met een andere waarde: de oude wordt ingetrokken als vervangen, de nieuwe telt.
    reader.script.append(_values(_sales("Net sales restated", "1,235")))
    _reread(client, security_id, document_id)
    observations = {o.id: o for o in _automatic(runtime, security_id)}
    old = observations.pop(first.id)
    (new,) = observations.values()
    assert (old.withdrawn_at is not None, old.withdrawal_reason) == (True, "vervangen")
    assert old.figure == first.figure
    assert new.value == 1_235_000_000
    assert new.withdrawn_at is None

    # Dezelfde waarde bij ongewijzigde perioden blijft dezelfde waarneming; na een
    # kalendercorrectie vervangt ze de waarneming met de oude periodedatums.
    restated = _values(_sales("Net sales restated", "1,235"))
    reader.script.append(restated)
    _reread(client, security_id, document_id)
    assert [o.id for o in _automatic(runtime, security_id) if o.withdrawn_at is None] == [new.id]
    corrected = FiscalPeriodInput(
        "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 31), "jaarverslag 2025, p. 3"
    )
    use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security_id, corrected)
    reader.script.append(restated)
    _reread(client, security_id, document_id)
    active = [o for o in _automatic(runtime, security_id) if o.withdrawn_at is None]
    assert [(o.period_end, o.value) for o in active] == [(date(2025, 12, 31), new.value)]
    assert (
        next(o.withdrawal_reason for o in _automatic(runtime, security_id) if o.id == new.id)
        == "vervangen"
    )

    # Een run die is ingehaald door een nieuwere start, wijzigt niets.
    now = datetime.now(UTC)
    stale = use_cases.start_figure_run(
        runtime.evidence, security_id, UUID(document_id), reader.provider, now
    )
    use_cases.start_figure_run(runtime.evidence, security_id, UUID(document_id), "codex", now)
    before = _automatic(runtime, security_id)
    asked = len(reader.requests)
    result = use_cases.run_figure_run(
        runtime.securities,
        runtime.evidence,
        reader,
        security_id,
        UUID(document_id),
        stale.id,
        lambda: datetime.now(UTC),
        recovery=runtime.figure_run_recovery,
    )
    assert result is None
    assert _automatic(runtime, security_id) == before
    assert len(reader.requests) == asked  # R3-F4: geen modelbeurt voor een ingehaalde run


_LEASE_TEXT = (
    "Koninklijke Ahold Delhaize N.V., jaarverslag, synthetisch.\n\n€ million            Q1 2025\n"
    "Repayment of lease liabilities  (514)\nNet sales           1,234\n"
).encode()


def _lease() -> FigureProposal:
    return FigureProposal(
        "leaseaflossingen",
        "2025-Q1",
        2,
        "Repayment of lease liabilities",
        "Q1 2025",
        "(514)",
        1_000_000,
        "EUR",
    )


@pytest.mark.parametrize("bulk", [False, True])
def test_lease_definitie_herleest_ingetrokken_documenten(
    runtime: Runtime,
    client: TestClient,
    reader: ScriptedReader,
    monkeypatch: pytest.MonkeyPatch,
    bulk: bool,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_lease()))
    document_id = _upload(client, security_id, _LEASE_TEXT)
    (automatic,) = _automatic(runtime, security_id)
    assert (automatic.concept, automatic.value) == ("leaseaflossingen", Decimal(514_000_000))
    manual = use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput(
            "netto_omzet", "2025", "1234000000", "EUR", UUID(document_id), 2, "handmatig"
        ),
        datetime.now(UTC),
    )

    now = datetime.now(UTC)
    use_cases.record_choice(
        runtime.securities,
        runtime.evidence,
        security_id,
        ChoiceInput("leaseaflossingen", "2025-Q1", "document", "proef", str(automatic.id)),
        now,
    )
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, None, now
    ).snapshot
    assert any(value.concept == "leaseaflossingen" for value in snapshot.values)
    origin = _HEADERS | {"Origin": "http://aimm-test.localhost"}
    response = client.delete(_documents(security_id, document_id), headers=origin)
    assert response.status_code == 200 and response.json()["withdrawn_at"]
    route = _documents(security_id) if bulk else _documents(security_id, document_id)

    # Onder dezelfde catalogusversie blijft een niet opnieuw geleverde waarde staan.
    reader.script.append(_values())
    response = client.post(f"{route}/figures", headers=origin)
    assert response.status_code == 202
    run = _figures(client, security_id, document_id)
    if bulk:
        assert [r["id"] for r in response.json()] == [run["id"]]
    assert run["status"] == "gereed"
    assert next(o for o in _automatic(runtime, security_id)).withdrawn_at is None

    # Onder een nieuwere versie kan alleen de run van dit rapport haar intrekken.
    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    reader.script.append(_values())
    other_id = _upload(client, security_id)
    assert next(o for o in _automatic(runtime, security_id)).withdrawn_at is None
    reader.script += [_values()] * (2 if bulk else 1)
    response = client.post(f"{route}/figures", headers=origin)
    assert response.status_code == 202
    run = _figures(client, security_id, document_id)
    if bulk:
        assert {r["id"] for r in response.json()} == {
            run["id"],
            _figures(client, security_id, other_id)["id"],
        }
    assert run["status"] == "gereed"
    (old,) = _automatic(runtime, security_id)
    assert old.withdrawal_reason == "vervangen na nieuwe catalogusversie"
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        (kept,) = [o for o in evidence.manual_observations(company_id) if o.id == manual.id]
    assert kept == manual
    assert use_cases.snapshot(runtime.securities, runtime.evidence, security_id, snapshot.id) == (
        snapshot
    )


def test_lease_definitie_identiek_opnieuw_geleverd_telt_onder_de_nieuwe_versie(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R2-F4: een identieke waarde die versie N+1 opnieuw levert, blijft dezelfde waarneming
    # en wordt onder N+1 daarna alleen ingetrokken als een run haar vervangt.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_lease()))
    document_id = _upload(client, security_id, _LEASE_TEXT)
    (first,) = _automatic(runtime, security_id)

    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    reader.script += [_values(_lease()), _values()]
    _reread(client, security_id, document_id)
    assert _figures(client, security_id, document_id)["redelivered_observation_ids"] == [
        str(first.id)
    ]
    _reread(client, security_id, document_id)
    assert _figures(client, security_id, document_id)["status"] == "gereed"
    (kept,) = _automatic(runtime, security_id)
    assert (kept.id, kept.withdrawn_at) == (first.id, None)


def test_lease_definitie_nieuwe_versie_vraagt_oude_gekozen_waarden_opnieuw(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    sales = FigureProposal(
        "netto_omzet", "2025-Q1", 2, "Net sales", "Q1 2025", "1,234", 1_000_000, "EUR"
    )
    reader.script.append(_values(_lease(), sales))
    document_id = _upload(client, security_id, _LEASE_TEXT)
    automatic = {o.concept: o for o in _automatic(runtime, security_id)}
    now = datetime.now(UTC)
    choices = {
        concept: use_cases.record_choice(
            runtime.securities,
            runtime.evidence,
            security_id,
            ChoiceInput(concept, "2025-Q1", "document", "proef", str(automatic[concept].id)),
            now,
        )
        for concept in ("leaseaflossingen", "netto_omzet")
    }
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, now)
    assert any(
        row.concept == "netto_omzet" and row.calendar_label == "2025-Q1" and row.usable
        for row in view.overview.rows
    )

    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    reader.script += [_values(sales), _values()]
    _reread(client, security_id, document_id)
    assert {(q.concept, q.period) for q in reader.requests[-1].questions} >= {
        ("netto_omzet", "2025-Q1"),
        ("leaseaflossingen", "2025-Q1"),
    }
    _reread(client, security_id, document_id)
    assert _figures(client, security_id, document_id)["status"] == "gereed"
    after = {o.concept: o for o in _automatic(runtime, security_id)}
    assert len(_automatic(runtime, security_id)) == 2
    assert after["netto_omzet"] == automatic["netto_omzet"]
    assert after["leaseaflossingen"].withdrawal_reason == "vervangen na nieuwe catalogusversie"
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        current = current_choices(
            evidence.choices(company_id),
            evidence.manual_observations(company_id),
            evidence.fiscal_calendar(company_id),
        )
    assert {c.choice.concept: c.choice for c in current.values()} == choices
    assert {c.choice.concept: c.expired for c in current.values()} == {
        "leaseaflossingen": True,
        "netto_omzet": False,
    }


def test_lease_definitie_een_automatische_waarneming_is_niet_met_de_hand_in_te_trekken(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    # R2-F2: alleen een figure-run van hetzelfde document trekt een automatische waarneming in.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_lease()))
    _upload(client, security_id, _LEASE_TEXT)
    (automatic,) = _automatic(runtime, security_id)

    response = client.post(
        f"/api/v1/securities/{security_id}/observations/{automatic.id}/withdrawal",
        json={"reason": "met de hand"},
        headers=_HEADERS | {"Origin": "http://aimm-test.localhost"},
    )
    assert response.status_code == 422, response.text
    assert [o.withdrawn_at for o in _automatic(runtime, security_id)] == [None]


def test_lease_definitie_ma3_alle_cijfers_opnieuw_lezen_alleen_jaarverslag_en_kwartaalbericht(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values())
    report_id = _upload(client, security_id, _TEXT)
    response = client.post(
        _documents(security_id),
        params={"filename": "slides.txt", "source_type": "presentatie"},
        content=_TEXT + b"\nSlides.\n",
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code == 201, response.text
    slides_id = str(response.json()["id"])
    asked = len(reader.requests)

    reader.script.append(_values())
    response = client.post(
        f"{_documents(security_id)}/figures",
        headers=_HEADERS | {"Origin": "http://aimm-test.localhost"},
    )
    assert response.status_code == 202, response.text
    (run,) = response.json()
    report = _figures(client, security_id, report_id)
    assert (report["id"], report["status"]) == (run["id"], "gereed")
    assert len(reader.requests) == asked + 1
    documents = client.get(_documents(security_id), headers=_HEADERS).json()
    assert next(d for d in documents if d["id"] == slides_id)["figures"] is None


def test_lease_definitie_bulk_en_losse_herlezing_delen_de_modelwachtrij(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script += [_values(), _values()]
    _upload(client, security_id, _TEXT)
    _upload(client, security_id, _LEASE_TEXT)
    origin = _HEADERS | {"Origin": "http://aimm-test.localhost"}
    first, second = client.get(_documents(security_id), headers=_HEADERS).json()
    first_reading, single_queued, next_reading, release = (Event() for _ in range(4))
    requested: list[UUID] = []

    def read(request: FigureRequest) -> FigureReading:
        requested.append(request.run_id)
        if not first_reading.is_set():
            first_reading.set()
            assert release.wait(10)
        else:
            next_reading.set()
        return _values()

    run = use_cases.run_figure_run

    def observe_worker(  # noqa: PLR0913, PLR0917 — dezelfde invoer als run_figure_run
        open_securities: use_cases.OpenSecurities,
        open_evidence: use_cases.OpenEvidence,
        figure_reader: FigureReader,
        security_id: UUID,
        document_id: UUID,
        run_id: UUID,
        clock: use_cases.Clock,
        *,
        recovery: use_cases.FigureRunRecovery,
    ) -> FigureRun | None:
        if str(document_id) == second["id"]:
            single_queued.set()
        return run(
            open_securities,
            open_evidence,
            figure_reader,
            security_id,
            document_id,
            run_id,
            clock,
            recovery=recovery,
        )

    monkeypatch.setattr(reader, "read", read)
    monkeypatch.setattr(use_cases, "run_figure_run", observe_worker)
    with ThreadPoolExecutor(max_workers=2) as pool:
        bulk = pool.submit(client.post, f"{_documents(security_id)}/figures", headers=origin)
        try:
            assert first_reading.wait(10)
            single = pool.submit(
                client.post, f"{_documents(security_id, second['id'])}/figures", headers=origin
            )
            assert single_queued.wait(10)
            assert not next_reading.wait(0.5)
        finally:
            release.set()
        bulk_response = bulk.result(timeout=10)
        single_response = single.result(timeout=10)
    assert bulk_response.status_code == single_response.status_code == 202
    first_run, stale_run = bulk_response.json()
    assert _figures(client, security_id, first["id"])["id"] == first_run["id"]
    single_run = single_response.json()
    assert _figures(client, security_id, second["id"])["id"] == single_run["id"] != stale_run["id"]
    assert requested == [UUID(first_run["id"]), UUID(single_run["id"])]


def test_lease_definitie_alle_cijfers_beslist_onder_de_documentlock(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R3-F3: tussen de lijst en de lock wordt een document verwijderd en een ander
    # presentatie; geen 500, geen run voor die twee en de start voor het derde blijft staan.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script += [_values(), _values(), _values()]
    kept_id, deleted_id, slides_id = (
        _upload(client, security_id, _TEXT + f"\nDeel {n}.\n".encode()) for n in range(3)
    )
    slides_run = _figures(client, security_id, slides_id)["id"]
    with runtime.evidence() as evidence:
        stale = evidence.documents(security_id)
    origin = _HEADERS | {"Origin": "http://aimm-test.localhost"}
    response = client.delete(
        _documents(security_id, deleted_id),
        params={"uitkomst": "verwijderen", "waarnemingen": 0, "ingetrokken_keuzes": 0},
        headers=origin,
    )
    assert response.status_code == 204, response.text
    response = client.patch(
        _documents(security_id, slides_id), json={"source_type": "presentatie"}, headers=origin
    )
    assert response.status_code == 200, response.text
    monkeypatch.setattr(
        "aimm.evidence.adapters.postgres.PostgresEvidenceStore.documents",
        lambda _store, _security_id: list(stale),
    )

    reader.script.append(_values())
    response = client.post(f"{_documents(security_id)}/figures", headers=origin)
    assert response.status_code == 202, response.text
    monkeypatch.undo()
    (run,) = response.json()
    kept = _figures(client, security_id, kept_id)
    assert (kept["id"], kept["status"]) == (run["id"], "gereed")
    assert _figures(client, security_id, slides_id)["id"] == slides_run


def _start_all(runtime: Runtime, security_id: UUID) -> tuple[FigureRun, ...]:
    """Een bulkherlezing gestart, zonder dat de achtergrondtaak al draait."""
    return use_cases.start_all_figure_runs(
        runtime.securities, runtime.evidence, security_id, "claude", datetime.now(UTC)
    )


def _run(runtime: Runtime, security_id: UUID, document_id: str, run_id: UUID) -> FigureRun | None:
    return use_cases.run_figure_run(
        runtime.securities,
        runtime.evidence,
        runtime.figure_reader,
        security_id,
        UUID(document_id),
        run_id,
        lambda: datetime.now(UTC),
        recovery=runtime.figure_run_recovery,
    )


def test_lease_definitie_na_een_herstart_blokkeren_open_runs_niet(
    runtime: Runtime,
    client: TestClient,
    reader: ScriptedReader,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # R5-F1: het vorige API-proces startte de bulkherlezing en viel weg vóór de modelbeurt.
    # R6-F1: bij de start van het nieuwe proces is de database nog onbereikbaar.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.extend([_values(), _values()])
    document_id = _upload(client, security_id, _LEASE_TEXT)
    other_id = _upload(client, security_id, _TEXT)
    stuck = use_cases.start_figure_run(
        runtime.evidence, security_id, UUID(document_id), "claude", datetime.now(UTC)
    )
    asked = len(reader.requests)
    database = runtime.evidence
    down = True

    @contextmanager
    def flaky() -> Iterator[Evidence]:
        if down:
            raise OperationalError("SELECT 1", {}, ConnectionRefusedError())
        with database() as evidence:
            yield evidence

    dossier = runtime.dossier

    @contextmanager
    def flaky_dossier() -> Iterator[Dossier]:
        if down:
            raise OperationalError("SELECT 1", {}, ConnectionRefusedError())
        with dossier() as opened:
            yield opened

    monkeypatch.setattr(runtime, "evidence", flaky)
    monkeypatch.setattr(runtime, "dossier", flaky_dossier)  # de documentlijst leest via Dossier
    with _client(runtime) as restarted:
        response = restarted.get(_documents(security_id), headers=_HEADERS)
        assert response.status_code == 503
        down = False
        # Een run van dit proces, gestart vóór het eerste verzoek na het databaseherstel.
        current = use_cases.start_figure_run(
            runtime.evidence, security_id, UUID(other_id), "claude", datetime.now(UTC)
        )
        run = _figures(restarted, security_id, document_id)
        assert (run["id"], run["status"], run["reason"]) == (
            str(stuck.id),
            "mislukt",
            "onderbroken door een herstart",
        )
        assert _figures(restarted, security_id, other_id)["status"] == "bezig"
        reader.script.append(_values())
        assert _run(runtime, security_id, other_id, current.id) is not None
        assert _figures(restarted, security_id, other_id)["status"] == "gereed"
        # Geen run meer op `bezig`: beide herleesknoppen werken weer.
        # Alleen het leasedocument toont (514); de volgorde van de bulkruns doet er niet toe.
        reader.script.extend([_values(_lease()), _values(_lease())])
        response = restarted.post(
            f"{_documents(security_id)}/figures",
            headers=_HEADERS | {"Origin": "http://aimm-test.localhost"},
        )
        assert response.status_code == 202, response.text
        again = {run["id"] for run in response.json()}
        run = _figures(restarted, security_id, document_id)
        assert run["id"] in again
        assert run["status"] == "gereed"
    # Een late uitkomst van de onderbroken run schrijft niets en roept het model niet aan.
    assert _run(runtime, security_id, document_id, stuck.id) is None
    assert len(reader.requests) == asked + 3
    assert [o.concept for o in _automatic(runtime, security_id)] == ["leaseaflossingen"]


@contextmanager
def _refuse_test_database_connections(control: Connection) -> Iterator[None]:
    # Alleen de toegewezen testdatabase (die van `control`) en daarin alleen de
    # API-verbindingen. De beheer- en fixtureverbindingen blijven open.
    database = control.scalar(text("SELECT quote_ident(current_database())"))
    control.execute(text(f"ALTER DATABASE {database} CONNECTION LIMIT 0"))
    try:
        stopped = control.scalars(
            text(
                "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
                "WHERE datname = current_database() "
                "AND application_name = 'aimm_documentcijfers'"
            )
        ).all()
        assert stopped and all(stopped)
        yield
    finally:
        control.execute(text(f"ALTER DATABASE {database} CONNECTION LIMIT -1"))


def test_lease_definitie_herstelt_actieve_bulk_na_databaseuitval(  # noqa: PLR0915 — één tijdlijn, één API
    test_database_url: str,
    runtime: Runtime,
    reader: ScriptedReader,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    path = _documents(security_id)
    origin = _HEADERS | {"Origin": "http://aimm-test.localhost"}
    reading, release = Event(), Event()
    requests: list[UUID] = []
    outages: list[str] = []

    def read(request: FigureRequest) -> FigureReading:
        requests.append(request.run_id)
        reading.set()
        assert release.wait(10)
        return _values(_sales())

    @contextmanager
    def observe[T](transaction: AbstractContextManager[T], name: str) -> Iterator[T]:
        try:
            with transaction as api:
                yield api
        except OperationalError:
            outages.append(name)
            raise

    open_evidence, open_securities = runtime.evidence, runtime.securities
    engine = create_engine(test_database_url, hide_parameters=True, isolation_level="AUTOCOMMIT")
    try:
        with _client(runtime) as client, engine.connect() as control:
            reader.script.extend([_values(), _values()])
            _upload(client, security_id, _TEXT)
            _upload(client, security_id, _LEASE_TEXT)
            monkeypatch.setattr(reader, "read", read)
            monkeypatch.setattr(runtime, "evidence", lambda: observe(open_evidence(), "evidence"))
            monkeypatch.setattr(
                runtime, "securities", lambda: observe(open_securities(), "securities")
            )
            with ThreadPoolExecutor(max_workers=1) as pool:
                bulk = pool.submit(client.post, f"{path}/figures", headers=origin)
                assert reading.wait(10)
                figures = [d["figures"] for d in client.get(path, headers=_HEADERS).json()]
                assert [run["status"] for run in figures] == ["bezig", "bezig"]
                try:
                    with _refuse_test_database_connections(control):
                        release.set()
                        assert bulk.result(timeout=20).status_code == 202
                        # Resultaatopslag, foutregistratie en beide pogingen van de tweede run.
                        assert outages == ["evidence", "securities", "securities", "securities"]
                        assert client.get(path, headers=_HEADERS).status_code == 503
                finally:
                    release.set()

            assert requests == [UUID(figures[0]["id"])]
            documents = client.get(path, headers=_HEADERS).json()
            assert [(d["figures"]["id"], d["figures"]["status"]) for d in documents] == [
                (run["id"], "mislukt") for run in figures
            ]
            assert all(d["extraction"]["status"] == "gereed" for d in documents)
            assert not _automatic(runtime, security_id)

            single = client.post(f"{path}/{documents[0]['id']}/figures", headers=origin)
            again = client.post(f"{path}/figures", headers=origin)
            assert single.status_code == again.status_code == 202
            assert requests == [
                UUID(run["id"]) for run in [figures[0], single.json(), *again.json()]
            ]
    finally:
        engine.dispose()


def test_lease_definitie_ingetrokken_rapport_levert_geen_nieuwe_waarde(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R5-F2: het rapport wordt tijdens de modelbeurt ingetrokken en het model levert cijfers.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_lease()))
    document_id = _upload(client, security_id, _LEASE_TEXT)
    (old,) = _automatic(runtime, security_id)
    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    read = reader.read

    def withdraw_then_read(request: FigureRequest) -> FigureReading:
        with runtime.evidence() as evidence:
            evidence.withdraw_document(security_id, UUID(document_id))
        return read(request)

    monkeypatch.setattr(reader, "read", withdraw_then_read)
    payments = replace(_lease(), concept="leasebetalingen")
    reader.script.append(_values(_lease(), payments))
    _reread(client, security_id, document_id)

    run = _figures(client, security_id, document_id)
    assert (run["status"], run["accepted"]) == ("gereed", 0)
    assert [(o.id, o.withdrawal_reason) for o in _automatic(runtime, security_id)] == [
        (old.id, "vervangen na nieuwe catalogusversie")
    ]


@pytest.mark.parametrize("during_call", [False, True])
def test_lease_definitie_een_geplande_run_van_een_presentatie_levert_geen_cijfers(
    runtime: Runtime,
    client: TestClient,
    reader: ScriptedReader,
    monkeypatch: pytest.MonkeyPatch,
    during_call: bool,
) -> None:
    # R5-F3: een ingeplande run waarvan het document vóór of tijdens de modelbeurt
    # presentatie wordt.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values())
    document_id = _upload(client, security_id, _LEASE_TEXT)
    (planned,) = _start_all(runtime, security_id)
    asked = len(reader.requests)

    def to_slides() -> None:
        with runtime.evidence() as evidence:
            evidence.set_document_source(security_id, UUID(document_id), "presentatie", None)

    if during_call:
        read = reader.read

        def slides_then_read(request: FigureRequest) -> FigureReading:
            to_slides()
            return read(request)

        monkeypatch.setattr(reader, "read", slides_then_read)
    else:
        to_slides()
    reader.script.append(_values(_lease()))
    finished = _run(runtime, security_id, document_id, planned.id)

    assert finished is not None
    assert (finished.status, finished.reason) == (
        "mislukt",
        "het document is geen jaarverslag of kwartaalbericht meer",
    )
    assert _automatic(runtime, security_id) == []
    assert len(reader.requests) == asked + during_call


@pytest.mark.parametrize(
    "outcome",
    [
        FigureReading("0.169.0", "testmodel", reason="time-out na 900 seconden"),
        FigureReading("0.169.0", "testmodel", reason="ongeldige JSON van het model"),
        # Mislukt vóór de beurt, na het bepalen van de CLI-versie: geen model.
        FigureReading("2.1.326", None, reason="Claude-login verlopen of ingetrokken"),
        RuntimeError("CLI weg"),
    ],
)
def test_ma6_een_mislukte_beurt_wordt_mislukt_met_reden_zonder_waarneming_erbij_of_eraf(
    runtime: Runtime,
    client: TestClient,
    reader: ScriptedReader,
    outcome: FigureReading | Exception,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_sales()))
    document_id = _upload(client, security_id, _TEXT)
    before = _automatic(runtime, security_id)

    reader.script.append(outcome)
    _reread(client, security_id, document_id)

    run = _figures(client, security_id, document_id)
    assert run["status"] == "mislukt"
    assert run["reason"]
    assert run["provider"] == "claude"
    if isinstance(outcome, FigureReading):
        assert (run["cli_version"], run["model"]) == (outcome.cli_version, outcome.model)
    assert _automatic(runtime, security_id) == before


def test_naamcontrole_een_rapport_van_een_andere_onderneming_levert_geen_waarneming(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    # rapporten-zoeken, Meetbare acceptatie 3: de naam staat pas na de eerste passage.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_sales()))
    other = _TEXT.replace(b"Koninklijke Ahold Delhaize N.V.", b"Jumbo Groep Holding B.V.")
    document_id = _upload(
        client, security_id, other + b"\n\nConcurrent: Koninklijke Ahold Delhaize.\n"
    )

    run = _figures(client, security_id, document_id)
    assert (run["status"], run["reason"]) == (
        "mislukt",
        "document hoort niet bij Koninklijke Ahold Delhaize",
    )
    assert reader.requests == []  # geen modelbeurt
    assert _automatic(runtime, security_id) == []


@pytest.mark.parametrize("test_database_url", ["0020"], indirect=True)
@pytest.mark.schema_wijziging
def test_ma3_na_de_migratie_heeft_een_bestaande_run_provider_codex(
    test_database_url: str, reader: ScriptedReader
) -> None:
    runtime = Runtime(Settings(database_url=test_database_url), figures=reader)
    try:
        security_id = _security(runtime)
    finally:
        runtime.dispose()
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:  # een document met een run van vóór 0021
            document_id = connection.scalar(
                text(
                    "INSERT INTO evidence.documents (id, security_id, filename, media_type, "
                    "size_bytes, sha256, storage_ref, added_at, source_type, source_description) "
                    "VALUES (gen_random_uuid(), :security_id, 'oud.txt', 'text/plain', 1, "
                    "repeat('a', 64), 'aa/oud', now(), 'kwartaalbericht', NULL) RETURNING id"
                ),
                {"security_id": security_id},
            )
            connection.execute(
                text(
                    "INSERT INTO evidence.figure_runs (id, document_id, status, started_at, "
                    "finished_at) VALUES (gen_random_uuid(), :id, 'gereed', now(), now())"
                ),
                {"id": document_id},
            )
        command.upgrade(Config("alembic.ini"), "head")
        with engine.connect() as connection:
            providers = connection.scalars(text("SELECT provider FROM evidence.figure_runs")).all()
    finally:
        engine.dispose()

    assert providers == ["codex"]


def test_bugfix01_cijfers_bijwerken_leest_alleen_verouderde_documenten_na_elkaar(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script += [_values(), _values()]
    old_ids = [_upload(client, security_id, _TEXT + f"\nOud {n}.\n".encode()) for n in (1, 2)]
    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    reader.script.append(_values())
    current_id = _upload(client, security_id, _TEXT + b"\nNieuw.\n")
    current = _figures(client, security_id, current_id)
    asked = len(reader.requests)

    monkeypatch.delenv("AIMM_AI_PROVIDER", raising=False)
    assert cli.update_figures(runtime) == 0
    assert len(reader.requests) == asked
    assert _figures(client, security_id, current_id) == current

    monkeypatch.setenv("AIMM_AI_PROVIDER", "claude")
    reader.script += [_values(), _values()]
    assert cli.update_figures(runtime) == 0
    assert len(reader.requests) == asked + 2
    assert _figures(client, security_id, current_id) == current
    for document_id in old_ids:
        figures = _figures(client, security_id, document_id)
        assert figures["status"] == "gereed"
        assert figures["started_at"] > current["started_at"]  # type: ignore[operator]
    reader.script.append(_values())
    assert cli.update_figures(runtime) == 0  # niets meer verouderd
    assert len(reader.requests) == asked + 2


def test_bugfix01_cijfers_bijwerken_beslist_onder_de_documentlock(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R1-F2: tussen de selectie en de lock komt de run onder de huidige versie op `gereed`.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values())
    document_id = _upload(client, security_id, _TEXT)
    current = _figures(client, security_id, document_id)
    assert current["status"] == "gereed"
    real = PostgresEvidenceStore.figure_run_versions
    reads: list[UUID] = []

    def stale(
        store: PostgresEvidenceStore, security: UUID
    ) -> frozenset[tuple[UUID, str, int | None]]:
        reads.append(security)
        return frozenset() if len(reads) == 1 else real(store, security)

    monkeypatch.setattr(PostgresEvidenceStore, "figure_run_versions", stale)
    started = use_cases.start_outdated_figure_runs(
        runtime.evidence, security_id, "claude", datetime.now(UTC)
    )
    monkeypatch.undo()
    assert started == ()
    assert len(reads) == 2
    assert _figures(client, security_id, document_id) == current


def test_bugfix01_cijfers_bijwerken_sluit_afgebroken_runs_af_na_databaseherstel(
    test_database_url: str,
    runtime: Runtime,
    client: TestClient,
    reader: ScriptedReader,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # R1-F3: de database valt weg tijdens het herlezen; ook `mislukt` vastleggen faalt. De
    # opdracht eindigt pas als de afgebroken en de nog wachtende run op `mislukt` staan.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script += [_values(), _values()]
    for n in (1, 2):
        _upload(client, security_id, _TEXT + f"\nOud {n}.\n".encode())
    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    monkeypatch.setenv("AIMM_AI_PROVIDER", "claude")
    down = False
    pauses: list[float] = []
    requests: list[UUID] = []

    def flaky[T](
        opener: Callable[[], AbstractContextManager[T]],
    ) -> Callable[[], AbstractContextManager[T]]:
        @contextmanager
        def open_api() -> Iterator[T]:
            if down:
                raise OperationalError("SELECT 1", {}, ConnectionRefusedError())
            with opener() as api:
                yield api

        return open_api

    def read(request: FigureRequest) -> FigureReading:
        nonlocal down
        requests.append(request.run_id)
        down = True
        return _values()

    def pause(seconds: float) -> None:
        nonlocal down
        pauses.append(seconds)
        down = False

    monkeypatch.setattr(runtime, "evidence", flaky(runtime.evidence))
    monkeypatch.setattr(runtime, "securities", flaky(runtime.securities))
    monkeypatch.setattr(reader, "read", read)
    monkeypatch.setattr("aimm.application.cli.sleep", pause)

    assert cli.update_figures(runtime) == 1
    assert len(requests) == 1
    assert pauses == [cli._RECOVERY_PAUSE_SECONDS]
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            statuses = connection.scalars(
                text("SELECT status FROM evidence.figure_runs WHERE catalog_version = :v"),
                {"v": CATALOG_VERSION + 1},
            ).all()
    finally:
        engine.dispose()
    assert statuses == ["mislukt", "mislukt"]
