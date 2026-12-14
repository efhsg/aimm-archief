"""Cijfers uit documenten (documentcijfers) tegen PostgreSQL, met een testlezer in plaats van de
Codex CLI.

Risico's: een herleesrun die een waarde intrekt die ze niet vervangt (onder dezelfde
catalogusversie), een oude automatische waarde die na een nieuwe catalogusversie blijft tellen of
blijft staan, een handmatige waarneming of een
identiek opnieuw geleverde waarde die mee wordt ingetrokken, een automatische waarneming die met de
hand wordt ingetrokken, een niet opnieuw geleverde waarde die na een hogere leesversie blijft tellen
(spec 38), een ongeldige start of een teruggedraaide start bij een gelijktijdige documentwijziging,
een ingehaalde run die het model toch aanroept of toch schrijft, een run van een vorig proces die na
een herstart blijft blokkeren, een ingetrokken rapport of een intussen als presentatie gecorrigeerd
document dat toch cijfers levert, twee actieve automatische waarden voor één combinatie, bewijs dat
met een nieuwe tekstextractie verandert, een mislukte run die waarnemingen wijzigt of een 500 geeft,
en een waarde voor een niet-gevraagde combinatie die toch wordt opgeslagen. Bij cijfers bijwerken
(bugfix 01): een run voor een document dat al onder de huidige catalogusversie is gelezen; een
lege `AIMM_AI_PROVIDER` die niets start in plaats van de standaardprovider, of een ongeldige die
toch iets start. Bij documentketen 3: HTML met een oudere extractorversie die niet of steeds
opnieuw wordt uitgelezen, of een PDF die mee wordt uitgelezen.
"""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError
from test_esef_normalization import LEI
from test_waarneming_integration import (
    _FROM,
    _HEADERS,
    _calendar,
    _client,
    _documents,
    _esef,
    _scalar,
    _security,
    _upload,
)

from aimm.analytics.runs import Runs
from aimm.application import broncontrole_opdracht, cli, use_cases
from aimm.application.bootstrap import GELEZEN, Runtime
from aimm.application.config import Settings
from aimm.application.use_cases import FigureRunRecovery
from aimm.evidence.api import DocumentReader, Evidence
from aimm.evidence.contracts import (
    AiTurnKind,
    AiUsage,
    Document,
    DocumentExtraction,
    ExtractedText,
    FigureCell,
    FigureProposal,
    FigureProvider,
    FigureReading,
    FigureRejection,
    FigureRequest,
    FigureRun,
    ManualObservation,
    ObservationInput,
)
from aimm.evidence.figures import FIGURE_READ_VERSION
from aimm.securities.contracts import ProviderIdentifierInput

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
        self.on_read: Callable[[], None] = lambda: None

    def read(self, request: FigureRequest) -> FigureReading:
        self.requests.append(request)
        self.on_read()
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


def test_ma5_herlezen_raakt_alleen_vervangen_waarden_en_een_ingehaalde_run_schrijft_niet(  # noqa: PLR0915 — één tijdlijn
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    # Run A bij het toevoegen: één geldige waarde en één voor een niet-gevraagde periode; een
    # begrip buiten de leesbehoefte telt niet, ook niet als afwijzing; een mislukt deel wel.
    segment = replace(_sales(), concept="segmentcijfers")
    deel = (
        FigureRejection("segmentcijfers", "2025", 2, "dubbel"),
        FigureRejection("", "", None, "deel 2: time-out"),
    )
    reading = _values(_sales(), _sales(period="2019"), segment)
    reader.script.append(replace(reading, rejections=deel))
    document_id = _upload(client, security_id, _TEXT)

    (first,) = _automatic(runtime, security_id)
    run_a = _figures(client, security_id, document_id)
    assert (run_a["status"], run_a["accepted"], run_a["rejected"]) == ("gereed", 1, 2)
    assert "deel 2: time-out" in {
        r["reason"] for r in cast(list[dict[str, str]], run_a["rejections"])
    }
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

    # Dezelfde waarde bij ongewijzigde perioden blijft dezelfde waarneming.
    reader.script.append(_values(_sales("Net sales restated", "1,235")))
    _reread(client, security_id, document_id)
    assert [o.id for o in _automatic(runtime, security_id) if o.withdrawn_at is None] == [new.id]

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

    # Spec 38: een run onder een hogere leesversie trekt een niet opnieuw geleverde
    # automatische waarde in; een identiek geleverde en een handmatige waarneming blijven.
    reader.script.append(_values(_lease(), _lease("leaseaflossingen")))
    lease_id = _upload(client, security_id, _LEASE_TEXT)
    read = {
        o.concept: o for o in _automatic(runtime, security_id) if o.document_id == UUID(lease_id)
    }
    manual = use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput("netto_omzet", "2025", "1234000000", "EUR", UUID(lease_id), 2, "proef"),
        datetime.now(UTC),
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    monkeypatch.setattr("aimm.evidence.api.FIGURE_READ_VERSION", FIGURE_READ_VERSION + 1)
    # Buiten de leesbehoefte wordt een verouderde waarde niet gevraagd en blijft zij staan.
    lease = {"leasebetalingen", "leaseaflossingen"}
    monkeypatch.setattr("aimm.application.bootstrap.GELEZEN", GELEZEN - lease)
    asked = len(reader.requests)
    reader.script.append(_values())
    _reread(client, security_id, lease_id)
    reader.script.clear()  # zonder open combinatie geen modelbeurt
    assert not lease & {q.concept for r in reader.requests[asked:] for q in r.questions}
    current = {o.id: o for o in _automatic(runtime, security_id)}
    assert [current[o.id] for o in read.values()] == list(read.values())
    monkeypatch.setattr("aimm.application.bootstrap.GELEZEN", GELEZEN)
    reader.script.append(_values(_lease()))
    _reread(client, security_id, lease_id)
    assert _figures(client, security_id, lease_id)["status"] == "gereed"
    assert {(q.concept, q.period) for q in reader.requests[-1].questions} >= {
        ("leasebetalingen", "2025"),
        ("leaseaflossingen", "2025"),
    }
    after = {o.id: o for o in _automatic(runtime, security_id)}
    assert after[read["leasebetalingen"].id] == read["leasebetalingen"]
    assert after[read["leaseaflossingen"].id].withdrawal_reason == (
        "vervangen na nieuwe catalogusversie"
    )
    assert after[new.id].withdrawn_at is None  # een ander document blijft buiten deze run
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        (kept,) = [o for o in evidence.manual_observations(company_id) if o.id == manual.id]
    assert kept == manual


_LEASE_TEXT = (
    "Koninklijke Ahold Delhaize N.V., jaarverslag, synthetisch.\n\n€ million            Q1 2025\n"
    "Repayment of lease liabilities  (514)\nNet sales           1,234\n"
).encode()


def _lease(concept: str = "leasebetalingen") -> FigureProposal:
    return FigureProposal(
        concept,
        "2025",
        2,
        "Repayment of lease liabilities",
        "Q1 2025",
        "(514)",
        1_000_000,
        "EUR",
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


@pytest.mark.parametrize(
    "outcome",
    [RuntimeError("CLI weg")],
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


def test_activiteit_veroudert_alleen_na_nieuwe_documentcijfers(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    effect = _security(runtime)
    _calendar(runtime, effect)
    reader.script.append(_values(_sales()))
    document = _upload(client, effect, _TEXT)
    basis = f"/api/v1/securities/{effect}"
    snapshot = client.post(basis + "/snapshots", json={}, headers=_HEADERS)
    assert snapshot.status_code == 201, snapshot.text

    for voorstellen, aanvaard, hergeleverd, verwacht in [
        (_values(), 0, False, False),
        (_values(_sales()), 1, True, False),
        (_values(_sales("Net sales restated", "1,235")), 1, False, True),
    ]:
        reader.script.append(voorstellen)
        _reread(client, effect, document)
        run = _figures(client, effect, document)
        assert run["status"] == "gereed" and run["accepted"] == aanvaard
        assert bool(run["redelivered_observation_ids"]) is hergeleverd
        activiteit = client.get(basis + "/activiteit", headers=_HEADERS).json()
        taak = next(taak for taak in activiteit["taken"] if taak["soort"] == "Documenten lezen")
        assert taak["nieuwer_dan_snapshot"] is verwacht
        assert activiteit["snapshot_verouderd"] is verwacht

    reader.script.append(RuntimeError("model viel uit"))
    _reread(client, effect, document)
    taken = client.get(basis + "/activiteit", headers=_HEADERS).json()["taken"]
    lezen = next(taak for taak in taken if taak["soort"] == "Documenten lezen")
    assert lezen["status"] == "mislukt"
    assert lezen["gevolg"] == (
        "Deze leesactie leverde geen nieuwe cijfers op. "
        "Eerder vastgelegde cijfers uit dit document blijven beschikbaar."
    )


def test_naamcontrole_een_rapport_van_een_andere_onderneming_levert_geen_waarneming(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    # esef-tags-en-grote-jaarverslagen: geen paginacontrole meer; het model zegt het.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(replace(_values(_sales()), other_company=True))
    other = _TEXT.replace(b"Koninklijke Ahold Delhaize N.V.", b"Jumbo Groep Holding B.V.")
    document_id = _upload(client, security_id, other)

    run = _figures(client, security_id, document_id)
    assert run["status"] == "mislukt"
    assert str(run["reason"]).startswith("de tekst gaat over een andere onderneming dan ")
    assert len(reader.requests) == 1
    assert reader.requests[0].company
    assert _automatic(runtime, security_id) == []


def test_cijfers_bijwerken_zet_alleen_het_document_dat_gelezen_wordt_op_bezig(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R1-F1: na een hogere leesversie leest `aimm cijfers bijwerken` de verouderde documenten
    # één voor één; het tweede staat nog niet op `bezig` terwijl het eerste wordt gelezen.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script += [_values(), _values()]
    documents = (_upload(client, security_id, _TEXT), _upload(client, security_id, _LEASE_TEXT))
    assert [_figures(client, security_id, d)["status"] for d in documents] == ["gereed"] * 2

    monkeypatch.setattr("aimm.evidence.api.FIGURE_READ_VERSION", FIGURE_READ_VERSION + 1)
    monkeypatch.setenv("AIMM_AI_PROVIDER", reader.provider)
    seen: list[list[object]] = []
    reader.on_read = lambda: seen.append(
        [_figures(client, security_id, d)["status"] for d in documents]
    )
    reader.script += [_values(), _values()]
    assert cli.update_figures(runtime) == 0
    assert sorted(seen) == [["bezig", "gereed"], ["gereed", "bezig"]]
    assert [_figures(client, security_id, d)["status"] for d in documents] == ["gereed"] * 2


def test_cijfers_bijwerken_sluit_een_afgebroken_run_af_voor_het_volgende_document(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R2-F1: uitkomst én foutstatus van de eerste run gaan niet op; de database valt daarna
    # één keer weg. Het tweede document start pas als de eerste run op `mislukt` staat.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script += [_values(), _values()]
    _upload(client, security_id, _TEXT)
    _upload(client, security_id, _LEASE_TEXT)

    monkeypatch.setattr("aimm.evidence.api.FIGURE_READ_VERSION", FIGURE_READ_VERSION + 1)
    monkeypatch.setenv("AIMM_AI_PROVIDER", reader.provider)
    monkeypatch.setattr(cli, "_RECOVERY_PAUSE_SECONDS", 0.0)
    record = Evidence.record_figure_run
    failures = iter([True, True])

    def flaky(self: Evidence, *args: Any, **kwargs: Any) -> FigureRun | None:
        if next(failures, False):
            raise OperationalError("vastleggen", None, Exception("database weg"))
        return record(self, *args, **kwargs)

    monkeypatch.setattr(Evidence, "record_figure_run", flaky)
    recover = FigureRunRecovery.recover
    outage = iter([True])

    def down_once(self: FigureRunRecovery, *args: Any, **kwargs: Any) -> int:
        if next(outage, False):
            raise OperationalError("afsluiten", None, Exception("database weg"))
        return recover(self, *args, **kwargs)

    monkeypatch.setattr(FigureRunRecovery, "recover", down_once)

    def statuses() -> list[str]:
        # Buiten de API: een API-verzoek sluit in dit gedeelde proces zelf afgebroken runs af,
        # wat de CLI-volgorde zou verbergen.
        found = use_cases.list_documents(runtime.securities, runtime.evidence, security_id)
        return sorted(d.figures.status for d in found if d.figures is not None)

    seen: list[list[str]] = []
    reader.on_read = lambda: seen.append(statuses())
    reader.script += [_values(), _values()]
    assert cli.update_figures(runtime) == 1
    assert seen == [["bezig", "gereed"], ["bezig", "mislukt"]]
    assert statuses() == ["gereed", "mislukt"]


def test_cijfers_bijwerken_leest_zonder_ai_provider_met_de_standaard(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Bugfix cijfers-bijwerken-standaardprovider: een lege `AIMM_AI_PROVIDER` is de standaard
    # uit `load_ai_settings`, zoals in de API; de opdracht leest het verouderde document.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values())
    document = _upload(client, security_id, _TEXT)

    monkeypatch.setattr("aimm.evidence.api.FIGURE_READ_VERSION", FIGURE_READ_VERSION + 1)
    monkeypatch.delenv("AIMM_AI_PROVIDER", raising=False)
    reader.script.append(_values())
    assert cli.update_figures(runtime) == 0
    assert len(reader.requests) == 2
    assert _figures(client, security_id, document)["status"] == "gereed"
    assert use_cases.outdated_figure_documents(runtime.evidence, security_id) == ()


def test_cijfers_bijwerken_met_een_ongeldige_ai_provider_start_niets(
    runtime: Runtime,
    reader: ScriptedReader,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values())
    document = _upload(_client(runtime), security_id, _TEXT)

    # Elke figure-run van het document, ook op `bezig` of `mislukt`.
    runs = (
        "SELECT array_agg(status ORDER BY id) FROM evidence.figure_runs "  # noqa: S608 — testwaarde
        f"WHERE document_id = '{UUID(document)}'"
    )
    before = _scalar(test_database_url, runs)
    assert before == ["gereed"]
    monkeypatch.setattr("aimm.evidence.api.FIGURE_READ_VERSION", FIGURE_READ_VERSION + 1)
    monkeypatch.setenv("DATABASE_URL", test_database_url)
    monkeypatch.setenv("AIMM_AI_PROVIDER", "onbekend")
    capsys.readouterr()
    assert cli.main(["cijfers", "bijwerken"]) == 2
    error = capsys.readouterr().err
    assert "AIMM_AI_PROVIDER" in error
    assert "onbekend" not in error
    assert len(reader.requests) == 1
    assert _scalar(test_database_url, runs) == before


class _FixedText(DocumentReader):
    """Een uitlezer met vaste uitkomst in plaats van het bestand (documentketen 2a)."""

    def __init__(self, result: ExtractedText) -> None:
        self.result = result

    def extract(self, document: Document, storage_ref: str) -> ExtractedText:
        return self.result


def _extract(
    runtime: Runtime, security_id: UUID, document_id: str, result: ExtractedText
) -> DocumentExtraction | None:
    started = use_cases.start_extraction(
        runtime.evidence, security_id, UUID(document_id), datetime.now(UTC)
    )
    return use_cases.run_extraction(
        runtime.evidence,
        _FixedText(result),
        security_id,
        UUID(document_id),
        started.run_id,
        lambda: datetime.now(UTC),
    )


_SUM_TEXT = (
    "Koninklijke Ahold Delhaize N.V., jaarverslag, synthetisch.\n\n"
    "€ million            2025\nNet sales Europe    600\n\n"
    "€ million            2025\nNet sales US        634\n"
).encode()


def _sum(position: int) -> FigureProposal:
    """Netto-omzet 1.234 mln als som van de cellen op `position` en de passage erna."""
    return FigureProposal(
        "netto_omzet",
        "2025",
        position,
        "Net sales Europe",
        "2025",
        "600",
        1_000_000,
        "EUR",
        added=(FigureCell(position + 1, "Net sales US", "2025", "634", 1_000_000),),
    )


def test_documentketen_2a_verschoven_regel_houdt_waarneming_en_een_documentbron(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    # De netto-omzet is een som van twee cellen op passage 2 en 3.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_sum(2)))
    document_id = _upload(client, security_id, _SUM_TEXT)
    (first,) = _automatic(runtime, security_id)
    assert first.position == 2

    # Opnieuw uitlezen met een passage extra vooraan; de cellen staan nu op passage 3 en 4.
    passages = tuple(_SUM_TEXT.decode().split("\n\n"))
    _extract(runtime, security_id, document_id, ExtractedText("vast", "1", ("Extra", *passages)))
    # Stap 3 leest opnieuw onder een nieuwe leesversie: de waarde wordt weer gevraagd.
    monkeypatch.setattr("aimm.evidence.api.FIGURE_READ_VERSION", FIGURE_READ_VERSION + 1)
    reader.script.append(_values(_sum(3)))
    run = use_cases.start_figure_run(
        runtime.evidence, security_id, UUID(document_id), reader.provider, datetime.now(UTC)
    )
    assert _run(runtime, security_id, document_id, run.id) is not None
    assert "netto_omzet" in {q.concept for q in reader.requests[-1].questions}
    (kept,) = _automatic(runtime, security_id)
    assert (kept.id, kept.withdrawn_at, kept.position) == (first.id, None, 3)
    assert kept.figure is not None
    assert [c.position for c in kept.figure.cells] == [3, 4]
    # De toelichting naast de link noemt de celposities van de laatste levering.
    assert kept.reason.endswith(": som van p. 3 Net sales Europe 600 + p. 4 Net sales US 634")

    # Bevestiging: de documentwaarde noemt de laatste vindplaats.
    response = client.get(f"/api/v1/securities/{security_id}/confirmation", headers=_HEADERS)
    assert response.status_code == 200, response.text
    (row,) = [
        r
        for r in response.json()["rows"]
        if r["concept"] == "netto_omzet" and r["period_label"] == "2025"
    ]
    (shown,) = [v for v in row["values"] if v["origin"] == str(first.id)]
    assert (shown["source_path"], shown["observation"]["reason"]) == (kept.location, kept.reason)

    made = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, security_id, None, datetime.now(UTC)
    )
    (value,) = [v for v in made.snapshot.values if v.concept == "netto_omzet"]
    assert value.origin == "afgeleid" and value.value == Decimal(1_234_000_000)
    assert value.formula == "600000000 + 634000000"
    # De som rust op twee regels: het snapshot noemt elke regel als documentbron (2b).
    cells = [s for s in value.sources if s.source == "document"]
    assert [(s.origin, s.position, s.value, s.quote) for s in cells] == [
        (str(first.id), 3, Decimal(600_000_000), "Net sales Europe 600"),
        (str(first.id), 4, Decimal(634_000_000), "Net sales US 634"),
    ]
    assert cells[0].source_path == kept.location
    assert kept.location.endswith("passage 3")
    response = client.get(
        f"/api/v1/securities/{security_id}/snapshots/{made.snapshot.id}", headers=_HEADERS
    )
    assert response.status_code == 200, response.text
    assert response.json()["readiness"]["netto_omzet"] == "berekening"
    assert [
        s["found_position"]
        for v in response.json()["values"]
        if v["concept"] == "netto_omzet"
        for s in v["sources"]
        if s["source"] == "document"
    ] == [3, 4]

    # Een mislukte ronde laat tekst en uitkomst van de vorige geslaagde ronde staan.
    with runtime.evidence() as evidence:
        (before,) = [d for d in evidence.documents(security_id) if d.id == UUID(document_id)]
    _extract(runtime, security_id, document_id, ExtractedText("vast", "2", (), "kapot"))
    with runtime.evidence() as evidence:
        (after,) = [d for d in evidence.documents(security_id) if d.id == UUID(document_id)]
        text = evidence.passage(security_id, UUID(document_id), 3).text
        hits = evidence.search_passages(security_id, "Europe").hits
    assert before.extraction is not None
    assert after.extraction is not None
    assert (after.extraction.status, after.extraction.reason) == ("mislukt", "kapot")
    kept_fields = ("extractor", "extractor_version", "item_count", "text_run_id", "has_text")
    assert [getattr(after.extraction, f) for f in kept_fields] == [
        getattr(before.extraction, f) for f in kept_fields
    ]
    assert after.extraction.item_count == len(passages) + 1
    assert text == passages[1]
    assert [h.position for h in hits] == [3]


def _found(client: TestClient, security_id: UUID) -> dict[str, int | None]:
    """Per waarneming van de netto-omzet 2025 in Bevestiging de positie die haar link opent."""
    response = client.get(f"/api/v1/securities/{security_id}/confirmation", headers=_HEADERS)
    assert response.status_code == 200, response.text
    (row,) = [
        r
        for r in response.json()["rows"]
        if r["concept"] == "netto_omzet" and r["period_label"] == "2025"
    ]
    return {
        v["observation"]["id"]: v["observation"]["found_position"]
        for v in row["values"]
        if v["observation"]
    }


def _note_found(client: TestClient, security_id: UUID, note_id: str) -> int | None:
    response = client.get(f"/api/v1/securities/{security_id}/notes/{note_id}", headers=_HEADERS)
    assert response.status_code == 200, response.text
    (source,) = response.json()["sources"]
    assert source["available"] is True
    found: int | None = source["found_position"]
    return found


def test_documentketen_2b_een_link_vindt_de_bewaarde_tekst_of_meldt_dat_het_citaat_ontbreekt(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    # Een automatische (regel) en een handmatige waarde (citaat) en een notitie op passage 2.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_sales()))
    document_id = _upload(client, security_id, _TEXT)
    (figure,) = _automatic(runtime, security_id)
    manual = use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput("netto_omzet", "2025", "1000", "EUR", UUID(document_id), 2, "proef"),
        datetime.now(UTC),
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    passages = tuple(_TEXT.decode().split("\n\n"))
    assert manual.quote is not None
    assert manual.quote.strip() == passages[1].strip()
    content = {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {"type": "sourceReference", "attrs": {"documentId": document_id, "position": 2}}
                ],
            }
        ],
    }
    created = client.post(
        f"/api/v1/securities/{security_id}/notes",
        json={"title": "Omzet", "content": content},
        headers=_HEADERS,
    )
    assert created.status_code == 201, created.text
    note_id = created.json()["id"]
    assert _found(client, security_id) == {str(figure.id): 2, str(manual.id): 2}
    assert _note_found(client, security_id, note_id) == 2

    # Normaal: de passage schuift één plek op zonder nieuwe cijferrun; elke link vindt haar.
    _extract(runtime, security_id, document_id, ExtractedText("vast", "1", ("Extra", *passages)))
    assert _found(client, security_id) == {str(figure.id): 3, str(manual.id): 3}
    assert _note_found(client, security_id, note_id) == 3
    made = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, security_id, None, datetime.now(UTC)
    )
    response = client.get(
        f"/api/v1/securities/{security_id}/snapshots/{made.snapshot.id}", headers=_HEADERS
    )
    assert response.status_code == 200, response.text
    sources = [
        s
        for v in response.json()["values"]
        if v["concept"] == "netto_omzet"
        for s in v["sources"]
        if s["source"] == "document"
    ]
    assert sources
    assert {s["found_position"] for s in sources} == {3}
    assert all(s["quote"] for s in sources)

    # Faalgeval: de tekst is weg; geen link wijst naar een passage zonder die tekst.
    _extract(runtime, security_id, document_id, ExtractedText("vast", "2", ("Extra", "Anders")))
    assert _found(client, security_id) == {str(figure.id): None, str(manual.id): None}
    assert _note_found(client, security_id, note_id) is None
    response = client.get(
        f"/api/v1/securities/{security_id}/snapshots/{made.snapshot.id}", headers=_HEADERS
    )
    assert {
        s["found_position"]
        for v in response.json()["values"]
        for s in v["sources"]
        if s["source"] == "document"
    } == {None}


def test_documentketen_2b_een_cijferrun_legt_alleen_vast_op_de_uitleesronde_die_hij_las(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    # Normaal: de run bij het uploaden leest en schrijft op dezelfde uitleesronde.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_sales()))
    document_id = _upload(client, security_id, _TEXT)
    with runtime.evidence() as evidence:
        (document,) = [d for d in evidence.documents(security_id) if d.id == UUID(document_id)]
    assert document.figures is not None
    assert document.extraction is not None
    assert document.figures.status == "gereed"
    assert document.figures.text_run_id == document.extraction.text_run_id
    before = _automatic(runtime, security_id)
    assert len(before) == 1

    # Faalgeval: terwijl een run loopt, wordt het document opnieuw uitgelezen; de run eindigt
    # nog vóór de automatische start. Die start verdringt hem niet: de keuze volgt de
    # toestand bij het vastleggen van de tekst.
    passages = tuple(_TEXT.decode().split("\n\n"))
    run = use_cases.start_figure_run(
        runtime.evidence, security_id, UUID(document_id), reader.provider, datetime.now(UTC)
    )

    def reread(extra: str) -> DocumentExtraction:
        extraction = _extract(
            runtime, security_id, document_id, ExtractedText("vast", "1", (extra, *passages))
        )
        assert extraction is not None
        assert extraction.status == "gereed"
        return extraction

    extraction = reread("Extra")
    reader.script.append(_values(_sales(shown="1,235", label="Net sales restated")))
    done = _run(runtime, security_id, document_id, run.id)
    assert done is not None
    assert (done.status, done.reason) == ("mislukt", "document intussen opnieuw uitgelezen")
    assert _after(runtime, reader, security_id, document_id, extraction) is None
    assert _automatic(runtime, security_id) == before
    # Documenten toont die run als laatste, met de reden.
    shown = _figures(client, security_id, document_id)
    assert (shown["id"], shown["status"], shown["reason"]) == (
        str(run.id),
        "mislukt",
        "document intussen opnieuw uitgelezen",
    )

    # Normaal: liep er bij de volgende uitleesronde geen run, dan start die vanzelf.
    reader.script.append(_values(_sales()))
    again = _after(runtime, reader, security_id, document_id, reread("Nog meer"))
    assert again is not None
    assert again.status == "gereed"


def _after(
    runtime: Runtime,
    reader: ScriptedReader,
    security_id: UUID,
    document_id: str,
    extraction: DocumentExtraction | None,
) -> FigureRun | None:
    return use_cases.read_figures_after_extraction(
        runtime.securities,
        runtime.evidence,
        reader,
        security_id,
        UUID(document_id),
        extraction,
        lambda: datetime.now(UTC),
        recovery=runtime.figure_run_recovery,
    )


def _use(client: TestClient, security_id: UUID, document_id: str) -> dict[str, Any]:
    response = client.get(_documents(security_id), headers=_HEADERS)
    assert response.status_code == 200, response.text
    (document,) = [d for d in response.json() if d["id"] == document_id]
    gevolgen: dict[str, Any] = document["gevolgen"]
    return gevolgen


def test_documentketen_2b_een_notitiebron_houdt_het_verwijderen_van_haar_document_tegen(
    runtime: Runtime, client: TestClient, reader: ScriptedReader, test_database_url: str
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values(_sales()))
    document_id = _upload(client, security_id, _TEXT)
    reference = {"type": "sourceReference", "attrs": {"documentId": document_id, "position": 2}}
    content = {"type": "doc", "content": [{"type": "paragraph", "content": [reference]}]}
    created = client.post(
        f"/api/v1/securities/{security_id}/notes",
        json={"title": "Omzet", "content": content},
        headers=_HEADERS,
    )
    assert created.status_code == 201, created.text
    note = created.json()
    citations = (
        "SELECT count(*) FROM evidence.citations c JOIN equity_intelligence.note_citations n "  # noqa: S608 — testdata
        f"ON n.citation_id = c.id WHERE c.document_id = '{document_id}'"
    )
    assert _scalar(test_database_url, citations) == 1

    # Faalgeval: de notitie citeert het document; verwijderen trekt alleen in.
    gevolgen = _use(client, security_id, document_id)
    assert [(t["soort"], t["id"]) for t in gevolgen["tegenhouders"]] == [("notitie", note["id"])]
    params = {k: gevolgen[k] for k in ("uitkomst", "waarnemingen")}
    refused = client.delete(_documents(security_id, document_id), params=params, headers=_HEADERS)
    assert refused.status_code != 204, refused.text
    assert _scalar(test_database_url, citations) == 1

    # Normaal: zonder de bronverwijzing gaat het document weg, met zijn citaten.
    empty = {"type": "doc", "content": [{"type": "paragraph"}]}
    updated = client.put(
        f"/api/v1/securities/{security_id}/notes/{note['id']}",
        json={"title": "Omzet", "content": empty, "revision": note["revision"]},
        headers=_HEADERS,
    )
    assert updated.status_code == 200, updated.text
    gevolgen = _use(client, security_id, document_id)
    assert gevolgen["tegenhouders"] == []
    params = {k: gevolgen[k] for k in ("uitkomst", "waarnemingen")}
    deleted = client.delete(_documents(security_id, document_id), params=params, headers=_HEADERS)
    assert deleted.status_code == 204, deleted.text
    left = f"SELECT count(*) FROM evidence.citations WHERE document_id = '{document_id}'"  # noqa: S608 — testdata
    assert _scalar(test_database_url, left) == 0

    # Faalgeval: een bron op een lege pagina van een deels leesbaar document krijgt geen
    # (leeg) citaat; Notities meldt "citaat ontbreekt" en verwijderen wordt niet tegengehouden.
    reader.script.append(_values(_sales()))
    document_id = _upload(client, security_id, _TEXT + b"\nlege pagina")
    _extract(runtime, security_id, document_id, ExtractedText("vast", "1", ("Omzet", " \n ")))
    reference = {"type": "sourceReference", "attrs": {"documentId": document_id, "position": 2}}
    content = {"type": "doc", "content": [{"type": "paragraph", "content": [reference]}]}
    created = client.post(
        f"/api/v1/securities/{security_id}/notes",
        json={"title": "Leeg", "content": content},
        headers=_HEADERS,
    )
    assert created.status_code == 201, created.text
    left = f"SELECT count(*) FROM evidence.citations WHERE document_id = '{document_id}'"  # noqa: S608 — testdata
    assert _scalar(test_database_url, left) == 0
    assert _note_found(client, security_id, created.json()["id"]) is None
    assert _use(client, security_id, document_id)["tegenhouders"] == []


_PDF = b"%PDF-1.7\nsynthetisch jaarverslag\n%%EOF\n"


def test_documentketen_2b_alleen_een_waarneming_van_voor_2b_houdt_zonder_tekst_haar_pagina(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    # Een PDF zonder uitgelezen tekst: een nieuwe waarneming krijgt geen citaat.
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    response = client.post(
        _documents(security_id),
        params={"filename": "scan.pdf", "source_type": "presentatie"},
        content=_PDF,
        headers=_HEADERS | {"Content-Type": "application/pdf"},
    )
    assert response.status_code in {200, 201}, response.text
    document_id = response.json()["id"]
    new = use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput("netto_omzet", "2025", "1000", "EUR", UUID(document_id), 1, "scan"),
        datetime.now(UTC),
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    assert (new.quote, new.before_2b) == (None, False)
    # Dezelfde waarneming zoals van vóór 2b vastgelegd (alleen `before_2b` anders).
    old = UUID("00000000-0000-4000-8000-0000000002b0")
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "WITH t AS (SELECT * FROM evidence.manual_observations WHERE id = :new) "
                    "INSERT INTO evidence.manual_observations SELECT (jsonb_populate_record("
                    "NULL::evidence.manual_observations, to_jsonb(t) || jsonb_build_object("
                    "'id', CAST(:old AS text), 'before_2b', true, 'value', 999))).* FROM t"
                ),
                {"new": new.id, "old": old},
            )
    finally:
        engine.dispose()
    # Faalgeval: de nieuwe toont 'citaat ontbreekt'; normaal: de oude houdt haar pagina.
    assert _found(client, security_id) == {str(new.id): None, str(old): 1}


_HTML = (
    b"<html><body><p>Koninklijke Ahold Delhaize N.V., jaarverslag, synthetisch.</p>"
    b"<p>(\xe2\x82\xac million)</p><table><tr><td></td><td>2025</td></tr>"
    b"<tr><td>Net sales</td><td>1,234</td></tr></table></body></html>"
)


def test_documentketen_3_cijfers_bijwerken_herleest_html_eenmaal_en_laat_pdf_staan(
    runtime: Runtime,
    client: TestClient,
    reader: ScriptedReader,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    reader.script.append(_values())
    response = client.post(
        _documents(security_id),
        params={"filename": "jaarverslag.html", "source_type": "jaarverslag"},
        content=_HTML,
        headers=_HEADERS | {"Content-Type": "text/html"},
    )
    assert response.status_code in {200, 201}, response.text
    html = UUID(response.json()["id"])
    response = client.post(
        _documents(security_id),
        params={"filename": "scan.pdf", "source_type": "presentatie"},
        content=_PDF,
        headers=_HEADERS | {"Content-Type": "application/pdf"},
    )
    assert response.status_code in {200, 201}, response.text
    pdf = UUID(response.json()["id"])

    def extractions() -> dict[UUID, tuple[UUID, str | None]]:
        found = use_cases.list_documents(runtime.securities, runtime.evidence, security_id)
        return {
            d.id: (d.extraction.run_id, d.extraction.extractor_version)
            for d in found
            if d.extraction is not None
        }

    runs = (
        "SELECT count(*) FROM evidence.figure_runs "  # noqa: S608 — testwaarde
        f"WHERE document_id = '{html}'"
    )
    before = extractions()
    assert _scalar(test_database_url, runs) == 1
    assert len(reader.requests) == 1

    # Alleen een hogere extractorversie: de catalogus- en leesversie blijven gelijk.
    monkeypatch.setattr("aimm.evidence.api.HTML_EXTRACTOR_VERSION", "99")
    monkeypatch.setenv("AIMM_AI_PROVIDER", reader.provider)
    reader.script.append(_values())
    assert cli.update_figures(runtime) == 0

    after = extractions()
    assert after[html][0] != before[html][0]
    assert after[html][1] == "99"
    assert after[pdf] == before[pdf]
    assert _scalar(test_database_url, runs) == 2
    assert len(reader.requests) == 2
    assert _figures(client, security_id, str(html))["status"] == "gereed"

    # Herhaling start niets.
    assert cli.update_figures(runtime) == 0
    assert extractions() == after
    assert _scalar(test_database_url, runs) == 2
    assert len(reader.requests) == 2


def test_broncontrole_opdracht_leest_de_eerste_bronpost_na_ook_als_ze_bruikbaar_is(  # noqa: PLR0915 — één tijdlijn
    runtime: Runtime, client: TestClient, reader: ScriptedReader, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Broncontrole-opdracht: de knop start via de API de bestaande cijferrun met de omzet 2025
    als extra vraag, al is die uit ESEF bruikbaar; buiten de voorwaarden start niets."""
    security_id = _security(runtime)
    listings = use_cases.get_security(runtime.securities, security_id).listings
    with runtime.securities() as securities:
        securities.add_provider_identifier(
            security_id, listings[0].id, ProviderIdentifierInput("esef", LEI, _FROM)
        )
    _esef(runtime, security_id, Revenue="1234000000")
    # Automatisch nalezen: de gewone cijferrun vraagt de ESEF-omzet al (zonder extra vraag).
    reader.script.append(_values())
    document_id = _upload(client, security_id, _TEXT)
    assert ("netto_omzet", "2025") in {(q.concept, q.period) for q in reader.requests[-1].questions}
    assert reader.requests[-1].extra == ()
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    run = SimpleNamespace(
        effect_id=security_id,
        calculation_version=18,
        uitvoer={
            "broncontrole": {
                "status": "bruikbaar",
                "posten": [
                    {"post": "opening.cash", "afstand": None, "zekerheid": "één bron"},
                    {"post": "opening.omzet", "afstand": "0.03", "zekerheid": "één bron"},
                ],
            }
        },
        opgeloste_invoer={
            "herkomst": {
                "opening.omzet": {
                    "verwijzing": {"snapshot": "netto_omzet", "periode": {"label": "2025"}}
                }
            }
        },
    )
    monkeypatch.setattr(Runs, "toon", lambda _self, _run_id: run)
    path = f"/api/v1/securities/{security_id}/analyses/{uuid4()}/broncontrole"
    origin = _HEADERS | {"Origin": "http://aimm-test.localhost"}
    # R1-F2: een rechtstreeks toegevoegd en uitgelezen jaarverslag zonder waarneming telt.
    with runtime.dossier() as dossier:
        assert broncontrole_opdracht.opdracht(dossier, cast(Any, run)) == (
            broncontrole_opdracht.BroncontroleOpdracht("opening.omzet", "2025", 1)
        )
    # Het document draagt een andere waarde over 2025 (zoals de pensioenpost op het Ahold
    # Q4-bericht, dat zonder zoekrun via een URL binnenkwam): het hoort bij boekjaar 2025.
    use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput(
            "pensioenverplichtingen", "2025", "504000000", "EUR", UUID(document_id), 2, "proef"
        ),
        datetime.now(UTC),
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    with runtime.dossier() as dossier:
        assert broncontrole_opdracht.opdracht(dossier, cast(Any, run)) == (
            broncontrole_opdracht.BroncontroleOpdracht("opening.omzet", "2025", 1)
        )

    # R1-F4: zonder extra vraag geen afwijzing voor de omzet (de run bij het toevoegen); met
    # extra vraag en zonder gevonden waarde een afwijzing met reden in Documenten.
    assert _figures(client, security_id, document_id)["rejections"] == []
    reader.script.append(_values())
    assert client.post(path, headers=origin).status_code == 202
    figures = _figures(client, security_id, document_id)
    assert (figures["status"], figures["rejected"]) == ("gereed", 1)
    assert figures["rejections"] == [
        {
            "concept": "netto_omzet",
            "period": "2025",
            "position": None,
            "reason": "broncontrole: geen waarde voor deze post en periode in dit document",
        }
    ]

    reader.script.append(_values(_sales()))
    response = client.post(path, headers=origin)
    assert response.status_code == 202, response.text
    assert [r["status"] for r in response.json()] == ["bezig"]
    assert ("netto_omzet", "2025") in {(q.concept, q.period) for q in reader.requests[-1].questions}
    (value,) = _automatic(runtime, security_id)
    assert (value.value, value.document_id) == (Decimal(1_234_000_000), UUID(document_id))
    assert value.quote and "1,234" in value.quote
    assert _figures(client, security_id, document_id)["status"] == "gereed"

    # Faalgevallen: het document onderbouwt de post nu, dus melding zonder knop en geen run;
    # een post met zekerheid "bevestigd" valt buiten de opdracht.
    with runtime.evidence() as evidence:
        target = evidence.source_check_target(company_id, security_id, "netto_omzet", "2025", None)
    assert target.questions == (("netto_omzet", "2025"),)
    assert target.documents == ()
    asked = len(reader.requests)
    response = client.post(path, headers=origin)
    assert response.status_code == 422, response.text
    assert response.json()["detail"] == (
        "Geen extra jaarverslag of kwartaalbericht voor 2025 in het dossier."
    )
    run.uitvoer["broncontrole"]["posten"][1]["zekerheid"] = "bevestigd"
    with runtime.dossier() as dossier:
        assert broncontrole_opdracht.opdracht(dossier, cast(Any, run)) is None
    assert client.post(path, headers=origin).status_code == 422
    assert len(reader.requests) == asked
    assert _figures(client, security_id, document_id)["status"] == "gereed"

    # R1-F3: een standgrootheid op een boekjaareinde kan de cijferrun vragen; op een datum die
    # geen kalenderperiode afsluit (een kwartaal) niet: geen knop, geen melding, en de
    # start-API weigert zonder run.
    with runtime.evidence() as evidence:
        (year,) = [p for p in evidence.fiscal_years(security_id) if p.label == "2025"]
    run.uitvoer["broncontrole"]["posten"] = [
        {"post": "opening.cash", "afstand": "0.01", "zekerheid": "één bron"}
    ]
    for datum, verwacht in (
        (year.end, broncontrole_opdracht.BroncontroleOpdracht("opening.cash", str(year.end), 1)),
        (date(2025, 9, 28), None),
    ):
        run.opgeloste_invoer["herkomst"]["opening.cash"] = {
            "verwijzing": {"snapshot": "liquide_middelen", "datum": datum.isoformat()}
        }
        with runtime.dossier() as dossier:
            assert broncontrole_opdracht.opdracht(dossier, cast(Any, run)) == verwacht
    # Bugfix dataset-voor-elk-aandeel (R1-F2): het schuldtotaal leest alleen een document als
    # geen bronwaarde telt (`open_requirements`); de broncontrole vraagt het nooit.
    with runtime.evidence() as evidence:
        debt = evidence.source_check_target(
            company_id, security_id, "bruto_schuld_totaal", None, year.end
        )
    assert (debt.questions, debt.documents) == ((), ())
    assert client.post(path, headers=origin).status_code == 422
    assert len(reader.requests) == asked


def test_automatisch_nalezen_vraagt_een_omzet_met_een_bron_en_bevestigt_binnen_een_half_procent(
    runtime: Runtime, client: TestClient, reader: ScriptedReader
) -> None:
    """De gewone cijferrun vraagt de omzet 2025 die alleen ESEF draagt; een documentwaarde 0,3%
    lager bevestigt haar en de ESEF-waarde blijft tellen. Daarna rust de omzet op twee
    bronnen: een volgend document krijgt dezelfde vraag als voorheen, zonder de omzet."""
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    _esef(runtime, security_id, Revenue="1234000000")

    reader.script.append(_values(_sales(shown="1,230")))
    document_id = _upload(client, security_id, _TEXT.replace(b"1,234", b"1,230"))

    (request,) = reader.requests
    assert ("netto_omzet", "2025") in {(q.concept, q.period) for q in request.questions}
    before = {(q.concept, q.period) for q in request.questions}
    now = datetime.now(UTC)
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, now)
    (row,) = [
        r
        for r in view.overview.rows
        if r.concept == "netto_omzet" and r.period is not None and r.period.label == "2025"
    ]
    assert row.status == "bevestigd" and row.usable
    (documentwaarde,) = [v for v in row.values if v.observation is not None]
    assert documentwaarde.observation is not None
    assert documentwaarde.observation.document_id == UUID(document_id)
    assert documentwaarde.observation.value == Decimal(1_230_000_000)
    assert documentwaarde.observation.quote and "1,230" in documentwaarde.observation.quote
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, security_id, now.date(), now
    ).snapshot
    (omzet,) = [
        v
        for v in snapshot.values
        if v.concept == "netto_omzet" and v.period is not None and v.period.label == "2025"
    ]
    assert omzet.value == Decimal(1_234_000_000) and omzet.document_confirmed
    assert [s.source for s in omzet.sources] == ["esef", "document"]

    reader.script.append(_values())
    _upload(client, security_id, _TEXT)
    assert ("netto_omzet", "2025") not in {
        (q.concept, q.period) for q in reader.requests[-1].questions
    }
    assert {(q.concept, q.period) for q in reader.requests[-1].questions} == before - {
        ("netto_omzet", "2025")
    }


def test_ai_beurten_een_beurt_met_en_zonder_verbruik_is_terug_te_lezen(runtime: Runtime) -> None:
    security_id = uuid4()
    claude = AiUsage("claude", "testmodel", 12, 3400, 560, 78, Decimal("0.0123"))
    use_cases.record_ai_turn(runtime.evidence, "cijfers lezen", security_id, claude)
    use_cases.record_ai_turn(runtime.evidence, "aanbeveling", security_id, AiUsage("codex", None))

    totals = {(t.kind, t.provider): t for t in use_cases.ai_usage(runtime.evidence, None)}

    read = totals["cijfers lezen", "claude"]
    assert (read.turns, read.unknown, read.input_tokens, read.cache_read_tokens) == (1, 0, 12, 3400)
    assert (read.cache_write_tokens, read.output_tokens, read.cost_usd) == (
        560,
        78,
        Decimal("0.0123"),
    )
    empty = totals["aanbeveling", "codex"]
    assert (empty.turns, empty.unknown, empty.input_tokens, empty.cost_usd) == (1, 1, 0, None)
    assert use_cases.ai_usage(runtime.evidence, date.max) == ()


def test_ai_beurten_een_mislukte_vastlegging_laat_de_beurt_doorgaan(runtime: Runtime) -> None:
    kind = cast(AiTurnKind, "onbekende soort")

    use_cases.record_ai_turn(runtime.evidence, kind, uuid4(), AiUsage("claude", "testmodel", 1))

    assert use_cases.ai_usage(runtime.evidence, None) == ()
