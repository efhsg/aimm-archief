"""POST met echte PostgreSQL-opslag en de normale API-toegang."""

import json
from copy import deepcopy
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import cast
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from test_aanbevelingsopdracht_integration import TestSchrijver, dekking
from test_eerste_analyse import (
    DRAGENDE_REDEN,
    ahold_replay,
    basislijnproef,
    bron,
    dividendwijzigingen,
    grootbedrijf,
    invoer,
    wijzigingen,
)
from test_runopslag_integration import app_runtime
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _app_url, _calendar, _client, _security, _upload

from aimm.analytics.run_contracts import Document
from aimm.analytics.runs import json_tekst, lees_document
from aimm.application import eerste_analyse
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.aanbeveling_prompt import SCHEMA as ADVIES_SCHEMA
from aimm.application.adapters.eerste_analyses import PostgresEersteAnalyses
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdracht
from aimm.application.prompts import prompt
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    AnalysisContext,
    DocumentActualiteit,
    HeadlessReading,
    ImportTarget,
    ObservationInput,
    Snapshot,
    SnapshotSource,
    SourceListings,
)
from aimm.normalization.api import is_market_concept
from aimm.securities.contracts import CreateSecurity, ProviderIdentifierInput

__all__ = ("app_runtime",)
pytestmark = pytest.mark.integration


def test_gekozen_horizon_via_api_en_opslag(app_runtime: Runtime, test_database_url: str) -> None:
    """Spec 36: horizon 3 bewaart de opdracht, staat in de vraag en geeft een run met h = 3;
    horizon 4 bestaat niet en slaat niets op."""
    env, data = basislijnproef()
    with patch(__name__ + ".bron", return_value=env.snapshot):
        effect, _ = voorbereid(app_runtime, test_database_url)
    # Een eigen kasaanname houdt voorrang op de basislijn uit leveranciersbronnen.
    for scenario in cast(list[Document], data["scenarios"]):
        inhoud = cast(Document, scenario["waarde"])
        for jaar in cast(list[Document], inhoud["jaren"]):
            jaar["overige_nietkas"] = {
                "waarde": 205000000,
                "reden": "Eigen kasaanname",
            }
    schrijver = Schrijver(leveringen=[data])
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    pad = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.post(pad, headers=_HEADERS, json={"horizon": 4}).status_code == 422
    assert client.get(pad, headers=_HEADERS).json()["opdracht"] is None
    respons = client.post(pad, headers=_HEADERS, json={"horizon": 3})
    assert respons.status_code == 202 and respons.json()["horizon"] == 3, respons.text
    opdracht = client.get(pad, headers=_HEADERS).json()["opdracht"]
    assert opdracht["status"] == "gereed" and opdracht["horizon"] == 3, opdracht
    assert json.loads(schrijver.vragen[0].rsplit("\n", 1)[1])["horizon"] == 3
    with app_runtime.dossier() as dossier:
        (run,) = dossier.analytics.voor_effect(effect)
    basis = cast(Document, run.opgeloste_invoer["basislijn"])
    overige = cast(Document, basis["overige_nietkas"])
    assert overige["mediaan"] == pytest.approx(Decimal(198000000) / Decimal(92352000000))
    assert overige["bronjaren"] == ["2025"]
    herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
    assert herkomst["scenarios[negatief].jaren[1].overige_nietkas"] == {
        "reden": "Eigen kasaanname",
        "bron": "aannamebestand",
    }
    assert cast(Document, run.opgeloste_invoer["waarden"])["h"] == 3
    assert (
        client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS).json()["h"]
        == 3
    )


def voorbereid(
    runtime: Runtime, url: str, aandeel: CreateSecurity = AHOLD, *, citaat: str | None = None
) -> tuple[UUID, Snapshot]:
    """Met `citaat` draagt de eerste niet-marktwaarde ook een documentbron met dat citaat in
    passage 1 van een geüpload document (documentketen 4b: de analyse leest het snapshot)."""
    effect = _security(runtime, aandeel)
    lei = ("724500" + aandeel.isin).ljust(20, "0")
    with runtime.securities() as securities:
        security = securities.get_security(effect)
        company = security.company_id
        securities.add_provider_identifier(
            effect,
            security.listings[0].id,
            ProviderIdentifierInput("eodhd", security.symbol + ".AS", date(2020, 1, 1)),
        )
    # Rekenvaluta EUR uit ESEF, zodat de marktwaarden een rekenvaluta hebben.
    _calendar(runtime, effect, lei)
    listings = SourceListings(security.listings[0].id, None, "EUR")
    snapshot = replace(
        bron(),
        company_id=company,
        analysis=AnalysisContext(
            effect, DocumentActualiteit("onbekend"), {}, listing_id=security.listings[0].id
        ),
    )
    # De slotkoers op de peildatum wijst naar een EODHD-levering van deze notering
    # (`slotkoersweigering`); een levering zonder koersen laat de rest van de invoer gelijk.
    levering = uuid4()
    snapshot = replace(
        snapshot,
        values=tuple(
            replace(
                v,
                sources=tuple(
                    replace(
                        b,
                        source="eodhd",
                        origin=str(
                            levering
                            if v.concept == "slotkoers" and v.on_date == snapshot.reference_date
                            else uuid4()
                        ),
                    )
                    for b in v.sources
                ),
            )
            for v in snapshot.values
        ),
    )
    snapshot = replace(snapshot, completeness=replace(snapshot.completeness, company_id=company))
    if citaat is not None:
        document = UUID(_upload(_client(runtime), effect, f"Ahold 2026: {citaat}.".encode()))
        # Een documentbron rust op een bestaande waarneming (trigger `document_source`).
        with runtime.dossier() as dossier:
            waarneming = dossier.evidence.record_observation(
                company,
                effect,
                ObservationInput("netto_omzet", "2025", "1000", "EUR", document, 1, "proef"),
                datetime.now().astimezone(),
                listings,
            )
        waarde = next(v for v in snapshot.values if not is_market_concept(v.concept))
        documentbron = SnapshotSource(
            "document", str(waarneming.id), "bron.txt passage 1", waarde.value, None, document, 1,
            quote=citaat,
        )  # fmt: skip
        snapshot = replace(
            snapshot,
            values=tuple(
                replace(v, sources=(*v.sources, documentbron)) if v is waarde else v
                for v in snapshot.values
            ),
        )
        with runtime.dossier() as dossier:
            bronnen = dossier.evidence.selection_documents(effect, (waarneming,), {(document, 1)})
            snapshot = replace(snapshot, passages=bronnen.citations(snapshot.values))
        assert snapshot.passages and snapshot.passages[effect][0].quotes == (citaat,)
    engine = create_engine(url)
    try:
        with Session(engine) as session, session.begin():
            opslag = PostgresEvidenceStore(session)
            opslag.add_delivery(
                levering,
                ImportTarget(security.listings[0].id, security.symbol + ".AS", "EUR"),
                "eod",
                provider="eodhd",
                content_hash=sha256(levering.bytes).hexdigest(),
                payload_json="[]",
                fetched_at=datetime.now().astimezone(),
            )
            snapshot = opslag.add_snapshot(snapshot).snapshot
    finally:
        engine.dispose()
    # Het bestaande scenario heeft volledige lokale marktdekking, ook buiten het
    # startsnapshot. De nieuwe aanvulling mag hier geen zoekbeurt of herselectie doen.
    client = _client(runtime)
    for value in snapshot.values:
        if not is_market_concept(value.concept):
            continue
        uploaded = client.post(
            f"/api/v1/securities/{effect}/documents",
            params={"filename": value.concept + ".txt", "source_type": "statistiek"},
            content=f"Lokale marktwaarde {value.value}".encode(),
            headers=_HEADERS | {"Content-Type": "text/plain"},
        )
        assert uploaded.status_code == 201, uploaded.text
        assert value.on_date is not None
        with runtime.dossier() as dossier:
            dossier.evidence.record_observation(
                company,
                effect,
                ObservationInput(
                    value.concept,
                    value.on_date.isoformat(),
                    str(value.value),
                    None,
                    UUID(uploaded.json()["id"]),
                    1,
                    "Bestaande lokale marktwaarde.",
                ),
                datetime.now().astimezone(),
                listings,
            )
    return effect, snapshot


class Schrijver:
    provider = "codex"

    def __init__(self, leveringen: list[Document] | None = None) -> None:
        self.leveringen = leveringen
        self.vragen: list[str] = []

    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
        if schema == ADVIES_SCHEMA:
            return HeadlessReading(reason="Geen advies in deze analyseproef")
        self.vragen.append(text)
        if self.leveringen is None:
            data = invoer()
        elif len(self.vragen) > len(self.leveringen):
            data = wijzigingen()
        else:
            data = deepcopy(self.leveringen[len(self.vragen) - 1])
        output = data if "wijzigingen_json" in data else {"aannames_json": json_tekst(data)}
        return HeadlessReading(output, "test-cli", "testmodel")


def test_eerste_analyse_tot_aanbeveling_en_pdf(
    app_runtime: Runtime, test_database_url: str
) -> None:
    env, fout = ahold_replay()
    # De replay vermeldt de drie balansposten en hun datum in de reden.
    wk = cast(Document, cast(Document, fout["opening"])["werkkapitaal"])
    wk["bron"] = "Snapshot 2025-12-28, voorraden, handelsvorderingen en leveranciers"
    with patch(__name__ + ".bron", return_value=env.snapshot):
        effect, snapshot = voorbereid(
            app_runtime, test_database_url, citaat="groei met risico op margedruk"
        )
    with app_runtime.dossier() as dossier:
        dossier.analytics.bewaar_profiel(env.store.profiel.return_value)
    client = _client(app_runtime)
    _calendar(app_runtime, effect)
    document = next(s.document_id for v in snapshot.values for s in v.sources if s.document_id)
    dekking(app_runtime, test_database_url, effect, document, snapshot.reference_date)
    verbeterd = deepcopy(fout)
    for scenario in cast(list[Document], verbeterd["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": "1.20", "eenheid": "bedrag_per_aandeel"}
    buffer: Document = {
        "waarde": [3500000000, 3000000000, 2400000000, 1800000000, 1200000000, 600000000],
        "reden": "Analistenaanname: aflopende buffer bij kasuitstroom.",
    }
    bufferherstel = wijzigingen(
        *(
            (
                f"scenarios[{cast(Document, s['waarde'])['rol']}].bufferpad",
                buffer,
            )
            for s in cast(list[Document], verbeterd["scenarios"])
        )
    )
    analysepad = f"/api/v1/securities/{effect}/eerste-analyse"
    advies = TestSchrijver()

    class KetenSchrijver(Schrijver):
        def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
            if schema != ADVIES_SCHEMA:
                return super().read_json(schema, text)
            # Het advies volgt de modelzone van de opgeslagen run.
            opdracht = client.get(analysepad, headers=_HEADERS).json()["opdracht"]
            basis = f"/api/v1/securities/{effect}/analyses/{opdracht['run_id']}"
            detail = client.get(basis, headers=_HEADERS).json()
            beurt = advies.read_json(schema, text)
            advies.raw["uitkomst"] = detail["modelzone"]["waarde"]
            return beurt

    schrijver = KetenSchrijver(leveringen=[fout, dividendwijzigingen(verbeterd), bufferherstel])
    app_runtime.adviesschrijver = schrijver
    assert client.post(analysepad, headers=_HEADERS).status_code == 202
    opdracht = client.get(analysepad, headers=_HEADERS).json()["opdracht"]
    basis = f"/api/v1/securities/{effect}/analyses/{opdracht['run_id']}"
    detail = client.get(basis, headers=_HEADERS).json()
    assert len(schrijver.vragen) == 3 and len(advies.vragen) == 1
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert len(runs) == 2 and str(runs[0].id) == opdracht["run_id"]
        assert dossier.opdrachten is not None
        assert dossier.opdrachten.laatste(runs[1].id) is None
        assert dossier.analytics.herhaal(runs[0].id) == ()
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
    assert detail["aanbevelingsopdracht"]["status"] == "gereed", detail
    assert {r["veld"] for r in detail["aanbevelingen"][0]["onderbouwing"]} >= {
        "kwaliteitsoordeel",
        "kans",
        "risico",
    }
    pdf = client.get(basis + "/rapport.pdf", headers=_HEADERS)
    assert pdf.status_code == 200, pdf.text


def test_nieuwste_opgeslagen_run_na_1000_2000_1000_of_fout(
    app_runtime: Runtime, test_database_url: str
) -> None:
    effect, _ = voorbereid(app_runtime, test_database_url)
    data = invoer()
    cast(Document, cast(list[Document], data["scenarios"])[0]["waarde"])["bufferpad"] = [1000] * 6
    schrijver = Schrijver(
        leveringen=[
            data,
            wijzigingen(("scenarios[negatief].bufferpad", [2000] * 6)),
            wijzigingen(("opening.cash", "ongeldig")),
        ]
    )
    app_runtime.adviesschrijver = schrijver
    gestart: list[Aanbevelingsopdracht] = []

    def na_commit(runtime: Runtime, opdracht: Aanbevelingsopdracht) -> None:
        effect_id = effect
        with runtime.dossier() as dossier:
            assert dossier.eerste_analyses is not None and dossier.opdrachten is not None
            eerste = dossier.eerste_analyses.laatste(effect_id)
            runs = dossier.analytics.voor_effect(effect_id)
            assert eerste is not None and eerste.status == "gereed"
            assert len(runs) == 2
            assert eerste.run_id == opdracht.run_id == runs[0].id
            assert dossier.opdrachten.laatste(runs[0].id) == opdracht
            assert dossier.opdrachten.laatste(runs[1].id) is None
            assert dossier.analytics.herhaal(runs[0].id) == ()
        gestart.append(opdracht)

    with patch("aimm.application.http._aanbeveling_achtergrond", side_effect=na_commit):
        assert (
            _client(app_runtime)
            .post(f"/api/v1/securities/{effect}/eerste-analyse", headers=_HEADERS)
            .status_code
            == 202
        )
    assert len(schrijver.vragen) == 3 and len(gestart) == 1


def test_replay_promptinterval_via_eerste_analyse(
    app_runtime: Runtime, test_database_url: str
) -> None:
    # Geen provideruitvoer van #4646 beschikbaar: replay van de getoonde kale vorm.
    env, fout = ahold_replay()
    with patch(__name__ + ".bron", return_value=env.snapshot):
        effect, _ = voorbereid(app_runtime, test_database_url)
    with app_runtime.dossier() as dossier:
        dossier.analytics.bewaar_profiel(env.store.profiel.return_value)
    for scenario in cast(list[Document], fout["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": "1.20", "eenheid": "bedrag_per_aandeel"}
    fout["k_e_zoekinterval"] = {"ondergrens": "0.01", "bovengrens": "0.30"}

    schrijver = Schrijver(leveringen=[fout])
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.post(path, headers=_HEADERS).status_code == 202
    opdracht = client.get(path, headers=_HEADERS).json()["opdracht"]
    assert len(schrijver.vragen) == 3
    assert opdracht["status"] == "mislukt" and opdracht["run_id"] is None
    hoofdreden, *meldingen = opdracht["reden"].splitlines()
    assert hoofdreden == "k_e_zoekinterval vereist een waarde met een reden"
    gevraagd = json.loads(schrijver.vragen[0].rsplit("\n", 1)[1])["gevraagde_invoer"]
    assert sorted(meldingen) == [
        f"{begrip} · AIMM meldt dat het antwoord ontbreekt." for begrip in sorted(gevraagd)
    ]
    with app_runtime.dossier() as dossier:
        assert dossier.analytics.voor_effect(effect) == ()


def test_dividendschaal_via_api_en_opslag(app_runtime: Runtime, test_database_url: str) -> None:
    env, data = grootbedrijf()
    with patch(__name__ + ".bron", return_value=env.snapshot):
        effect, snapshot = voorbereid(app_runtime, test_database_url)
    fout = deepcopy(data)
    for scenario in cast(list[Document], fout["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": 1000000000, "eenheid": "bedrag_per_aandeel"}
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": "7", "eenheid": "bedrag_per_aandeel"}
    schrijver = Schrijver(leveringen=[fout, wijzigingen(), dividendwijzigingen(data)])
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.post(path, headers=_HEADERS).status_code == 202
    opdracht = client.get(path, headers=_HEADERS).json()["opdracht"]
    assert len(schrijver.vragen) == 3
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
        assert opdracht["status"] == "gereed" and len(runs) == 1
        run = runs[0]
        assert opdracht["run_id"] == str(run.id)
        assert dossier.analytics.herhaal(run.id) == ()
        for scenario in cast(list[Document], run.uitvoer["scenarios"]):
            liquiditeit = cast(list[Document], scenario["liquiditeit"])
            assert len(liquiditeit) == 6
            assert liquiditeit[1]["soort"] == "financieringstekort"
            assert liquiditeit[1]["tekort"] == Decimal(872872012)
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS)
    assert detail.status_code == 200 and len(detail.json()["scenarios"]) == 4
    basis_json = next(s for s in detail.json()["scenarios"] if s["rol"] == "basis")
    assert any(
        "financieringstekort van 872872012" in reden for reden in basis_json["irr"]["redenen"]
    )


def test_api_toegang_opslag_en_herstel(app_runtime: Runtime, test_database_url: str) -> None:
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    client = _client(app_runtime)
    schrijver = Schrijver()
    app_runtime.adviesschrijver = schrijver
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.get(path).status_code == 401
    assert client.post(path).status_code == 403
    assert client.post(path, headers={"Authorization": "Bearer fout"}).status_code == 403
    assert client.get(path, headers=_HEADERS).json()["opdracht"] is None
    response = client.post(path, headers=_HEADERS)
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "bezig"
    assert response.json()["snapshot_id"] == str(snapshot.id)
    assert response.json()["peildatum"] == snapshot.reference_date.isoformat()
    stand = client.get(path, headers=_HEADERS).json()
    opdracht = stand["opdracht"]
    assert opdracht["cli_versie"] == "test-cli" and opdracht["model"] == "testmodel"
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
    assert opdracht["status"] == "gereed" and len(runs) == 1, opdracht
    run = runs[0]
    assert opdracht["run_id"] == str(run.id)
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS)
    assert detail.status_code == 200, detail.text
    assert len(detail.json()["scenarios"]) == 4
    assert "gemotiveerd groeipad" in detail.text and "Proefrapport, passage 1" in detail.text
    assert {
        "aannamepad": {
            "scenario": "basis",
            "aanname": "ebitmarge",
            "jaar": snapshot.reference_date.year,
        },
        "reden": DRAGENDE_REDEN,
    } in detail.json()["aannameredenen"]
    # Het eerste advies mislukt, terwijl deze analyse al is opgeslagen.
    taken = client.get(f"/api/v1/securities/{effect}/activiteit", headers=_HEADERS).json()["taken"]
    advies = next(taak for taak in taken if taak["soort"] == "Aanbeveling opstellen")
    assert advies["status"] == "mislukt" and advies["resultaat_id"] == str(run.id)
    assert advies["uitkomst"] is None
    assert advies["gevolg"] == "Er is geen nieuwe analyse; de vorige blijft gelden."

    # Opnieuw opstellen met dezelfde invoer opent de bestaande analyse, zonder nieuw advies.
    assert client.post(path, headers=_HEADERS).status_code == 202
    opnieuw = client.get(path, headers=_HEADERS).json()["opdracht"]
    assert (opnieuw["status"], opnieuw["run_id"]) == ("gereed", str(run.id)), opnieuw
    taken = client.get(f"/api/v1/securities/{effect}/activiteit", headers=_HEADERS).json()["taken"]
    assert sum(taak["soort"] == "Aanbeveling opstellen" for taak in taken) == 1
    with app_runtime.dossier() as dossier:
        assert [r.id for r in dossier.analytics.voor_effect(effect)] == [run.id]
        assert dossier.analytics.herhaal(run.id) == ()


def test_opslagfout_rolt_run_terug(app_runtime: Runtime, test_database_url: str) -> None:
    effect, _ = voorbereid(app_runtime, test_database_url)
    app_runtime.adviesschrijver = Schrijver()
    client = _client(app_runtime)
    path = f"/api/v1/securities/{effect}/eerste-analyse"

    origineel = PostgresEersteAnalyses.bewaar
    gefaald: list[UUID] = []

    def faal(self: PostgresEersteAnalyses, opdracht: EersteAnalyseOpdracht) -> None:
        if opdracht.status == "gereed":
            gefaald.append(opdracht.id)
            raise RuntimeError("Opslagfout")
        origineel(self, opdracht)

    with patch.object(PostgresEersteAnalyses, "bewaar", faal):
        assert client.post(path, headers=_HEADERS).status_code == 202
    # De run bestond al toen de opslag van de gereed-status faalde.
    assert gefaald
    assert client.get(path, headers=_HEADERS).json()["opdracht"]["status"] == "mislukt"
    with app_runtime.dossier() as dossier:
        assert dossier.analytics.voor_effect(effect) == ()


def test_onderbroken_opdracht_na_herstart_opnieuw_een_run(
    app_runtime: Runtime, test_database_url: str, tmp_path: Path
) -> None:
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    ander_effect, _ = voorbereid(app_runtime, test_database_url, ASML)
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    # Het oude proces valt weg nadat de POST committe, vóór de achtergrondtaak.
    with _client(app_runtime) as oud, patch.object(eerste_analyse, "uitvoer", return_value=None):
        response = oud.post(path, headers=_HEADERS)
        assert response.status_code == 202
        onderbroken = response.json()
        assert oud.get(path, headers=_HEADERS).json()["opdracht"]["status"] == "bezig"

    nieuw = Runtime(Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path))
    schrijver = Schrijver()
    nieuw.adviesschrijver = schrijver

    with _client(nieuw) as herstart:
        actueel = eerste_analyse.start(nieuw.dossier, ander_effect, "codex")
        opdracht = herstart.get(path, headers=_HEADERS).json()["opdracht"]
        assert opdracht["id"] == onderbroken["id"]
        assert opdracht["snapshot_id"] == str(snapshot.id)
        assert opdracht["status"] == "mislukt" and opdracht["run_id"] is None
        assert "herstart" in opdracht["reden"] and "Opnieuw opstellen" in opdracht["reden"]
        assert schrijver.vragen == []
        with nieuw.dossier() as dossier:
            assert dossier.analytics.voor_effect(effect) == ()
            assert dossier.eerste_analyses is not None
            assert dossier.eerste_analyses.laatste(ander_effect) == actueel
        response = herstart.post(path, headers=_HEADERS)
        assert response.status_code == 202
        assert response.json()["id"] != onderbroken["id"]
        klaar = herstart.get(path, headers=_HEADERS).json()["opdracht"]
        assert klaar["status"] == "gereed" and klaar["reden"] is None
        assert len(schrijver.vragen) == 1
        with nieuw.dossier() as dossier:
            (run,) = dossier.analytics.voor_effect(effect)
            assert klaar["run_id"] == str(run.id) and run.snapshot_id == snapshot.id
            assert dossier.analytics.herhaal(run.id) == ()

    with _client(nieuw) as nogmaals:
        assert nogmaals.get(path, headers=_HEADERS).json()["opdracht"] == klaar
        assert len(schrijver.vragen) == 1


def test_herstart_na_twee_eigen_tussenruns_laat_herpoging_toe(
    app_runtime: Runtime, test_database_url: str, tmp_path: Path
) -> None:
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    basis = f"/api/v1/securities/{effect}"
    pad = basis + "/eerste-analyse"
    invoer_met_buffer = invoer()
    scenario = cast(Document, cast(list[Document], invoer_met_buffer["scenarios"])[0]["waarde"])
    scenario["bufferpad"] = [1000] * 6

    class ProcesGestopt(BaseException):
        """Een processtop bereikt de normale afhandeling van een providerfout niet."""

    class Onderbreking(Schrijver):
        def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
            if len(self.vragen) == 2:
                raise ProcesGestopt
            return super().read_json(schema, text)

    oud = eerste_analyse.start(app_runtime.dossier, effect, "codex")
    lezer = Onderbreking(
        [invoer_met_buffer, wijzigingen(("scenarios[negatief].bufferpad", [2000] * 6))]
    )
    with pytest.raises(ProcesGestopt):
        eerste_analyse.uitvoer(app_runtime.dossier, oud, lezer)

    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert len(runs) == 2
        assert dossier.eerste_analyses is not None
        onderbroken = dossier.eerste_analyses.laatste(effect)
        assert onderbroken is not None and onderbroken.status == "bezig"
        assert onderbroken.run_id == runs[0].id

    nieuw = Runtime(Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path))
    nieuw.adviesschrijver = Schrijver()
    with _client(nieuw) as client:
        stand = client.get(pad, headers=_HEADERS).json()["opdracht"]
        assert stand["status"] == "mislukt" and "onderbroken door een herstart" in stand["reden"]
        herpoging = client.post(pad, headers=_HEADERS)
        assert herpoging.status_code == 202, herpoging.text
        assert herpoging.json()["id"] != str(oud.id)
        afgerond = client.get(pad, headers=_HEADERS).json()["opdracht"]
        assert afgerond["status"] == "gereed" and afgerond["snapshot_id"] == str(snapshot.id)

    with nieuw.dossier() as dossier:
        bewaard = dossier.analytics.voor_effect(effect)
        assert {run.id for run in runs} <= {run.id for run in bewaard}
        assert dossier.analytics.herhaal(UUID(afgerond["run_id"])) == ()
    nieuw.dispose()


def test_aannames_herzien_vanaf_de_getoonde_analyse(
    app_runtime: Runtime, test_database_url: str
) -> None:
    """Aannames herzien: de vraag draagt het vertrekpunt; een vaste lezer die het letterlijk
    overneemt laat de analyse staan, één gewijzigde aanname met reden geeft een variant."""
    effect, _ = voorbereid(app_runtime, test_database_url)
    pad = f"/api/v1/securities/{effect}/eerste-analyse"
    marge = "scenarios[basis].jaren[1].ebitmarge"
    feit = "Q3 2026, p. 4: brutomarge 0,4 procentpunt hoger door lagere inkoopprijzen."

    class Lezer(Schrijver):
        """Leest het vertrekpunt uit de vraag; de tweede herziening wijzigt één marge."""

        def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
            if schema == ADVIES_SCHEMA or not self.vragen:
                return super().read_json(schema, text)
            self.vragen.append(text)
            data = lees_document(text.rsplit("\n", 1)[1])["vertrekpunt"]
            if len(self.vragen) == 3:
                scenario = next(
                    cast(Document, s["waarde"])
                    for s in cast(list[Document], cast(Document, data)["scenarios"])
                    if cast(Document, s["waarde"])["rol"] == "basis"
                )
                jaar = cast(list[Document], scenario["jaren"])[0]
                oud = cast(Document, jaar["ebitmarge"])["waarde"]
                nieuw = Decimal(str(oud)) + Decimal("0.004")
                jaar["ebitmarge"] = {"waarde": str(nieuw), "reden": feit}
            return HeadlessReading({"aannames_json": json_tekst(data)}, "test-cli", "testmodel")

    schrijver = Lezer()
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    assert client.post(pad, headers=_HEADERS).status_code == 202
    eerste = client.get(pad, headers=_HEADERS).json()["opdracht"]
    assert eerste["status"] == "gereed", eerste
    vertrekpunt = eerste["run_id"]
    assert "vertrekpunt" not in json.loads(schrijver.vragen[0].rsplit("\n", 1)[1])

    # Resultaat 3: dezelfde invoer laat de getoonde analyse staan, zonder nieuwe run.
    herzien = {"vertrekpunt_id": vertrekpunt}
    assert client.post(pad, headers=_HEADERS, json=herzien).status_code == 202
    tweede = client.get(pad, headers=_HEADERS).json()["opdracht"]
    assert (tweede["status"], tweede["reden"], tweede["run_id"]) == (
        "gereed",
        "Geen aanname gewijzigd",
        vertrekpunt,
    ), tweede
    vraag = lees_document(schrijver.vragen[1].rsplit("\n", 1)[1])
    # De aannames van het vertrekpunt met hun redenen, en het doel van de herziening.
    assert cast(Document, vraag["vertrekpunt"])["methode"] == invoer()["methode"]
    assert prompt("herzien").tekst in schrijver.vragen[1]
    assert prompt("herzien").tekst not in schrijver.vragen[0]
    with app_runtime.dossier() as dossier:
        assert [str(r.id) for r in dossier.analytics.voor_effect(effect)] == [vertrekpunt]

    # Eén gewijzigde aanname met reden: een variant met precies die invoerwijziging.
    assert client.post(pad, headers=_HEADERS, json=herzien).status_code == 202
    derde = client.get(pad, headers=_HEADERS).json()["opdracht"]
    assert derde["status"] == "gereed" and derde["reden"] is None, derde["reden"]
    assert derde["run_id"] != vertrekpunt
    detail = client.get(
        f"/api/v1/securities/{effect}/analyses/{derde['run_id']}", headers=_HEADERS
    ).json()
    assert detail["ouder_id"] == vertrekpunt
    (verschil,) = detail["invoerverschillen"]
    assert verschil["pad"] == marge and verschil["nieuw"]["reden"] == feit, verschil
