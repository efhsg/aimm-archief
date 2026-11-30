"""Handmatige API, opslag/citaten en behoud van advies/PDF na een mislukte herpoging."""

import copy
import io
import json
import sys
import threading
from datetime import UTC, date, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from test_aanbevelingsopdracht import advies_json
from test_document_url_integration import FakeWeb
from test_documenten_actueel import _CALENDAR
from test_keuze_snapshot_integration import client, runtime
from test_runopslag_integration import Analyse, _aannames, _nieuwe_run, _snapshot, analyse
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _calendar, _security, _upload

from aimm.application import aanbevelingsopdracht, cli, http, use_cases
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.bootstrap import Runtime
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.actualiteit import periods_until
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import Evidence
from aimm.evidence.contracts import (
    FiscalPeriodInput,
    HeadlessReading,
    ReportCandidate,
    ReportCandidateResult,
    ReportFinding,
    ReportSearch,
    ReportSearchRequest,
)

__all__ = ("analyse", "client", "runtime")
pytestmark = pytest.mark.integration


def dekking(  # noqa: PLR0913, PLR0917 — periodegat voor de overlapproef
    runtime: Runtime,
    url: str,
    effect: UUID,
    document: UUID,
    peil: date,
    zonder: tuple[str, ...] = (),
) -> None:
    with runtime.dossier() as dossier:
        security = dossier.securities.get_security(effect)
        calendar = dossier.evidence.fiscal_calendar(security.company_id)
    periods = tuple(p for p in periods_until(calendar, peil) if p.end <= peil)
    search = ReportSearch(
        uuid4(),
        effect,
        "gereed",
        datetime.now(UTC),
        "codex",
        periods,
        finished_at=datetime.now(UTC),
        candidates=tuple(
            ReportCandidateResult(
                "https://example.org/proef", p.label, "al aanwezig", document_id=document
            )
            for p in periods
            if p.label not in zonder
        ),
    )
    engine = create_engine(url)
    try:
        with Session(engine) as session, session.begin():
            PostgresEvidenceStore(session).start_report_search(search)
    finally:
        engine.dispose()


class TestSchrijver:
    __test__ = False
    provider = "codex"

    def __init__(self) -> None:
        self.mislukt = False
        self.vragen: list[str] = []
        self.raw: dict[str, Any] = {}

    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
        self.vragen.append(text)
        if self.mislukt:
            return HeadlessReading(cli_version="test-cli", model="testmodel", reason="Proeffout")
        data = json.loads(text[text.index('{"P"') :])
        bron = {k: data["passages"][0][k] for k in ("document_id", "position")}
        bron["positie"] = bron.pop("position")
        raw = advies_json()
        raw["dragende_aannames"][0]["bronnen"] = [bron]
        for deel in raw["onderbouwing"].values():
            deel["bronnen"] = [bron]
        del raw["onderbouwing"]["volgmoment"]
        self.raw = raw
        return HeadlessReading(raw, "test-cli", "testmodel")


def test_ingehaalde_opdracht_kan_nieuwere_q3_zoektocht_niet_afbreken(  # noqa: PLR0915 — twee overlappende opdrachten tot en met adviesopslag
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    effect = _security(runtime, AHOLD)
    peil = date(2026, 12, 4)
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, peil, datetime(2026, 12, 4, tzinfo=UTC)
    ).snapshot
    run = UUID(_nieuwe_run(analyse, snapshot, effect, _aannames()))
    for p in _CALENDAR:
        use_cases.record_fiscal_period(
            runtime.securities,
            runtime.evidence,
            effect,
            FiscalPeriodInput(p.kind, p.label, p.start, p.end, "Proefkalender"),
        )
    document = UUID(_upload(client, effect))
    dekking(runtime, test_database_url, effect, document, peil, zonder=("2026-Q3",))
    with runtime.dossier() as dossier:
        assert dossier.evidence.document_actualiteit(effect, peil).missing == ("2026-Q3",)
    runtime.adviesschrijver = TestSchrijver()
    web = FakeWeb()
    web.serve("https://example.org/q3", b"Ahold Delhaize Q3 2026: omzet groeit.\n", "text/plain")
    runtime.web_source = web
    oud_wacht = threading.Event()
    nieuw_zoekt = threading.Event()
    oud_klaar = threading.Event()
    fouten: list[BaseException] = []
    oud = aanbevelingsopdracht.start(runtime.dossier, effect, run, "codex")
    origineel = use_cases.start_aanbeveling_report_search

    def vertraagde_start(*args: Any, **kwargs: Any) -> Any:
        if args[2].id == oud.id:
            oud_wacht.set()
            assert nieuw_zoekt.wait(15)
        return origineel(*args, **kwargs)

    class Zoeker:
        provider: Literal["codex", "claude"] = "codex"
        aanroepen = 0

        def find(self, request: ReportSearchRequest) -> ReportFinding:
            self.aanroepen += 1
            assert "2026-Q3" in {p.label for p in request.periods}
            nieuw_zoekt.set()
            assert oud_klaar.wait(15)
            with runtime.dossier() as dossier:
                assert dossier.opdrachten is not None
                laatste = dossier.opdrachten.laatste(run)
                assert laatste is not None and laatste.status == "bezig"
                search = dossier.evidence.report_search(effect)
                assert search is not None and search.status == "bezig"
            return ReportFinding(
                "test-cli",
                "testmodel",
                tuple(
                    ReportCandidate("https://example.org/q3", "Q3", "kwartaalbericht", p.label)
                    for p in request.periods
                ),
            )

    zoeker = Zoeker()
    runtime.report_finder = zoeker
    monkeypatch.setattr(use_cases, "start_aanbeveling_report_search", vertraagde_start)

    def oude_uitvoer() -> None:
        try:
            http._aanbeveling_achtergrond(runtime, effect, oud)
        except BaseException as error:
            fouten.append(error)
        finally:
            oud_klaar.set()

    thread = threading.Thread(target=oude_uitvoer)
    thread.start()
    try:
        assert oud_wacht.wait(15)
        nieuw = aanbevelingsopdracht.start(runtime.dossier, effect, run, "codex")
        http._aanbeveling_achtergrond(runtime, effect, nieuw)
    finally:
        nieuw_zoekt.set()
        thread.join(20)
    assert not thread.is_alive() and not fouten
    assert zoeker.aanroepen == 1
    with runtime.dossier() as dossier:
        assert dossier.opdrachten is not None
        laatste = dossier.opdrachten.laatste(run)
        assert laatste is not None and laatste.id == nieuw.id
        assert laatste.status == "gereed", laatste.reden
        assert len(dossier.equity_intelligence.recommendations(run)) == 1


def test_api_202_404_en_rapport_na_mislukte_herpoging(  # noqa: PLR0915 — opdracht, herpoging en CLI-teruglezen
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    effect = _security(runtime)
    run = UUID(_nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames()))
    _calendar(runtime, effect)
    document = UUID(_upload(client, effect))
    dekking(runtime, test_database_url, effect, document, date(2026, 11, 3))
    schrijver = TestSchrijver()
    runtime.adviesschrijver = schrijver
    basis = f"/api/v1/securities/{effect}/analyses/{run}"
    actie = basis + "/aanbevelingsopdracht"
    assert client.post(actie).status_code == 401

    ander_effect = _security(runtime, ASML)
    ander = client.post(actie.replace(str(effect), str(ander_effect)), headers=_HEADERS)
    assert ander.status_code == 404
    with runtime.dossier() as dossier:
        assert dossier.opdrachten is not None and dossier.opdrachten.laatste(run) is None
    gestart = client.post(actie, headers=_HEADERS)
    assert gestart.status_code == 202 and gestart.json()["status"] == "bezig"
    detail = client.get(basis, headers=_HEADERS).json()
    assert detail["aanbevelingsopdracht"]["status"] == "gereed", detail["aanbevelingsopdracht"]
    advies = detail["aanbevelingen"][0]
    assert advies["auteur"].startswith("AIMM · codex testmodel · ")
    assert all(r["veld"] != "volgmoment" for r in advies["onderbouwing"])
    b = advies["dragende_aannames"][0]["bronnen"][0]
    with runtime.evidence() as evidence:
        citaat = evidence.citations((UUID(b["citaat_id"]),))[UUID(b["citaat_id"])]
        passages = evidence.aanbevelingspassages(effect, date(2026, 11, 3))
    assert (citaat.text, citaat.extraction_run) == (passages[0][0].text, passages[0][1])
    assert citaat.location == "passage 1"
    pdf = client.get(basis + "/rapport.pdf", headers=_HEADERS)
    assert pdf.status_code == 200, pdf.text
    schrijver.mislukt = True
    assert client.post(actie, headers=_HEADERS).status_code == 202
    na = client.get(basis, headers=_HEADERS).json()
    assert na["aanbevelingsopdracht"]["status"] == "mislukt"
    assert na["aanbevelingsopdracht"]["reden"] == "Proeffout"
    assert na["aanbevelingen"] == detail["aanbevelingen"]
    herhaald = client.get(basis + "/rapport.pdf", headers=_HEADERS)
    assert herhaald.status_code == 200 and herhaald.content == pdf.content
    # Dezelfde validatie geldt voor de CLI-use-case: oude tekst mag niet nieuw worden opgeslagen.
    with pytest.raises(ValueError, match="onderbouwing"):
        aanbeveling_vastleggen(
            runtime.dossier,
            run,
            AanbevelingInput("HOUDEN", "These", ("oude tekst",), "Tegenbewijs", "CLI"),
        )
    invalid = advies_json()
    invalid["onderbouwing"]["volgmoment"]["datum"] = "2020-01-01"
    with pytest.raises(ValueError, match="na de koersdatum"):
        aanbeveling_vastleggen(
            runtime.dossier, run, TypeAdapter(AanbevelingInput).validate_python(invalid)
        )

    # Ook het CLI-transport schrijft via dezelfde contractcontrole.
    geldig = copy.deepcopy(schrijver.raw)
    geldig["onderbouwing"]["volgmoment"] = {
        **copy.deepcopy(geldig["onderbouwing"]["kans"]),
        "datum": "2027-03-01",
        "drempel": {"begrip": "slotkoers EUR", "periode": "2027-Q1", "waarde": 2.5},
    }
    for raw, verwacht in (
        (schrijver.raw, 0),
        (invalid, 1),
        (geldig, 0),
        ({**schrijver.raw, "onbekend": "x"}, 1),
    ):
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(raw)))
        assert (
            cli._run(
                runtime, cli._parser().parse_args(["aanbeveling", "vastleggen", str(run)]), None
            )
            == verwacht
        )

    with runtime.dossier() as dossier:
        opgeslagen = dossier.equity_intelligence.recommendations(run)[0]
    volg = next(r for r in opgeslagen.onderbouwing if r.veld == "volgmoment")
    assert volg.datum == "2027-03-01"
    assert volg.drempel == {"begrip": "slotkoers EUR", "periode": "2027-Q1", "waarde": "2.5"}


@pytest.mark.parametrize("afronding", ["tijdens_wachten", "tussen_lezingen"])
def test_nieuwste_opdracht_wacht_op_q3_extractie_van_oudere_opdracht(  # noqa: PLR0913, PLR0915, PLR0917 — overlappende keten met twee afrondingsmomenten
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    afronding: str,
) -> None:
    effect = _security(runtime, AHOLD)
    peil = date(2026, 12, 4)
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, peil, datetime(2026, 12, 4, tzinfo=UTC)
    ).snapshot
    run = UUID(_nieuwe_run(analyse, snapshot, effect, _aannames()))
    for p in _CALENDAR:
        use_cases.record_fiscal_period(
            runtime.securities,
            runtime.evidence,
            effect,
            FiscalPeriodInput(p.kind, p.label, p.start, p.end, "Proefkalender"),
        )
    document = UUID(_upload(client, effect))
    dekking(runtime, test_database_url, effect, document, peil, zonder=("2026-Q3",))
    schrijver = TestSchrijver()
    runtime.adviesschrijver = schrijver
    web = FakeWeb()
    web.serve("https://example.org/q3", b"Ahold Delhaize Q3 2026: omzet groeit.\n", "text/plain")
    runtime.web_source = web

    class Zoeker:
        provider: Literal["codex", "claude"] = "codex"
        aanroepen = 0

        def find(self, request: ReportSearchRequest) -> ReportFinding:
            self.aanroepen += 1
            return ReportFinding(
                "test-cli",
                "testmodel",
                tuple(
                    ReportCandidate("https://example.org/q3", "Q3", "kwartaalbericht", p.label)
                    for p in request.periods
                ),
            )

    zoeker = Zoeker()
    runtime.report_finder = zoeker
    extractie_gestart = threading.Event()
    nieuw_wacht = threading.Event()
    extractie_klaar = threading.Event()
    fouten: list[BaseException] = []
    origineel = use_cases.run_extraction
    extracties: list[UUID] = []
    lees_passages = Evidence.aanbevelingspassages
    lees_extractie = Evidence.extraction_source
    eerste_lezing = threading.Event()
    status_gereed = threading.Event()

    def passages(self: Evidence, *args: Any, **kwargs: Any) -> Any:
        resultaat = lees_passages(self, *args, **kwargs)
        if afronding == "tussen_lezingen" and not eerste_lezing.is_set():
            assert threading.current_thread() is threading.main_thread()
            assert extractie_gestart.is_set()
            actueel = self.document_actualiteit(effect, peil)
            assert actueel.document_id not in {p.document_id for p, _ in resultaat}
            eerste_lezing.set()
            nieuw_wacht.set()
            assert extractie_klaar.wait(15)
        return resultaat

    def extractie(self: Evidence, *args: Any, **kwargs: Any) -> Any:
        resultaat = lees_extractie(self, *args, **kwargs)
        if eerste_lezing.is_set() and threading.current_thread() is threading.main_thread():
            assert resultaat[0].extraction is not None
            assert resultaat[0].extraction.status == "gereed"
            status_gereed.set()
        return resultaat

    def vertraagde_extractie(*args: Any, **kwargs: Any) -> Any:
        extracties.append(args[4])
        extractie_gestart.set()
        assert nieuw_wacht.wait(15)
        try:
            return origineel(*args, **kwargs)
        finally:
            extractie_klaar.set()

    def wacht(seconden: float) -> None:
        assert afronding == "tijdens_wachten"
        # De nieuwste opdracht heeft dekking gelezen, maar nog geen Q3-passages.
        with runtime.dossier() as dossier:
            actueel = dossier.evidence.document_actualiteit(effect, peil)
            assert actueel.status == "actueel"
            assert actueel.document_id not in {
                p.document_id for p, _ in dossier.evidence.aanbevelingspassages(effect, peil)
            }
        nieuw_wacht.set()
        assert extractie_klaar.wait(15)

    monkeypatch.setattr(use_cases, "run_extraction", vertraagde_extractie)
    monkeypatch.setattr(aanbevelingsopdracht, "sleep", wacht)
    monkeypatch.setattr(Evidence, "aanbevelingspassages", passages)
    monkeypatch.setattr(Evidence, "extraction_source", extractie)
    oud = aanbevelingsopdracht.start(runtime.dossier, effect, run, "codex")

    def oude_uitvoer() -> None:
        try:
            http._aanbeveling_achtergrond(runtime, effect, oud)
        except BaseException as error:
            fouten.append(error)

    thread = threading.Thread(target=oude_uitvoer)
    thread.start()
    try:
        assert extractie_gestart.wait(15)
        nieuw = aanbevelingsopdracht.start(runtime.dossier, effect, run, "codex")
        http._aanbeveling_achtergrond(runtime, effect, nieuw)
    finally:
        nieuw_wacht.set()
        thread.join(20)
    assert not thread.is_alive() and not fouten
    assert nieuw_wacht.is_set() and len(extracties) == 1 and zoeker.aanroepen == 1
    if afronding == "tussen_lezingen":
        assert eerste_lezing.is_set() and status_gereed.is_set()
    assert len(schrijver.vragen) == 1 and "Ahold Delhaize Q3 2026" in schrijver.vragen[0]
    with runtime.dossier() as dossier:
        assert dossier.opdrachten is not None
        laatste = dossier.opdrachten.laatste(run)
        assert laatste is not None and laatste.id == nieuw.id and laatste.status == "gereed"
        adviezen = dossier.equity_intelligence.recommendations(run)
        assert len(adviezen) == 1
        aanname = adviezen[0].dragende_aannames[0]
        assert not isinstance(aanname, str)
        bron = aanname.bronnen[0]
        assert bron.citaat_id is not None
        citaat = dossier.evidence.citations((bron.citaat_id,))[bron.citaat_id]
        passage, revisie = dossier.evidence.aanbevelingspassages(effect, peil)[0]
        assert "Ahold Delhaize Q3 2026" in citaat.text
        assert (citaat.text, citaat.extraction_run) == (passage.text, revisie)
        assert citaat.location == f"passage {passage.position}"


@pytest.mark.parametrize("geval", ["gevonden", "gemist", "ingehaald"])
def test_extra_zoekbeurt_vraagt_alleen_de_nog_ontbrekende_periode(  # noqa: PLR0913, PLR0917 — proefopzet met fixtures
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    geval: str,
) -> None:
    effect = _security(runtime, AHOLD)
    peil = date(2026, 12, 4)
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, peil, datetime(2026, 12, 4, tzinfo=UTC)
    ).snapshot
    run = UUID(_nieuwe_run(analyse, snapshot, effect, _aannames()))
    # 2026 staat in de kalender; de 2025-perioden hebben open vereiste combinaties.
    bron = "Proefkalender"
    for periode in (
        *(FiscalPeriodInput(p.kind, p.label, p.start, p.end, bron) for p in _CALENDAR),
        FiscalPeriodInput("boekjaar", "2026", date(2025, 12, 29), date(2026, 12, 27), bron),
        FiscalPeriodInput("kwartaal", "2026-Q1", date(2025, 12, 29), date(2026, 4, 19), bron),
        FiscalPeriodInput("kwartaal", "2026-Q2", date(2026, 4, 20), date(2026, 7, 12), bron),
        FiscalPeriodInput("kwartaal", "2026-Q3", date(2026, 7, 13), date(2026, 10, 4), bron),
    ):
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, effect, periode)
    document = UUID(_upload(client, effect))
    dekking(runtime, test_database_url, effect, document, peil, zonder=("2026-Q2", "2026-Q3"))
    with runtime.dossier() as dossier:
        assert dossier.evidence.document_actualiteit(effect, peil).missing == (
            "2026-Q2",
            "2026-Q3",
        )
    runtime.adviesschrijver = TestSchrijver()
    web = FakeWeb()
    web.serve("https://example.org/q2", b"Ahold Delhaize Q2 2026: marge stabiel.\n", "text/plain")
    web.serve("https://example.org/q3", b"Ahold Delhaize Q3 2026: omzet groeit.\n", "text/plain")
    runtime.web_source = web

    class Zoeker:
        provider: Literal["codex", "claude"] = "codex"

        def __init__(self) -> None:
            self.gevraagd: list[set[str]] = []
            self.handmatig: ReportSearch | None = None
            self.handmatig_zoekt = False

        def find(self, request: ReportSearchRequest) -> ReportFinding:
            labels = {p.label for p in request.periods}
            if not self.handmatig_zoekt:
                self.gevraagd.append(labels)
            # De eerste beurt mist Q2; de tweede vindt haar alleen als de proef dat wil.
            gevonden = {"2026-Q3"} | (
                {"2026-Q2"} if geval != "gemist" and len(self.gevraagd) > 1 else set()
            )
            return ReportFinding(
                "test-cli",
                "testmodel",
                tuple(
                    ReportCandidate(
                        f"https://example.org/{label[-2:].lower()}", label, "kwartaalbericht", label
                    )
                    for label in sorted(labels & gevonden)
                ),
            )

    zoeker = Zoeker()
    runtime.report_finder = zoeker
    opdracht = aanbevelingsopdracht.start(runtime.dossier, effect, run, "codex")
    if geval == "ingehaald":
        # Rapporten zoeken nam zijn starttijd vóór de eerste beurt, maar start pas tijdens haar
        # extractie: de laatst gestarte zoekrun is dan de eerste beurt, de handmatige loopt nog.
        voor = datetime.now(UTC)
        extractie = use_cases.run_extraction

        def run_extraction(*args: Any) -> Any:
            if zoeker.handmatig is None:
                zoeker.handmatig = use_cases.start_report_search(
                    runtime.securities, runtime.evidence, effect, "codex", voor, peil
                )
            return extractie(*args)

        def handmatig_klaar(_seconden: float) -> None:
            # Tijdens het wachten van de opdracht rondt de handmatige zoekrun zelf af.
            assert zoeker.handmatig is not None
            if zoeker.handmatig.status != "bezig":
                return
            zoeker.handmatig_zoekt = True
            done = use_cases.run_report_search(
                runtime.securities,
                runtime.evidence,
                runtime.document_storage,
                runtime.document_file_lock,
                runtime.web_source,
                zoeker,
                effect,
                zoeker.handmatig.id,
                lambda: datetime.now(UTC),
            )
            zoeker.handmatig_zoekt = False
            assert done.search is not None and done.search.status == "gereed"
            zoeker.handmatig = done.search

        monkeypatch.setattr(use_cases, "run_extraction", run_extraction)
        monkeypatch.setattr(aanbevelingsopdracht, "sleep", handmatig_klaar)
    http._aanbeveling_achtergrond(runtime, effect, opdracht)
    # Precies één extra beurt, alleen voor Q2; ook als een handmatige zoekrun nog liep.
    assert zoeker.gevraagd == [{"2026-Q2", "2026-Q3"}, {"2026-Q2"}]
    if geval == "ingehaald":
        # De extra beurt haalde de handmatige zoekrun niet in; die rondde zelf af.
        assert zoeker.handmatig is not None and zoeker.handmatig.status == "gereed"
    with runtime.dossier() as dossier:
        assert dossier.opdrachten is not None
        laatste = dossier.opdrachten.laatste(run)
        assert laatste is not None and laatste.id == opdracht.id
        if geval == "gemist":
            assert (laatste.status, laatste.reden) == (
                "mislukt",
                "Documenten niet actueel: 2026-Q2",
            )
        else:
            assert laatste.status == "gereed", laatste.reden
            assert len(dossier.equity_intelligence.recommendations(run)) == 1
