"""Cijfers uit documenten (documentcijfers) tegen PostgreSQL, met een testlezer in plaats van
de Codex CLI.

Risico's: een herleesrun die een waarde intrekt die ze niet vervangt (onder dezelfde
catalogusversie), een oude automatische waarde die na een nieuwe catalogusversie blijft
tellen of door een keuze blijft staan, een keuze die mee wordt ingetrokken, een handmatige
waarneming of een identiek opnieuw geleverde waarde die mee wordt ingetrokken, een
automatische waarneming die met de hand wordt ingetrokken, "Alle cijfers opnieuw lezen" dat
een ander document leest, een ongeldige start of een teruggedraaide start bij een
gelijktijdige documentwijziging, een ingehaalde run die het model toch aanroept of toch
schrijft, twee actieve automatische waarden voor één combinatie, bewijs dat met een nieuwe
tekstextractie verandert, een mislukte run die waarnemingen wijzigt of een 500 geeft, en een
waarde voor een niet-gevraagde combinatie die toch wordt opgeslagen.
"""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_waarneming_integration import _HEADERS, _calendar, _client, _documents, _security, _upload

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.catalog import CATALOG_VERSION
from aimm.evidence.completeness import current_choices
from aimm.evidence.contracts import (
    ChoiceInput,
    FigureProposal,
    FigureProvider,
    FigureReading,
    FigureRequest,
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
    settings = Settings(database_url=test_database_url, documents_dir=tmp_path / "docs")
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


def test_lease_definitie_ma1_ma2_nieuwe_catalogusversie_trekt_niet_geleverde_automatische_waarde_in(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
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

    # Onder dezelfde catalogusversie blijft een niet opnieuw geleverde waarde staan.
    reader.script.append(_values())
    _reread(client, security_id, document_id)
    assert next(o for o in _automatic(runtime, security_id)).withdrawn_at is None

    # Onder een nieuwere versie wordt ze ingetrokken; de handmatige waarneming blijft.
    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    reader.script.append(_values())
    _reread(client, security_id, document_id)
    assert _figures(client, security_id, document_id)["status"] == "gereed"
    (old,) = _automatic(runtime, security_id)
    assert old.withdrawal_reason == "vervangen na nieuwe catalogusversie"
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        (kept,) = [o for o in evidence.manual_observations(company_id) if o.id == manual.id]
    assert kept.withdrawn_at is None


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
    _reread(client, security_id, document_id)
    assert _figures(client, security_id, document_id)["status"] == "gereed"
    (kept,) = _automatic(runtime, security_id)
    assert (kept.id, kept.withdrawn_at) == (first.id, None)


def test_lease_definitie_nieuwe_versie_trekt_ook_een_gekozen_waarde_in_en_de_keuze_vervalt(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R3-F1, eigenaarbesluit: de keuze beschermt de oude waarneming niet; zij blijft bewaard
    # en is daarna vervallen.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_lease()))
    document_id = _upload(client, security_id, _LEASE_TEXT)
    (automatic,) = _automatic(runtime, security_id)
    choice = use_cases.record_choice(
        runtime.securities,
        runtime.evidence,
        security_id,
        ChoiceInput("leaseaflossingen", "2025-Q1", "document", "proef", str(automatic.id)),
        datetime.now(UTC),
    )

    monkeypatch.setattr("aimm.evidence.api.CATALOG_VERSION", CATALOG_VERSION + 1)
    reader.script.append(_values())
    _reread(client, security_id, document_id)
    assert _figures(client, security_id, document_id)["status"] == "gereed"
    (old,) = _automatic(runtime, security_id)
    assert old.withdrawal_reason == "vervangen na nieuwe catalogusversie"
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        current = current_choices(
            evidence.choices(company_id),
            evidence.manual_observations(company_id),
            evidence.fiscal_calendar(company_id),
        )
    (kept,) = [c for c in current.values() if c.choice.id == choice.id]
    assert (kept.choice.withdrawn_at, kept.expired) == (None, True)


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
    response = client.delete(_documents(security_id, deleted_id), headers=origin)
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
