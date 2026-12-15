"""Handmatige API, opslag/citaten en behoud van advies/PDF na een mislukte herpoging."""

import copy
import io
import json
import sys
from dataclasses import replace
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from test_aanbevelingsopdracht import advies_json
from test_documentcijfers_integration import _extract
from test_keuze_snapshot_integration import client, runtime
from test_runopslag_integration import Analyse, _aannames, _nieuwe_run, _snapshot, analyse
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _calendar, _security, _upload

from aimm.analytics import analyse as reken
from aimm.application import cli, rapport, use_cases
from aimm.application.analysis_decisions import aanbeveling_vastleggen, documentmelding
from aimm.application.bootstrap import Runtime
from aimm.application.evidence import Evidence
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    ExtractedText,
    HeadlessReading,
    ObservationInput,
    ReportCandidateResult,
    ReportSearch,
)
from aimm.normalization.api import periods_until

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
        calendar = dossier.evidence.fiscal_years(
            use_cases._source_listings(
                dossier.securities.get_security(effect), datetime.now(UTC), strict=False
            )
        )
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
        bron = {k: data["passages"][0][k] for k in ("document_id", "positie")}
        raw = advies_json()
        raw["dragende_aannames"][0]["bronnen"] = [bron]
        for deel in raw["onderbouwing"].values():
            deel["bronnen"] = [bron]
        del raw["onderbouwing"]["volgmoment"]
        self.raw = raw
        return HeadlessReading(raw, "test-cli", "testmodel")


def test_api_202_404_en_rapport_na_mislukte_herpoging(  # noqa: PLR0915 — opdracht, herpoging en CLI-teruglezen
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    effect = _security(runtime)
    _calendar(runtime, effect)
    document = UUID(
        _upload(
            client,
            effect,
            b"Resultatenrekening, synthetisch.\n\nNetto-omzet 1.000.\n"
            b"2025  2025-12-28  2026  2026-11-03 EUR\nSynthetische waarde  1  1  1  1\n",
        )
    )
    # Documentketen 4b: de adviesbron komt uit de passage waar een snapshotcitaat staat.
    use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        effect,
        ObservationInput("netto_omzet", "2025", "1000", "EUR", document, 2, "proef"),
        datetime.now(UTC),
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    snapshot = _snapshot(runtime, effect)
    aannames = _aannames()
    opening = aannames["opening"]
    assert isinstance(opening, dict)
    for post in opening.values():
        assert isinstance(post, dict)
        post["bron"] = "Proefbalans p. 1"
    with runtime.dossier() as dossier:
        tekorten = use_cases.snapshot_invoer(dossier, snapshot).tekorten
    # Zonder splitsingenimport is geen splitsing vastgesteld.
    assert "aandelen_uitstaand" in tekorten
    aannames["ontbrekende_invoer"] = {
        begrip: {
            "waarde": 1,
            "reden": "Synthetische waarde voor de adviesproef",
            "bron": "bron.txt passage 2",
            "bewijs": {
                "document_id": str(document),
                "position": 2,
                "label": "Synthetische waarde",
                "column": str(doel["periode"]["label"])
                if isinstance(doel["periode"], dict)
                else str(doel["datum"]),
                "shown": "1",
                "scale": 1,
            },
        }
        for begrip, doel in tekorten.items()
    }
    run = UUID(_nieuwe_run(analyse, snapshot, effect, aannames))
    with runtime.dossier() as dossier:
        analyserun = dossier.analytics.toon(run)
        assert not analyserun.geen_oordeel, analyserun.opgeloste_invoer.get("invoerverantwoording")
    melding = documentmelding(snapshot, effect)
    assert melding and "onbekend" in melding
    later = UUID(_upload(client, effect, b"Later rapport met volledige dekking."))
    dekking(runtime, test_database_url, effect, later, date(2026, 11, 3))
    with runtime.evidence() as evidence:
        zoekrun = evidence.report_search(effect)
    # De adviesbeurt moet de oorspronkelijke passage en revisie blijven citeren.
    assert snapshot.passages
    (original,) = snapshot.passages[effect]
    reread = _extract(
        runtime, effect, str(document), ExtractedText("vast", "2", ("Titel", original.passage.text))
    )
    assert reread and reread.text_run_id and reread.text_run_id != original.revision
    assert snapshot.calendar
    monkeypatch.setattr(Evidence, "fiscal_years", lambda *_: ())
    with runtime.dossier() as dossier:
        teruggelezen = dossier.evidence.snapshot(snapshot.company_id, snapshot.id)
        assert reken.snapshot_invoer(teruggelezen) == reken.snapshot_invoer(snapshot)
        assert documentmelding(teruggelezen, effect) == melding
        assert dossier.analytics.herhaal(run) == ()
        assert analyserun.presentatie == reken.presentatie(
            replace(analyserun, presentatie=None), teruggelezen
        )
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
    url = basis + "/rapport.pdf"
    zonder = client.get(url, headers=_HEADERS)
    assert zonder.status_code == 200
    # Na de eerste mislukking vraagt het scherm expliciet om de versie zonder advies.
    schrijver.mislukt = True
    tijdens: list[bytes] = []
    lezen = schrijver.read_json

    def met_download(schema: dict[str, object], text: str) -> HeadlessReading:
        tijdens.append(rapport.rapport_pdf(runtime.dossier, effect, run, aanbeveling_id="geen"))
        return lezen(schema, text)

    with monkeypatch.context() as bezig:
        bezig.setattr(schrijver, "read_json", met_download)
        assert client.post(actie, headers=_HEADERS).status_code == 202
    assert tijdens == [zonder.content]
    mislukking = client.get(basis, headers=_HEADERS).json()
    assert mislukking["aanbevelingen"] == []
    assert mislukking["aanbevelingsopdracht"]["reden"] == "Proeffout"
    scherm = client.get(url, headers=_HEADERS, params={"aanbeveling_id": "geen"})
    assert scherm.status_code == 200 and scherm.content == zonder.content
    assert scherm.content == client.get(url, headers=_HEADERS).content
    schrijver.mislukt = False
    gestart = client.post(actie, headers=_HEADERS)
    assert gestart.status_code == 202 and gestart.json()["status"] == "bezig", gestart.text
    detail = client.get(basis, headers=_HEADERS).json()
    assert detail["aanbevelingsopdracht"]["status"] == "gereed", detail["aanbevelingsopdracht"]
    assert detail["aanbevelingsopdracht"]["reden"] == melding
    advies = detail["aanbevelingen"][0]
    assert advies["documentmelding"] == melding
    assert advies["auteur"].startswith("AIMM · codex testmodel · ")
    assert all(r["veld"] != "volgmoment" for r in advies["onderbouwing"])
    b = advies["dragende_aannames"][0]["bronnen"][0]
    with runtime.evidence() as evidence:
        citaat = evidence.citations((UUID(b["citaat_id"]),))[UUID(b["citaat_id"])]
        (gelezen,) = evidence.snapshot_passages(effect, snapshot)
        # De aanbeveling zoekt niet: geen nieuwe zoekrun.
        assert evidence.report_search(effect) == zoekrun
    assert (citaat.text, citaat.extraction_run) == (gelezen.passage.text, gelezen.revision)
    assert citaat.location == "passage 2"
    assert all(q in citaat.text for q in gelezen.quotes)
    assert json.loads(schrijver.vragen[-1][schrijver.vragen[-1].index('{"P"') :])["passages"] == [
        {"document_id": str(document), "positie": 2, "citaten": list(gelezen.quotes)}
    ]
    pdf = client.get(basis + "/rapport.pdf", headers=_HEADERS)
    assert pdf.status_code == 200, pdf.text
    assert pdf.content != zonder.content
    # De pagina zonder advies vroeg pas na de eerste aanbeveling om haar rapport.
    model = client.get(url, headers=_HEADERS, params={"aanbeveling_id": "geen"})
    assert model.status_code == 200 and model.content == zonder.content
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

    # Ook als de actuele passage is verdwenen blijft dezelfde adviesbron bruikbaar.
    _extract(runtime, effect, str(document), ExtractedText("vast", "3", ("Andere tekst",)))
    # Ook het CLI-transport schrijft via dezelfde contractcontrole.
    geldig = copy.deepcopy(schrijver.raw)
    geldig["uitkomst"] = "VERKOPEN"
    geldig["dragende_aannames"][0]["tegenbewijs"] = "Versnelling van de groei"
    geldig["onderbouwing"]["kans"]["tekst"] = "Herzien: tweede versie van de kans."
    geldig["onderbouwing"]["volgmoment"] = {
        **copy.deepcopy(geldig["onderbouwing"]["kans"]),
        "datum": "2027-03-01",
        "drempel": {"begrip": "slotkoers EUR", "periode": "2027-Q1", "waarde": 2.5},
    }
    meldingen = io.StringIO()
    monkeypatch.setattr(sys, "stderr", meldingen)
    for raw, verwacht in ((invalid, 1), (geldig, 0)):
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(raw)))
        assert (
            cli._run(
                runtime, cli._parser().parse_args(["aanbeveling", "vastleggen", str(run)]), None
            )
            == verwacht
        )

    assert melding in meldingen.getvalue()
    with runtime.dossier() as dossier:
        opgeslagen, eerder = dossier.equity_intelligence.recommendations(run)
        assert eerder.id == UUID(advies["id"])
        assert opgeslagen.documentmelding == eerder.documentmelding == melding
        bron = opgeslagen.onderbouwing[0].bronnen[0]
        bewaard = dossier.evidence.citations((bron.citaat_id,))[bron.citaat_id]
        assert (bewaard.text, bewaard.extraction_run) == (original.passage.text, original.revision)
    assert (
        rapport.rapport_pdf(runtime.dossier, effect, run, aanbeveling_id=UUID(advies["id"]))
        == pdf.content
    )
    gekozen_bron = rapport._lees(runtime.dossier, effect, run)
    assert gekozen_bron.advies and gekozen_bron.advies.citaten[bron.citaat_id].text == bewaard.text
    assert gekozen_bron.advies.citaten[bron.citaat_id].location == "passage 2"
    assert rapport.rapport_pdf(runtime.dossier, effect, run) != pdf.content
    assert (
        rapport.rapport_pdf(runtime.dossier, effect, run, aanbeveling_id="geen") == zonder.content
    )
    # De pagina las advies A vóór de CLI advies B opsloeg. De download blijft bij A.
    actueel = client.get(basis, headers=_HEADERS).json()
    laatste, eerste = actueel["aanbevelingen"]
    assert (laatste["uitkomst"], eerste["uitkomst"]) == ("VERKOPEN", "HOUDEN")
    omzet = next(s for s in actueel["aannames"]["stroken"] if s["sleutel"] == "omzet")
    assert omzet["tegenargumenten"] == {
        eerste["id"]: "Krimp",
        laatste["id"]: "Versnelling van de groei",
    }
    gekozen = client.get(url, headers=_HEADERS, params={"aanbeveling_id": advies["id"]})
    assert gekozen.status_code == 200 and gekozen.content == pdf.content
    assert (
        client.get(url, headers=_HEADERS, params={"aanbeveling_id": str(uuid4())}).status_code
        == 409
    )
    volg = next(r for r in opgeslagen.onderbouwing if r.veld == "volgmoment")
    assert volg.datum == "2027-03-01"
    assert volg.drempel == {"begrip": "slotkoers EUR", "periode": "2027-Q1", "waarde": "2.5"}
