"""Echte analysevalidatie achter de testprovider, inclusief herstel en transactiegrens."""

import json
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, localcontext
from itertools import pairwise
from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from pydantic import TypeAdapter
from rapport_fixture import rapportinvoer, schema8
from test_basislijn import BALANS, BELASTINGBEWIJS, JAARWAARDEN
from test_marktinvoer import PROFIEL, aannames
from test_marktinvoer import snapshot as markt_snapshot

from aimm import report
from aimm.analytics import analyse as reken
from aimm.analytics.basislijn import JAARVELDEN
from aimm.analytics.rapportinvoer import INDEXLABEL
from aimm.analytics.run_contracts import Beslisprofiel, Document, Json, Run, RunMade
from aimm.analytics.runs import Runs, RunStore, _invoergevolgen, json_tekst, lees_document
from aimm.application import eerste_analyse
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.analysis_read import analyse_in_dossier
from aimm.application.eerste_analyse_contracts import (
    GEEN_WIJZIGING,
    EersteAnalyseOpdracht,
    EersteAnalyseStap,
    Kasbrugreden,
)
from aimm.application.prompts import prompt
from aimm.application.use_cases import Dossier, snapshot_invoer
from aimm.evidence.contracts import (
    CONTRACT_NOTICE,
    AnalysisContext,
    CombinationResult,
    CompletenessResult,
    DocumentActualiteit,
    DocumentPassage,
    HeadlessReading,
    ReportingPeriod,
    Selection,
    Snapshot,
    SnapshotDocument,
    SnapshotPassage,
    SnapshotSource,
    SnapshotValue,
)
from aimm.normalization.api import CONCEPTS, MARKET_KEYS
from aimm.normalization.supplements import with_meaning
from aimm.report import canvas, render
from aimm.report.cover import Pen

P = date(2026, 11, 28)
DRAGENDE_REDEN = (
    "Dragende aanname: stabiele EBIT-marge door kostenbeheersing; "
    "Proefrapport, passage 1: stabiele kasstromen."
)
KASBRUGVERKLARING = (
    "Analistenaanname: Basis J1 levert € 1,585 mrd op tegenover € 2,22 mrd in 2025. "
    "Het verschil van € 635 mln komt uit lagere overige kasinstroom; capex, rente en "
    "leasebetalingen blijven op dezelfde kasdefinitie staan. De gerealiseerde CFO bevat "
    "meer instroom uit de afwikkeling van leveranciersposities dan we structureel verwachten. "
    "We normaliseren die instroom en trekken rente of leases die al in CFO zitten niet "
    "nogmaals af. Vindplaats: Proefjaarverslag 2025, kasstroomoverzicht p. 10 en toelichting "
    "werkkapitaal p. 27, gekoppeld aan de snapshotpost operationele_kasstroom. "
    "Financieringsverschil blijft nul."
)
ALTERNATIEFBRON = (
    "ValueTrust European Capital Market Study, publicatie 10 maart 2026, PDF-pagina 13. "
    "STOXX Europe 600, impliciet rendement 7,8%; runsnapshot, impliciet_indexrendement, "
    "bronnotitie impliciet_indexrendement.txt, passage 1, rendement vóór kosten en belasting."
)


def weigeringen(vraag: str) -> str:
    """De weigeringen uit de JSON die de herstelbeurt na `prompts/herstel.md` toevoegt."""
    return str(json.loads(vraag.rsplit("\n", 1)[1])["weigeringen"])


HERSTEL = prompt("herstel").tekst


def eigen(aannames: Document) -> Document:
    """De aannames zonder de rapportinvoer die AIMM uit het snapshot vulde (spec 34); die
    draagt `snapshotwaarden` en heeft een eigen test."""
    return {
        k: v
        for k, v in aannames.items()
        if k not in ("alternatieven", "historische_kasbasis") or "snapshotwaarden" not in str(v)
    }


def invoer() -> Document:
    data = aannames()
    for key in ("markt", "q", "houdgrens", "verliesbudget", "concentratiegrens"):
        data.pop(key, None)
    data["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    cast(Document, data["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": P.isoformat(),
    }
    for item in cast(Document, data["opening"]).values():
        if isinstance(item, dict) and "reden" in item:
            item["bron"] = "Proefbalans p. 1"
    data["h"] = data["n"] = 5
    for scenario in cast(list[Document], data["scenarios"]):
        jaren = cast(list[Document], scenario["jaren"])
        jaren.extend(deepcopy(jaren[-1]) for _ in range(5 - len(jaren)))
        for jaar in jaren:
            jaar["dividendvloer"] = {
                "waarde": jaar["dividendvloer"],
                "eenheid": "bedrag_per_aandeel",
            }
        scenario["bufferpad"] = [0] * 6
        scenario["gewicht"] = {"waarde": "0.25", "reden": "Proefrapport, passage 1: evenwicht."}
        if scenario["rol"] == "basis":
            jaren[0]["ebitmarge"] = {"waarde": jaren[0]["ebitmarge"], "reden": DRAGENDE_REDEN}
    data["scenarios"] = [
        {"waarde": scenario, "reden": f"{scenario['rol']}: gemotiveerd groeipad."}
        for scenario in cast(list[Document], data["scenarios"])
    ]
    data["methode"] = {"waarde": data["methode"], "reden": "FCFE past bij de aandeelhouder."}
    return data


def wijzigingen(*velden: tuple[str, Json], verwijder: tuple[str, ...] = ()) -> Document:
    lijst: list[Json] = [{"pad": pad, "waarde": waarde} for pad, waarde in velden]
    lijst.extend({"pad": pad, "verwijderen": True} for pad in verwijder)
    return {"wijzigingen_json": json_tekst(lijst)}


def dividendwijzigingen(data: Document) -> Document:
    return wijzigingen(
        *(
            (f"scenarios[{inhoud['rol']}].jaren[{nr}].dividendvloer", jaar["dividendvloer"])
            for scenario in cast(list[Document], data["scenarios"])
            for inhoud in [cast(Document, scenario["waarde"])]
            for nr, jaar in enumerate(cast(list[Document], inhoud["jaren"]), 1)
        )
    )


def bron() -> Snapshot:
    company = uuid4()
    waarden = []
    for v in markt_snapshot().waarden:
        waarde = SnapshotValue(
            v.begrip,
            None,
            v.datum,
            v.waarde,
            "fractie",
            cast(str | None, v.herkomst.get("valuta")),
            "bevestigd",
            (
                SnapshotSource(
                    "document",
                    "proef",
                    v.begrip + ".txt passage 1",
                    v.waarde,
                    v.handelsdatum or v.datum,
                ),
            ),
            True,
        )
        if v.begrip == "slotkoers":
            waarde = replace(
                waarde,
                unit="bedrag_per_aandeel",
                sources=(replace(waarde.sources[0], source="eodhd", origin=str(uuid4())),),
            )
        elif v.begrip == "aandelen_uitstaand":
            waarde = replace(waarde, unit="aantal")
        elif v.begrip == "bruto_schuld_totaal":
            waarde = replace(waarde, unit="bedrag")
        waarden.append(waarde)
    waarden.append(
        SnapshotValue(
            "netto_omzet",
            ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28)),
            None,
            Decimal(100),
            "bedrag",
            "EUR",
            "bevestigd",
            (),
            True,
        )
    )
    return Snapshot(
        uuid4(),
        company,
        P,
        16,
        datetime.now(UTC),
        tuple(waarden),
        CompletenessResult(company, P, 16, "volledig", (), ()),
    )


class Omgeving:
    def __init__(self) -> None:
        self.snapshot = bron()
        self.effect = uuid4()
        self.listing = uuid4()
        self.doc = uuid4()
        self.runs: list[Run] = []
        self.opdracht: EersteAnalyseOpdracht | None = None
        self.actief = False
        self.dossier = MagicMock(spec=Dossier)
        self.dossier.securities.get_security.return_value = MagicMock(
            id=self.effect,
            company_id=self.snapshot.company_id,
            listings=(MagicMock(id=self.listing),),
        )
        self.dossier.securities.get_security.return_value.configure_mock(
            name="Proef NV", symbol="PRF", exchange="XAMS"
        )
        self.snapshot = replace(
            self.snapshot,
            analysis=AnalysisContext(
                self.effect,
                DocumentActualiteit("onbekend"),
                {self.doc: SnapshotDocument("proefrapport.txt")},
                listing_id=self.listing,
            ),
        )
        self.dossier.evidence.snapshots.return_value = (self.snapshot,)
        self.dossier.evidence.snapshot.return_value = self.snapshot
        self.dossier.evidence.snapshot_year_end_closes.return_value = {}
        tekst = "Proefrapport: stabiele kasstromen. Niet geciteerde rest."
        self.dossier.evidence.snapshot_passages.return_value = (
            SnapshotPassage(DocumentPassage(self.doc, 1, tekst), uuid4(), ("stabiele kasstromen",)),
        )
        document = MagicMock(id=self.doc, filename="proefrapport.txt")
        self.dossier.evidence.documents.return_value = [document]
        store = MagicMock(spec=RunStore)
        store.profiel.return_value = replace(PROFIEL, houdgrens=Decimal(".05"))
        store.voor_effect.side_effect = lambda _: tuple(
            sorted(self.runs, key=lambda r: (r.tijdstip, r.id), reverse=True)
        )
        store.get.side_effect = lambda run_id: next(r for r in self.runs if r.id == run_id)
        store.add.side_effect = self.add
        self.store = store
        self.dossier.analytics = Runs(store)
        self.dossier.eerste_analyses.start.side_effect = self.bewaar
        self.dossier.eerste_analyses.bewaar.side_effect = self.bewaar
        self.dossier.eerste_analyses.laatste.side_effect = lambda _, **kw: self.opdracht
        self.stappen: dict[int, EersteAnalyseStap] = {}
        self.dossier.eerste_analyses.bewaar_stap.side_effect = lambda stap: (
            self.stappen.__setitem__(stap.nummer, stap)
        )
        self.vragen: list[str] = []
        self.uitvoer = [invoer()]
        self.schrijver = MagicMock(provider="codex")
        self.schrijver.read_json.side_effect = self.beurt

    def add(self, run: Run) -> RunMade:
        self.runs.append(run)
        return RunMade(run, True)

    def bewaar(self, opdracht: EersteAnalyseOpdracht) -> None:
        self.opdracht = opdracht

    @contextmanager
    def open(self) -> Iterator[Dossier]:
        assert not self.actief
        self.actief = True
        oud = self.runs[:], self.opdracht
        try:
            yield self.dossier
        except Exception:
            self.runs[:], self.opdracht = oud
            raise
        finally:
            self.actief = False

    def beurt(self, schema: dict[str, object], vraag: str) -> HeadlessReading:
        assert not self.actief
        self.dossier.opdrachten.start.assert_not_called()
        self.vragen.append(vraag)
        data = self.uitvoer[min(len(self.vragen) - 1, len(self.uitvoer) - 1)]
        if "wijzigingen_json" in cast(dict[str, object], schema["properties"]) and len(
            self.vragen
        ) > len(self.uitvoer):
            data = wijzigingen()
        output = (
            data
            if "wijzigingen_json" in data or "aannames_json" in data
            else {"aannames_json": json_tekst(data)}
        )
        return HeadlessReading(output, "test-cli", "testmodel")

    def voer_uit(self) -> Aanbevelingsopdracht | None:
        opdracht = eerste_analyse.start(self.open, self.effect, "codex")
        assert opdracht.status == "bezig" and opdracht.gestart.tzinfo is not None
        return eerste_analyse.uitvoer(self.open, opdracht, self.schrijver)


@pytest.mark.parametrize("pad", ["geldig", "modelzone", "ongeldig_herstel", "zonder_run"])
def test_aanbeveling_pas_bij_gereed_voor_laatste_run(pad: str) -> None:
    env = Omgeving()
    if pad in ("modelzone", "ongeldig_herstel"):
        data = invoer()
        cast(Document, cast(list[Document], data["scenarios"])[0]["waarde"])["bufferpad"] = [
            1000
        ] * 6
        env.uitvoer = [data]
        if pad == "ongeldig_herstel":
            env.uitvoer.append(wijzigingen(("opening.cash", "ongeldig")))
        else:
            # De herstelrun verschilt van de eerste, maar blijft onbruikbaar.
            env.uitvoer.append(wijzigingen(("scenarios[negatief].bufferpad", [2000] * 6)))
    elif pad == "zonder_run":
        env.uitvoer = [{}]

    def bij_start(opdracht: Aanbevelingsopdracht) -> None:
        assert env.actief
        assert env.opdracht is not None and env.opdracht.status == "gereed"
        assert opdracht.run_id == env.opdracht.run_id == env.runs[-1].id

    env.dossier.opdrachten.start.side_effect = bij_start
    opdracht = env.voer_uit()

    if pad == "zonder_run":
        assert env.opdracht is not None and env.opdracht.status == "mislukt"
        assert opdracht is None and not env.runs
        env.dossier.opdrachten.start.assert_not_called()
        return
    assert opdracht is not None and opdracht.status == "bezig"
    assert opdracht.provider == "codex" and opdracht.gestart.tzinfo is not None
    env.dossier.opdrachten.start.assert_called_once_with(opdracht)
    if pad != "geldig":
        assert len(env.vragen) == 3
        assert len(env.runs) == (3 if pad == "modelzone" else 1)
        assert cast(Document, env.runs[-1].uitvoer["modelzone"])["status"] == "geblokkeerd"


@pytest.mark.parametrize("laatste", ["hergebruik", "fout"])
def test_afronding_kiest_nieuwste_run_bij_hergebruik_of_fout(laatste: str) -> None:
    env = Omgeving()
    data = invoer()
    cast(Document, cast(list[Document], data["scenarios"])[0]["waarde"])["bufferpad"] = [1000] * 6
    env.uitvoer = [
        data,
        wijzigingen(("scenarios[negatief].bufferpad", [2000] * 6)),
        wijzigingen(("scenarios[negatief].bufferpad", [1000] * 6))
        if laatste == "hergebruik"
        else wijzigingen(("opening.cash", "ongeldig")),
    ]

    def voeg_toe(run: Run) -> RunMade:
        bestaand = next((r for r in env.runs if r.invoerhash == run.invoerhash), None)
        return env.add(run) if bestaand is None else RunMade(bestaand, False)

    env.store.add.side_effect = voeg_toe
    aanbeveling = env.voer_uit()
    assert len(env.vragen) == 3 and len(env.runs) == 2
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert aanbeveling is not None
    assert env.opdracht.run_id == aanbeveling.run_id == env.runs[1].id
    env.dossier.opdrachten.start.assert_called_once_with(aanbeveling)


@pytest.mark.parametrize("weigeringen", [0, 2, 3])
def test_een_run_of_laatste_weigering_zonder_run(weigeringen: int) -> None:
    env = Omgeving()
    ongeldig = invoer()
    # De bestaande analysevalidatie levert beide ongeldige openingsvelden terug: een weggelaten
    # kas en een omzet zonder reden (een weggelaten omzet vult AIMM uit het laatste boekjaar).
    del cast(Document, ongeldig["opening"])["cash"]
    cast(Document, ongeldig["opening"])["omzet"] = "100"
    opening = cast(Document, invoer()["opening"])
    env.uitvoer = (
        [ongeldig]
        + [wijzigingen()] * (weigeringen - 1)
        + [wijzigingen(("opening.cash", opening["cash"]), ("opening.omzet", opening["omzet"]))]
        if weigeringen
        else [invoer()]
    )
    env.voer_uit()
    assert env.opdracht is not None
    assert len(env.vragen) == min(weigeringen + 1, 3)
    if weigeringen == 3:
        assert env.opdracht.status == "mislukt"
        assert env.opdracht.reden is not None
        assert "opening.cash" in env.opdracht.reden and "opening.omzet" in env.opdracht.reden
        assert env.runs == []
        return
    assert env.opdracht.status == "gereed" and env.opdracht.reden is None
    assert len(env.runs) == 1 and env.opdracht.run_id == env.runs[0].id
    run = env.runs[0]
    assert run.snapshot_id == env.snapshot.id and run.ouder_id is None
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    assert str(waarden["p0"]) == "10" and str(waarden["q"]) == str(PROFIEL.q)
    assert len(cast(list[object], run.uitvoer["scenarios"])) == 4
    verwacht = invoer()
    for scenario in cast(list[Document], verwacht["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = cast(Document, jaar["dividendvloer"])["waarde"]
    assert eigen(run.aannames) == verwacht
    assert env.opdracht.cli_versie == "test-cli" and env.opdracht.model == "testmodel"
    if weigeringen:
        assert all("opening.cash" in v and "opening.omzet" in v for v in env.vragen[1:])


@pytest.mark.parametrize("laatste_payout", ["0.5", "ongeldig"])
def test_gerichte_herstelbeurten_bouwen_voort_op_samengestelde_basis(laatste_payout: str) -> None:
    env, geldig = grootbedrijf()
    fout = deepcopy(geldig)
    cash = cast(Document, fout["opening"]).pop("cash")
    scenarios = cast(list[Document], fout["scenarios"])
    basis = next(
        cast(Document, s["waarde"])
        for s in scenarios
        if cast(Document, s["waarde"])["rol"] == "basis"
    )
    cast(list[Document], basis["jaren"])[0]["payout"] = "2"
    env.uitvoer = [
        fout,
        wijzigingen(("opening.cash", cash)),
        wijzigingen(("scenarios[basis].jaren[1].payout", laatste_payout)),
    ]
    env.voer_uit()
    assert len(env.vragen) == 3
    assert env.opdracht is not None
    assert "opening.cash" in env.vragen[1]
    assert "scenarios[basis].jaren[1].payout moet tussen 0 en 1 liggen" in weigeringen(
        env.vragen[2]
    )
    assert all(HERSTEL in v for v in env.vragen[1:])
    assert [call.args[0]["required"] for call in env.schrijver.read_json.call_args_list] == [
        ["aannames_json"],
        ["wijzigingen_json"],
        ["wijzigingen_json"],
    ]
    if laatste_payout == "ongeldig":
        assert env.opdracht.status == "mislukt"
        assert env.opdracht.reden
        hoofdreden, *meldingen = env.opdracht.reden.splitlines()
        assert hoofdreden == "scenarios[basis].jaren[1].payout vereist een eindig getal"
        gevraagd = json.loads(env.vragen[0].rsplit("\n", 1)[1])["gevraagde_invoer"]
        assert {regel.split()[0] for regel in meldingen} == set(gevraagd)
        assert env.runs == []
        return
    assert env.opdracht.status == "gereed" and len(env.runs) == 1
    verwacht = eerste_analyse._aannames(geldig, P.isoformat())
    assert (
        eigen(env.runs[0].aannames) == verwacht
    )  # Alle overige jaarwaarden en bronredenen behouden.
    assert env.dossier.analytics.herhaal(env.runs[0].id) == ()


def test_null_jaarpad_krijgt_een_gerichte_providerherstelbeurt() -> None:
    env = Omgeving()
    geldig = invoer()
    fout = deepcopy(geldig)
    basis = next(
        cast(Document, s["waarde"])
        for s in cast(list[Document], fout["scenarios"])
        if cast(Document, s["waarde"])["rol"] == "basis"
    )
    jaren = basis["jaren"]
    basis["jaren"] = None
    env.uitvoer = [fout, wijzigingen(("scenarios[basis].jaren", jaren))]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == 2 and len(env.runs) == 1
    assert "scenarios[basis].jaren heeft een ongeldige waarde: None" in env.vragen[1]
    assert env.schrijver.read_json.call_args_list[1].args[0]["required"] == ["wijzigingen_json"]
    assert eigen(env.runs[0].aannames) == eerste_analyse._aannames(geldig, P.isoformat())
    assert env.dossier.analytics.herhaal(env.runs[0].id) == ()


def test_h_van_de_agent_wijkt_voor_de_horizon_van_de_opdracht() -> None:
    """Spec 36: AIMM zet h op de horizon van de opdracht (zonder keuze 5), ook als de agent
    zelf een andere of ongeldige h levert."""
    env = Omgeving()
    data = invoer()
    data["h"] = Decimal("5.0")
    env.uitvoer = [{"aannames_json": json_tekst(data, behoud_schaal=True)}]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed", env.opdracht
    assert json.loads(env.vragen[0].rsplit("\n", 1)[1])["horizon"] == 5
    assert cast(Document, env.runs[-1].opgeloste_invoer["waarden"])["h"] == 5


@pytest.mark.parametrize("hersteld", [True, False])
def test_onbruikbare_modelzone_gaat_naar_bestaande_herstelbeurt(hersteld: bool) -> None:
    env = Omgeving()
    fout = invoer()
    cast(Document, cast(list[Document], fout["scenarios"])[0]["waarde"])["bufferpad"] = [1000] * 6
    env.uitvoer = (
        [fout, wijzigingen(("scenarios[negatief].bufferpad", [0] * 6))] if hersteld else [fout]
    )
    env.voer_uit()
    assert len(env.vragen) == (2 if hersteld else 3)
    assert "Modelzone" in env.vragen[1] and "buffertekort" in env.vragen[1]
    assert HERSTEL in env.vragen[1]
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert env.opdracht.run_id == env.runs[-1].id
    zone = cast(Document, env.runs[-1].uitvoer["modelzone"])
    assert zone["status"] == ("bruikbaar" if hersteld else "geblokkeerd")
    assert env.dossier.analytics.herhaal(env.runs[-1].id) == ()


def test_ongeldig_herstel_behoudt_laatste_opgeslagen_run() -> None:
    env = Omgeving()
    fout = invoer()
    cast(Document, cast(list[Document], fout["scenarios"])[0]["waarde"])["bufferpad"] = [1000] * 6
    env.uitvoer = [fout, wijzigingen(("opening.cash", "ongeldig"))]
    env.voer_uit()
    assert len(env.vragen) == 3 and len(env.runs) == 1
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert env.opdracht.run_id == env.runs[0].id
    assert env.opdracht.reden is not None and "opening.cash" in env.opdracht.reden


def test_ontbrekend_basisscenario_aanvullen_met_een_rolpad() -> None:
    env, geldig = grootbedrijf()
    scenarios = cast(list[Document], geldig["scenarios"])
    basis = next(s for s in scenarios if cast(Document, s["waarde"])["rol"] == "basis")
    scenarios.remove(basis)
    fout = deepcopy(geldig)
    scenarios.append(basis)  # Aanvullen behoudt de volgorde van de andere scenario's.
    env.uitvoer = [fout, wijzigingen(("scenarios[basis]", basis))]

    env.voer_uit()

    assert len(env.vragen) == 2
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.runs) == 1 and env.opdracht.run_id == env.runs[0].id
    assert eigen(env.runs[0].aannames) == eerste_analyse._aannames(geldig, P.isoformat())
    assert fout["scenarios"] == scenarios[:-1]  # Ook de providerbasis blijft intact.
    assert env.dossier.analytics.herhaal(env.runs[0].id) == ()


@pytest.mark.parametrize("onbekend_pad", [False, True])
def test_ontbrekend_vijfde_jaar_aanvullen_met_een_veldpad(onbekend_pad: bool) -> None:
    env, geldig = grootbedrijf()
    fout = deepcopy(geldig)
    basis = next(
        cast(Document, s["waarde"])
        for s in cast(list[Document], fout["scenarios"])
        if cast(Document, s["waarde"])["rol"] == "basis"
    )
    jaren = cast(list[Document], basis["jaren"])
    vijfde = jaren.pop()
    eerste_vier = deepcopy(jaren)
    assert fout["n"] == 5 and len(jaren) == 4
    aanvulling = ("scenarios[basis].jaren[5]", vijfde)
    env.uitvoer = [fout]
    if onbekend_pad:
        env.uitvoer.append(wijzigingen(aanvulling, ("opening.onbekend", 1)))
    env.uitvoer.append(wijzigingen(aanvulling))
    env.voer_uit()
    assert len(env.vragen) == (3 if onbekend_pad else 2)
    if onbekend_pad:
        assert "opening.onbekend" in env.vragen[2] and "basis ongewijzigd" in env.vragen[2]
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.runs) == 1
    verwacht = eerste_analyse._aannames(geldig, P.isoformat())
    assert eigen(env.runs[0].aannames) == verwacht
    # De providerinvoer en haar eenheden zijn ook na validatie niet gemuteerd.
    assert jaren == eerste_vier and len(jaren) == 4
    assert env.dossier.analytics.herhaal(env.runs[0].id) == ()


def test_onbekend_pad_verwerpt_ook_eerdere_wijzigingen_in_de_lijst() -> None:
    env = Omgeving()
    data = invoer()
    opening = cast(Document, data["opening"])
    omzet = opening["omzet"]
    opening["omzet"] = "100"  # zonder reden
    oorspronkelijk = deepcopy(opening["cash"])
    env.uitvoer = [
        data,
        wijzigingen(
            ("opening.cash", {"waarde": 999, "reden": "Mag niet doorlekken."}),
            ("opening.onbekend", 1),
        ),
        wijzigingen(("opening.omzet", omzet)),
    ]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == 3 and len(env.runs) == 1
    assert "opening.onbekend" in env.vragen[2] and "basis ongewijzigd" in env.vragen[2]
    assert cast(Document, env.runs[0].aannames["opening"])["cash"] == oorspronkelijk


@pytest.mark.parametrize("onleesbaar", ["geen JSON", "[]"])
def test_zonder_leesbare_basis_blijft_het_volledige_bestand_nodig(onleesbaar: str) -> None:
    env = Omgeving()
    data = invoer()
    cash = cast(Document, data["opening"]).pop("cash")
    env.uitvoer = [
        {"aannames_json": onleesbaar},
        data,
        wijzigingen(("opening.cash", cash)),
    ]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == 3 and len(env.runs) == 1
    assert HERSTEL in env.vragen[1] and weigeringen(env.vragen[1])
    assert env.schrijver.read_json.call_args_list[1].args[0]["required"] == ["aannames_json"]


def test_verwijderd_veld_ontbreekt_in_de_opgeslagen_aannames() -> None:
    env = Omgeving()
    data = invoer()
    data["q"] = "0.1"  # De bestaande controle vraagt dit weg te laten.
    env.uitvoer = [data, wijzigingen(verwijder=("q",))]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == 2 and len(env.runs) == 1
    assert "q" not in env.runs[0].aannames
    assert cast(Document, env.runs[0].opgeloste_invoer["waarden"])["q"] == PROFIEL.q


def test_inrichten_start_op_het_zojuist_teruggegeven_snapshot() -> None:
    env = Omgeving()
    later = replace(
        env.snapshot, id=uuid4(), recorded_at=env.snapshot.recorded_at + timedelta(days=1)
    )
    env.dossier.evidence.snapshots.return_value = (later, env.snapshot)
    with pytest.raises(ValueError, match="Ongeldig snapshot"):
        eerste_analyse.start_met_peildatum(env.open, env.effect, "codex", snapshot_id=uuid4())
    opdracht, _ = eerste_analyse.start_met_peildatum(
        env.open, env.effect, "codex", snapshot_id=env.snapshot.id
    )
    assert opdracht.snapshot_id == env.snapshot.id


def test_nieuwste_snapshot_en_geen_actualiteitspoort() -> None:
    env = Omgeving()
    ouder = replace(
        env.snapshot, id=uuid4(), recorded_at=env.snapshot.recorded_at - timedelta(days=1)
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot, ouder)
    assert eerste_analyse.stand(env.open, env.effect).snapshot_id == env.snapshot.id
    # Een na het snapshot toegevoegd document hoort niet bij de modelinvoer.
    later = MagicMock(id=uuid4(), filename="later-toegevoegd.pdf")
    env.dossier.evidence.documents.return_value = [
        *env.dossier.evidence.documents.return_value,
        later,
    ]
    env.dossier.evidence.documents.side_effect = AssertionError("actuele documenten")
    with patch.object(eerste_analyse._logger, "info") as log:
        env.voer_uit()
    assert env.opdracht is not None and env.opdracht.snapshot_id == env.snapshot.id
    prompt = env.vragen[0]
    assert (
        str(env.doc) in prompt and "proefrapport.txt" in prompt and "stabiele kasstromen" in prompt
    )
    # Alleen de snapshotcitaten van het gelezen snapshot, niet de rest van de passage.
    env.dossier.evidence.snapshot_passages.assert_called_once_with(env.effect, env.snapshot)
    assert "Niet geciteerde rest" not in prompt
    assert "later-toegevoegd.pdf" not in prompt and str(later.id) not in prompt
    # De acceptatieproef leest het werkelijk meegegeven aantal uit deze logregel.
    log.assert_any_call("Eerste analyse %s: %d snapshotpassages meegegeven", env.opdracht.id, 1)
    assert '"aannamevorm"' in prompt and '"beslisprofiel"' in prompt
    env.dossier.evidence.document_actualiteit.assert_not_called()


def test_analyse_opnieuw_opstellen_naast_bestaande_analyse() -> None:
    """Een start zonder vertrekpunt maakt ook met een analyse een opdracht op het nieuwste
    snapshot en een nieuwe run; de eerdere run blijft. Gelijke invoer opent de bestaande run,
    zonder nieuw advies; zonder snapshot blijft de weigering."""
    env = Omgeving()
    env.voer_uit()
    eerste = env.runs[0]
    env.dossier.opdrachten.start.reset_mock()
    later = env.snapshot.recorded_at + timedelta(days=1)
    nieuwer = replace(env.snapshot, id=uuid4(), recorded_at=later)
    env.dossier.evidence.snapshots.return_value = (env.snapshot, nieuwer)
    env.dossier.evidence.snapshot.return_value = nieuwer
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert env.opdracht.snapshot_id == nieuwer.id
    assert env.runs[0] is eerste and len(env.runs) == 2 and env.opdracht.run_id == env.runs[1].id
    env.dossier.opdrachten.start.assert_called_once()
    env.store.add.side_effect = lambda run: RunMade(eerste, False)
    env.dossier.opdrachten.start.reset_mock()
    env.voer_uit()
    assert env.opdracht.status == "gereed" and env.opdracht.run_id == eerste.id
    assert len(env.runs) == 2
    env.dossier.opdrachten.start.assert_not_called()
    env.dossier.evidence.snapshots.return_value = ()
    with pytest.raises(ValueError, match="Maak eerst een snapshot"):
        eerste_analyse.start(env.open, env.effect, "codex")


def test_opnieuw_opstellen_opent_bestaande_analyse_na_eigen_tussenrun() -> None:
    """R1-F1: herstelt de agent na een geblokkeerde tussenrun naar de invoer van een bestaande
    analyse, dan opent die bestaande analyse, niet de nieuwere tussenrun."""
    env = Omgeving()
    env.voer_uit()
    (eerste,) = env.runs
    env.dossier.opdrachten.start.reset_mock()
    data = invoer()
    scenario = cast(Document, cast(list[Document], data["scenarios"])[0]["waarde"])
    scenario["bufferpad"] = [1000] * 6
    env.vragen.clear()
    env.uitvoer = [data, wijzigingen((f"scenarios[{scenario['rol']}].bufferpad", [0] * 6))]
    # De eerste poging bewaart een tussenrun; de herstelde invoer is die van de bestaande run.
    env.store.add.side_effect = lambda run: (
        env.add(run) if len(env.runs) == 1 else RunMade(eerste, False)
    )
    env.voer_uit()
    assert len(env.vragen) == 2 and len(env.runs) == 2  # de tussenrun blijft staan
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert env.opdracht.run_id == eerste.id
    env.dossier.opdrachten.start.assert_not_called()


@pytest.mark.parametrize("geval", ["ontbrekend", "zonder_bron", "nul", "aanname"])
def test_eerste_analyse_noemt_splitsing_bij_ontbrekende_peildatumstand(geval: str) -> None:
    env = Omgeving()
    peildatum = date(2026, 6, 15)
    reden = (
        "De kwartaalstand van 2025-12-31 ligt vóór de splitsing 11/10 van 2026-06-08; "
        "de volgende EODHD-stand is nodig. importeer fundamentals."
    )
    env.snapshot = replace(
        env.snapshot,
        reference_date=peildatum,
        values=tuple(
            replace(
                v,
                on_date=peildatum,
                sources=(replace(v.sources[0], on_date=peildatum),),
            )
            if v.concept == "slotkoers"
            else replace(
                v,
                sources=(
                    *v.sources,
                    SnapshotSource(
                        "document",
                        "proef",
                        "Kapitaalbericht 15 juni p. 1",
                        v.value,
                        quote="11 aandelen na splitsing",
                    ),
                ),
            )
            if v.concept == "netto_omzet"
            else v
            for v in env.snapshot.values
            if v.concept != "aandelen_uitstaand"
        ),
        completeness=replace(
            env.snapshot.completeness,
            reference_date=peildatum,
            outcome="onvolledig",
            combinations=(
                CombinationResult(
                    "aandelen_uitstaand", "V", "ontbrekend", None, peildatum, None, (reden,)
                ),
            ),
        ),
    )
    if geval == "nul":
        oude_stand = next(v for v in bron().values if v.concept == "aandelen_uitstaand")
        env.snapshot = replace(
            env.snapshot,
            values=(*env.snapshot.values, replace(oude_stand, on_date=date(2025, 12, 31))),
        )
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    data = invoer()
    cast(Document, data["p0"])["datum"] = peildatum.isoformat()
    cast(Document, cast(Document, data["opening"])["aandelen"])["datum"] = peildatum.isoformat()
    if geval != "ontbrekend":
        data["ontbrekende_invoer"] = {
            "aandelen_uitstaand": {
                "waarde": 0 if geval == "nul" else 11,
                "reden": "Nieuwe stand na splitsing",
                "bron": "" if geval == "zonder_bron" else "Kapitaalbericht 15 juni p. 1",
                "bewijs": celbewijs(
                    env,
                    "2026-06-15\nAandelen  11",
                    label="Aandelen",
                    column="2026-06-15",
                    shown="11",
                ),
            }
        }
    if geval == "nul":
        cast(Document, cast(Document, data["opening"])["aandelen"])["datum"] = "2025-12-31"
    if geval == "zonder_bron":
        for scenario in cast(list[Document], data["scenarios"]):
            jaar = cast(list[Document], cast(Document, scenario["waarde"])["jaren"])[0]
            jaar["dividendvloer"] = {"waarde": "1.20", "eenheid": "bedrag_per_aandeel"}
            for vervolg in cast(list[Document], cast(Document, scenario["waarde"])["jaren"])[1:]:
                vervolg["cashrentevoet"] = "0.01"
    env.uitvoer = [data]
    advies = env.voer_uit()
    context = json.loads(env.vragen[0].rsplit("\n", 1)[1])
    assert context["gevraagde_invoer"]["aandelen_uitstaand"]["datum"] == peildatum.isoformat()
    assert env.opdracht and env.opdracht.status == "gereed", env.opdracht
    run = env.runs[-1]
    assert env.opdracht.run_id == run.id and env.dossier.analytics.herhaal(run.id) == ()
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    opening = cast(Document, waarden["opening"])
    rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
    assert render(rapport).startswith(b"%PDF-")
    if geval == "aanname":
        assert advies and run.geen_oordeel is None
        assert opening["aandelen"] == 11 and run.uitvoer["eigenvermogenskosten"] is not None
        assert any(
            n["soort"] == "aanname"
            and "Nieuwe stand na splitsing" in n["title"]
            and "Kapitaalbericht 15 juni" in n["title"]
            for n in rapport["sources7"]
        )
    else:
        assert not advies and rapport["advice"] == "GEEN OORDEEL"
        assert f"Marktinvoer boekjaar 2025: {reden}" in rapport["cover"]["advice"]["status"]
        assert opening["aandelen"] is None and waarden["markt"] is None
        scenarios = cast(list[Document], run.uitvoer["scenarios"])
        assert len(scenarios) == 4
        for scenario in scenarios:
            eerste = cast(list[Document], scenario["jaren"])[0]
            assert eerste["cash_fcfe"] is not None and eerste["dividend_per_aandeel"] is None
            if geval == "zonder_bron":
                assert eerste["dividend"] is None
        env.dossier.opdrachten.start.assert_not_called()


def test_zonder_passages_en_opnieuw_na_mislukking() -> None:
    env = Omgeving()
    env.dossier.evidence.snapshot_passages.return_value = ()
    env.uitvoer = [{}]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "mislukt"
    mislukt = env.opdracht
    env.uitvoer = [invoer()]
    env.voer_uit()
    laatste = eerste_analyse.stand(env.open, env.effect).opdracht
    assert laatste is not None and laatste.id != mislukt.id and laatste.status == "gereed"
    assert len(env.runs) == 1


def test_prompt_toont_gemotiveerd_interval_vanaf_eerste_poging() -> None:
    env = Omgeving()
    data = invoer()
    data["k_e_zoekinterval"] = {
        "waarde": {"ondergrens": "0.01", "bovengrens": "0.30"},
        "reden": "Analistenaanname: ruime band rond de kapitaalkosten uit het snapshot.",
    }
    env.uitvoer = [data]
    env.voer_uit()
    context = lees_document(env.vragen[0].rsplit("\n", 1)[1])
    vorm = cast(Document, context["aannamevorm"])
    assert "k_e_zoekinterval" in cast(list[str], vorm["required"])
    interval = cast(Document, cast(Document, vorm["properties"])["k_e_zoekinterval"])
    assert interval["required"] == ["waarde", "reden"]
    velden = cast(Document, interval["properties"])
    assert velden["waarde"] == {"$ref": "#/$defs/GroeiInterval"}
    assert cast(Document, velden["reden"])["pattern"] == r"\S"
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == len(env.runs) == 1
    assert cast(Document, env.runs[0].uitvoer["omslag_k_e"])["status"] != "niet van toepassing"


@pytest.mark.parametrize("veld", ["p0", "aandelen", "methode", "scenario", "gewicht", "markt"])
def test_uitvoer_behoudt_snapshot_en_gemotiveerde_scenarios(veld: str) -> None:
    data = invoer()
    if veld == "p0":
        data["p0"] = {"waarde": "50", "reden": "Eigen koers"}
    elif veld == "aandelen":
        cast(Document, data["opening"])["aandelen"] = {"waarde": 1, "reden": "Eigen aandelen"}
    elif veld == "methode":
        data["methode"] = cast(Document, data["methode"])["waarde"]
    elif veld == "markt":
        data["markt"] = {}
    else:
        scenarios = cast(list[Document], data["scenarios"])
        if veld == "scenario":
            scenarios[0]["reden"] = " "
        else:
            cast(Document, scenarios[0]["waarde"])["gewicht"] = "0.25"
    with pytest.raises(ValueError):
        eerste_analyse._aannames(data, P.isoformat())


def grootbedrijf() -> tuple[Omgeving, Document]:
    """Vier vijfjaarspaden op de schaal van het waargenomen dividendprobleem."""
    env = Omgeving()
    waarden = {
        "netto_omzet": Decimal(92352000000),
        "aandelen_uitstaand": Decimal(881000000),
        "bruto_schuld_totaal": Decimal(18403000000),
    }
    env.snapshot = replace(
        env.snapshot,
        values=tuple(
            replace(v, value=waarden[v.concept]) if v.concept in waarden else v
            for v in env.snapshot.values
        ),
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    data = invoer()
    data["opening"] = {
        "omzet": {"snapshot": "netto_omzet", "periode": "2025"},
        "aandelen": {"snapshot": "aandelen_uitstaand", "datum": P.isoformat()},
        "bruto_schuld": {
            "waarde": 18403000000,
            "reden": "Proefbalans.",
            "bron": "Proefbalans p. 1",
        },
        "cash": {"waarde": 3547000000, "reden": "Proefbalans.", "bron": "Proefbalans p. 1"},
        "werkkapitaal": {
            "waarde": -1457000000,
            "reden": "Proefbalans.",
            "bron": "Proefbalans p. 1",
        },
    }
    for scenario in cast(list[Document], data["scenarios"]):
        inhoud = cast(Document, scenario["waarde"])
        inhoud["bufferpad"] = [3500000000] * 6
        for jaar in cast(list[Document], inhoud["jaren"]):
            jaar.update(
                omzetgroei="0.03",
                ebitmarge="0.039",
                afschrijvingsratio="0.0388",
                sbc_ratio="0.0008",
                schuldrentevoet="0.044",
                cashrentevoet="0.03",
                belastingtarief="0.25",
                werkkapitaalratio="-0.016",
                capexratio="0.028",
                nieuwe_schuld=500000000,
                aflossing=2100000000,
                payout="0.5",
                cashbeleid="dividend boven de buffer",
                dividendvloer={"waarde": "1.20", "eenheid": "bedrag_per_aandeel"},
            )
    return env, data


def basislijnproef() -> tuple[Omgeving, Document]:
    env, data = grootbedrijf()
    periode = ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28))
    env.snapshot = replace(
        env.snapshot,
        values=tuple(v for v in env.snapshot.values if v.concept not in JAARWAARDEN)
        + tuple(
            SnapshotValue(
                k,
                None if k in BALANS else periode,
                periode.end if k in BALANS else None,
                Decimal(v),
                "aantal" if k == BELASTINGBEWIJS else "bedrag",
                None if k == BELASTINGBEWIJS else "EUR",
                "bevestigd",
                (
                    SnapshotSource(
                        "document",
                        "proef",
                        "Belastingtoelichting p. 20"
                        if k == BELASTINGBEWIJS
                        else "Proefjaarverslag 2025, p. 10",
                        Decimal(v),
                    ),
                ),
                True,
            )
            for k, v in JAARWAARDEN.items()
        ),
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    opening = cast(Document, data["opening"])
    opening.pop("werkkapitaal")
    for veld, begrip in (("cash", "liquide_middelen"), ("bruto_schuld", "bruto_schuld_totaal")):
        opening[veld] = {"snapshot": begrip, "datum": str(periode.end)}
    cast(Document, cast(Document, data["methode"])["waarde"])["leases"] = "financiering"
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            # Deze proef toetst aanvullen en herkomst, zonder afbouw van schuld.
            jaar.update(nieuwe_schuld=0, aflossing=0)
            for veld in JAARVELDEN:
                jaar.pop(veld)
    return env, data


@pytest.mark.parametrize(
    ("openingsveld", "renteveld"),
    [("cash", "cashrentevoet"), ("bruto_schuld", "schuldrentevoet")],
)
def test_nulopening_laat_rentevoet_op_boekjaar_en_eigen_waarde_staan(
    openingsveld: str, renteveld: str
) -> None:
    env, data = basislijnproef()
    reden = f"Eigen {renteveld} bij nulopening; Proefjaarverslag 2025, p. 10."
    cast(Document, data["opening"])[openingsveld] = {
        "waarde": 0,
        "reden": "Analistenaanname: openingsstand nul.",
    }
    for scenario in cast(list[Document], data["scenarios"]):
        inhoud = cast(Document, scenario["waarde"])
        inhoud["bufferpad"] = [0] * 6
        for jaar in cast(list[Document], inhoud["jaren"]):
            jaar.update(aflossing=0, nieuwe_schuld=0)
            jaar[renteveld] = {"waarde": "0.03", "reden": reden}
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == len(env.runs) == 1
    prompt = env.vragen[0]
    context = lees_document(prompt.rsplit("\n", 1)[1])
    voorbeeld = cast(Document, cast(Document, context["basislijn"])[renteveld])
    assert Decimal(str(voorbeeld["waarde"])) > 0
    run = env.runs[0]
    # De nulopening raakt de boekjaarnoemer niet (AF-08); de eigen waarde gaat vóór.
    werkelijk = cast(Document, cast(Document, run.opgeloste_invoer["basislijn"])[renteveld])
    assert werkelijk["waarde"] == Decimal(str(voorbeeld["waarde"]))
    for scenario in cast(
        list[Document], cast(Document, run.opgeloste_invoer["waarden"])["scenarios"]
    ):
        for nr, jaar in enumerate(cast(list[Document], scenario["jaren"]), 1):
            assert jaar[renteveld] == Decimal("0.03")
            pad = f"scenarios[{scenario['rol']}].jaren[{nr}].{renteveld}"
            assert cast(Document, run.opgeloste_invoer["herkomst"])[pad] == {
                "reden": reden,
                "bron": "aannamebestand",
            }
    assert env.dossier.analytics.herhaal(run.id) == ()


@pytest.mark.parametrize("afwijkend", [False, True])
def test_analyse_behoudt_ook_gelijke_werkkapitaalreden_zonder_runmutatie(
    afwijkend: bool,
) -> None:
    env, data = basislijnproef()
    reden = (
        "Eigen werkkapitaal: Proefjaarverslag 2025, p. 10."
        if afwijkend
        else "Volgt het boekjaar 2025"
    )
    cast(Document, data["opening"])["werkkapitaal"] = {
        "waarde": -1400000000 if afwijkend else -1457000000,
        "bron": "Proefjaarverslag 2025, p. 10",
        "reden": reden,
    }
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.runs) == len(env.vragen) == 1
    run = env.runs[0]
    voor = deepcopy(run)
    gelezen = analyse_in_dossier(env.dossier, run.id)
    post = next(
        p
        for p in cast(list[Document], cast(Document, gelezen.broncontrole)["posten"])
        if p["post"] == "opening.werkkapitaal"
    )
    assert post["herkomst"] == reden
    assert cast(Document, gelezen.openingsherkomst["werkkapitaal"])["reden"] == reden
    redenen = [
        r.reden for r in gelezen.aannameredenen if r.aannamepad.aanname == "opening.werkkapitaal"
    ]
    assert redenen == [reden]
    assert run == voor
    assert (
        cast(Document, cast(Document, run.opgeloste_invoer["herkomst"])["opening.werkkapitaal"])[
            "reden"
        ]
        == reden
    )
    bewaard = next(
        p
        for p in cast(list[Document], cast(Document, run.uitvoer["broncontrole"])["posten"])
        if p["post"] == "opening.werkkapitaal"
    )
    assert bewaard["herkomst"] == reden
    assert env.dossier.analytics.herhaal(run.id) == ()


def test_analyse_levert_kasdocumenten_en_voorbehouden_alleen_vanaf_hun_versie() -> None:
    env, data = basislijnproef()
    data["beslissende_lacunes"] = [
        {"tekst": "Herfinanciering 2027 onbekend.", "bron": "Proefjaarverslag p. 10"}
    ]
    env.uitvoer = [data]
    env.voer_uit()
    run = env.runs[0]
    gelezen = analyse_in_dossier(env.dossier, run.id)
    assert gelezen.kasrendement_j1 == run.uitvoer["kasrendement_j1"]
    assert gelezen.kasbrugtoets == run.uitvoer["kasbrugtoets"]
    lacunes = cast(Document, run.opgeloste_invoer["waarden"])["beslissende_lacunes"]
    assert (
        lacunes
        and [{"tekst": item.tekst, "bron": item.bron} for item in gelezen.beslissende_lacunes or ()]
        == lacunes
    )
    env.runs[0] = replace(run, calculation_version=6)
    oud = analyse_in_dossier(env.dossier, run.id)
    assert oud.kasrendement_j1 == run.uitvoer["kasrendement_j1"] and oud.kasbrugtoets is None


def test_sbc_bij_gelijke_waarde_houdt_de_eigen_reden_en_de_basislijnbron() -> None:
    env, data = basislijnproef()
    with localcontext() as context:
        context.prec = 34
        ratio = Decimal(70) / Decimal(92352)
    _jaar(data, "basis")["sbc_ratio"] = {"waarde": ratio, "reden": "Eigen beloningsraming"}
    env.uitvoer = [data]
    env.voer_uit()
    assert len(env.vragen) == 1
    (run,) = env.runs
    gelezen = analyse_in_dossier(env.dossier, run.id)
    pad = "scenarios[basis].jaren"
    assert f"{pad}[1].sbc_ratio" not in gelezen.basislijnpaden
    assert f"{pad}[2].sbc_ratio" in gelezen.basislijnpaden
    herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
    assert cast(Document, herkomst[f"{pad}[1].sbc_ratio"])["reden"] == "Eigen beloningsraming"
    bron = cast(Document, herkomst[f"{pad}[2].sbc_ratio"])
    assert bron["reden"] == (
        "volgt de basislijn: aandelengebaseerde_beloning / netto_omzet, boekjaar 2025"
    )
    assert [(b["snapshot"], b["waarde"]) for b in cast(list[Document], bron["bronnen"])] == [
        ("aandelengebaseerde_beloning", 70000000),
        ("netto_omzet", 92352000000),
    ]


def test_basislijn_van_eerste_analyse_naar_nieuwer_snapshot() -> None:
    env, data = basislijnproef()
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == len(env.runs) == 1
    context = lees_document(env.vragen[0].rsplit("\n", 1)[1])
    basis = cast(Document, context["basislijn"])
    assert (
        cast(Document, basis["schuldrentevoet"])["regel"]
        == "rentelasten_totaal / bruto_schuld_totaal"
    )
    assert cast(Document, basis["schuldrentevoet"])["boekjaar"] == "2025"
    oud = env.runs[0]
    assert env.dossier.analytics.herhaal(oud.id) == ()
    # Het volgende snapshot bevat zowel het oude als het nieuwe afgesloten boekjaar.
    nieuw = replace(
        env.snapshot,
        id=uuid4(),
        reference_date=date(2027, 11, 28),
        values=env.snapshot.values
        + tuple(
            replace(
                v,
                period=ReportingPeriod("boekjaar", "2026", date(2025, 12, 29), date(2026, 12, 27))
                if v.period
                else None,
                on_date=date(2026, 12, 27) if v.on_date else None,
                value=v.value * 2 if v.concept == "afschrijvingen_amortisatie" else v.value,
            )
            for v in env.snapshot.values
            if v.concept in JAARWAARDEN
        )
        + tuple(
            replace(v, on_date=date(2027, 11, 28))
            for v in env.snapshot.values
            if v.concept in ("slotkoers", "aandelen_uitstaand")
        ),
    )
    gemaakt = env.dossier.analytics.nieuwe_analyse(
        env.effect, snapshot_invoer(env.dossier, nieuw), oud
    ).run
    assert (
        cast(Document, cast(Document, gemaakt.opgeloste_invoer["waarden"])["opening"])[
            "werkkapitaal"
        ]
        == -1457000000
    )
    bron = cast(Document, gemaakt.opgeloste_invoer["herkomst"])
    pad = "scenarios[basis].jaren[5].afschrijvingsratio"
    assert cast(Document, bron[pad])["boekjaar"] == "2026"
    nieuwe_ratio = cast(
        Document, cast(Document, gemaakt.opgeloste_invoer["basislijn"])["afschrijvingsratio"]
    )["waarde"]
    assert abs(
        cast(Decimal, nieuwe_ratio)
        - Decimal(str(cast(Document, basis["afschrijvingsratio"])["waarde"])) * 2
    ) < Decimal("1e-27")
    assert (
        cast(Document, cast(Document, oud.opgeloste_invoer["herkomst"])[pad])["boekjaar"] == "2025"
    )
    assert env.dossier.analytics.herhaal(oud.id) == ()
    assert env.dossier.analytics.herhaal(gemaakt.id) == ()


def rapportproef(*, alleen_netto: bool) -> tuple[Omgeving, Document]:
    """Vier vijfjaarspaden; kasbrug op de schaal van de spec, dividend is proefdata."""
    env, data = grootbedrijf()
    periode = ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28))
    posten = {
        "operationele_kasstroom": Decimal(6989000000),
        "capex_totaal": Decimal(2564000000),
        "betaalde_rente_buiten_cfo": Decimal(261000000),
        "leasebetalingen": Decimal(1944000000),
        "nettowinst_gewone_aandeelhouders": Decimal(6464640000),
        "bedrijfsresultaat_ifrs": Decimal(6464640000),
        "afschrijvingen_amortisatie": Decimal(0),
        "aandelen_uitstaand": Decimal(881000000),
        "liquide_middelen": Decimal(3547000000),
        "mutatie_werkkapitaal": Decimal(0),
        "betaald_dividend": Decimal("1045000123.45"),
        "inkoop_eigen_aandelen": Decimal(1008000000),
        "kortlopende_beleggingen": Decimal(0),
        "minderheidsbelangen": Decimal(0),
    }
    env.snapshot = replace(
        env.snapshot,
        values=env.snapshot.values
        + tuple(
            SnapshotValue(
                begrip,
                periode,
                None,
                bedrag,
                "aantal" if begrip == "aandelen_uitstaand" else "bedrag",
                "EUR",
                "bevestigd",
                (
                    SnapshotSource(
                        "document",
                        "proef",
                        "Proefjaarverslag p. 10",
                        bedrag,
                        date(2026, 3, 1),
                        available_on=date(2026, 3, 1),
                    ),
                ),
                True,
            )
            for begrip, bedrag in posten.items()
        ),
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    cast(Document, data["opening"])["werkkapitaal"] = {
        "waarde": 0,
        "reden": "Proefbalans.",
        "bron": "Proefbalans p. 1",
    }
    cast(Document, cast(Document, data["methode"])["waarde"])["leases"] = "financiering"
    with localcontext() as context:
        context.prec = 60  # De ratio's moeten op kernprecisie exact deze proefbedragen geven.
        capexratio = Decimal(2564000000) / Decimal(92352000000)
        leaseaflossingsratio = Decimal(1944000000) / Decimal(92352000000)
    for scenario in cast(list[Document], data["scenarios"]):
        inhoud = cast(Document, scenario["waarde"])
        inhoud["bufferpad"] = [0] * 6
        inhoud["verkoopaanname"] = {
            "waarde": {"naam": "EV/EBITDA", "ev_ebitda": Decimal("6.2")},
            "reden": "Analistenaanname: 6,2x, Proefjaarverslag p. 10, historische band 5,5-6,8x.",
        }
        for jaar in cast(list[Document], inhoud["jaren"]):
            jaar.update(
                omzetgroei=0,
                ebitmarge=Decimal(".07"),
                afschrijvingsratio=0,
                sbc_ratio=0,
                schuldrentevoet=0,
                cashrentevoet=0,
                belastingtarief=0,
                werkkapitaalratio=0,
                overige_nietkas=-261000000,
                cashcorrectie=-110640000 if alleen_netto else 524360000,
                nieuwe_schuld=0,
                aflossing=0,
                capexratio=capexratio,
                leaseaflossingsratio=leaseaflossingsratio,
            )
    data["ev_posten"] = {
        begrip: {"snapshot": begrip, "periode": "2025"}
        for begrip in ("kortlopende_beleggingen", "minderheidsbelangen")
    }
    component: Document = {
        "valuta": "EUR",
        "periode": "2025",
        "grondslag": "gerealiseerd",
        "bron": "Proefjaarverslag p. 10, boekjaar tot 28 december 2025",
    }
    uitkeringen: Document = {
        "dividend": {
            **component,
            "bedrag": posten["betaald_dividend"] / Decimal(881000000),
        },
    }
    if alleen_netto:
        data["kasbrugafwijking"] = {
            "waarde": True,
            "reden": "Analistenaanname: € 635 mln minder overige kasinstroom dan in 2025 "
            "(€ 2,22 mrd vrije kasstroom); Proefjaarverslag p. 10. Geen nieuwe nettoschuld.",
        }
        data["beslissende_lacunes"] = [
            "Bruto-inkoop open: alleen netto-inkoop € 1,008 mrd over 2025 bekend; "
            "Proefjaarverslag p. 10. Uitgifte niet afzonderlijk bewezen."
        ]
    else:
        uitkeringen.update(
            inkoop={**component, "bedrag": 1100000000, "bron": "Proefjaarverslag p. 11: bruto"},
            uitgifte={**component, "bedrag": 92000000, "bron": "Proefjaarverslag p. 12: uitgifte"},
        )
    data.update(
        uitkeringen=uitkeringen,
        historische_kasbasis={
            "2025": {"leasebetalingen_buiten_cfo": True, "vindplaats": "Proefjaarverslag p. 10"}
        },
        alternatieven={
            "beleggersvaluta": "EUR",
            "rijen": [
                {
                    "label": "Marktrendementseis",
                    "role": "market",
                    "return_kind": "capm_required",
                    "annual_return": Decimal(".078"),
                    "currency": "EUR",
                    "as_of": "2026-03-10",
                    "source_refs": ["impliciet_indexrendement.txt passage 1"],
                    "comparison": {"costs": "before", "tax": "before", "horizon_years": 5},
                }
            ],
        },
    )
    return env, data


def celbewijs(  # noqa: PLR0913 — cel, label, kolom, getal en schaal zijn het bestaande bewijscontract
    env: Omgeving,
    tekst: str,
    *,
    label: str,
    column: str,
    shown: str,
    scale: int = 1,
) -> Document:
    """Een echte cel in een meegegeven snapshotpassage, zonder het gevraagde feit te vullen."""
    positie = 10
    document = uuid4()
    bron = SnapshotSource(
        "document",
        "proef",
        "Proefjaarverslag p. 10",
        Decimal(0),
        document_id=document,
        position=positie,
        quote=tekst,
    )
    eerste, *rest = env.snapshot.values
    env.snapshot = replace(
        env.snapshot, values=(replace(eerste, sources=(*eerste.sources, bron)), *rest)
    )
    passages = (
        *env.dossier.evidence.snapshot_passages.return_value,
        SnapshotPassage(DocumentPassage(document, positie, tekst), uuid4(), (tekst,)),
    )
    env.snapshot = replace(env.snapshot, passages={env.effect: passages})
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot_passages.return_value = passages
    return {
        "document_id": str(document),
        "position": positie,
        "label": label,
        "column": column,
        "shown": shown,
        "scale": scale,
    }


@pytest.mark.parametrize(
    ("kop", "rij", "getoond", "schaal", "geldig"),
    [
        ("2025", "12", "12", 1, False),
        ("2025  2024", "12  18", "18", 1000, False),
        ("2025  2024", "12  18", "12", 1000, True),
        ("2024 | 2025", "18 | 12", "12", 1000, True),
        ("2025  2024", "18", "18", 1000, False),
        ("2025  2025-12-28  2026  2026-11-03", "1", "1", 1000, False),
    ],
)
def test_celbewijs_volgt_schaal_en_jaarkolom(
    kop: str, rij: str, getoond: str, schaal: int, geldig: bool
) -> None:
    env, data = rapportproef(alleen_netto=False)
    env.snapshot = _balans_met_tekorten(env.snapshot, "minderheidsbelangen")
    bewijs = celbewijs(
        env,
        f"{kop} — in duizend EUR\nMinderheidsbelangen  {rij}",
        label="Minderheidsbelangen",
        column="2025",
        shown=getoond,
        scale=schaal,
    )
    data.pop("ev_posten")
    data["ontbrekende_invoer"] = {
        "minderheidsbelangen": {
            "waarde": int(getoond) * schaal,
            "reden": "Schatting uit de toelichting",
            "bron": "Verslag p. 10",
            "bewijs": bewijs,
        }
    }
    env.uitvoer = [data]
    env.voer_uit()
    if geldig:
        assert env.runs[-1].geen_oordeel is None
        waarden = cast(Document, env.runs[-1].opgeloste_invoer["waarden"])
        assert cast(Document, waarden["ev_posten"])["minderheidsbelangen"] == 12000
    else:
        assert not env.runs and env.opdracht
        assert ("schaal" if schaal == 1 else "kolom") in str(env.opdracht.reden)


def test_oude_verklaringen_blijven_bij_de_historie_en_de_opening() -> None:
    oud = bron()
    einde = date(2025, 12, 28)
    split = "Aandelenstand onbruikbaar door de splitsing van 2026-06-08."
    ttm = "TTM ontbreekt: geen vier aansluitende kwartalen."
    rijen = (
        CombinationResult("aandelen_uitstaand", "O", "ontbrekend", None, einde, None, (split,)),
        CombinationResult("netto_omzet", "O", "ontbrekend", None, P, None, (ttm,)),
        CombinationResult(
            "contractverplichtingen", "O", "ontbrekend", None, einde, None, (CONTRACT_NOTICE,)
        ),
    )
    oud = replace(oud, completeness=replace(oud.completeness, combinations=rijen))
    gelezen = reken.snapshot_invoer(oud)
    assert gelezen.historie[-1]["aandelen_reden"] == split
    assert gelezen.ttm_redenen["netto_omzet"] == ttm
    assert gelezen.contract_melding == CONTRACT_NOTICE
    assert all(r.cause is None for r in oud.completeness.combinations)


@pytest.mark.parametrize("begrip", ["minderheidsbelangen", "kortlopende_beleggingen"])
def test_ev_tekort_blokkeert_alleen_een_ev_verkoop(begrip: str) -> None:
    env, data = rapportproef(alleen_netto=False)
    s = _balans_met_tekorten(env.snapshot, begrip)
    rij = CombinationResult(
        begrip, "V", "ontbrekend", None, date(2025, 12, 28), None, ("geen waarneming",)
    )
    env.snapshot = replace(
        s, completeness=replace(s.completeness, combinations=(rij,), outcome="onvolledig")
    )
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    data.pop("ev_posten")
    for scenario in cast(list[Document], data["scenarios"]):
        verkoop = cast(Document, cast(Document, scenario["waarde"])["verkoopaanname"])
        verkoop["waarde"] = {"naam": "P/FCFE", "p_fcfe": "zonder herwaardering"}
    env.uitvoer = [data]
    env.voer_uit()
    assert env.runs, env.opdracht
    run = env.runs[-1]
    assert run.geen_oordeel is None
    uitleg = cast(Document, run.opgeloste_invoer["invoerverantwoording"])
    assert "Oordeel mogelijk" in str(uitleg[begrip])
    assert reken.snapshot_invoer(env.snapshot).gereedheid[begrip] == "ontbrekend"
    verkoop["waarde"] = {"naam": "EV/EBITDA", "ev_ebitda": 6}
    with pytest.raises(ValueError, match=f"het snapshot mist {begrip}"):
        env.dossier.analytics.maak(
            env.effect, reken.snapshot_invoer(env.snapshot), reken.aannames(data, str(P)), None
        )


def test_celcontrole_gebruikt_vastgelegde_pagina_en_schaal(monkeypatch: pytest.MonkeyPatch) -> None:
    env, data = rapportproef(alleen_netto=False)
    env.snapshot = _balans_met_tekorten(env.snapshot, "minderheidsbelangen")
    bewijs = celbewijs(
        env,
        "2025 — in duizend EUR\nMinderheidsbelangen  12",
        label="Minderheidsbelangen",
        column="2025",
        shown="12",
        scale=1000,
    )
    passages = env.dossier.evidence.snapshot_passages.return_value
    s = env.snapshot
    rij = CombinationResult(
        "minderheidsbelangen",
        "V",
        "ontbrekend",
        None,
        date(2025, 12, 28),
        None,
        ("geen waarneming",),
    )
    selectie = with_meaning(
        Selection(
            s.id,
            s.company_id,
            s.reference_date,
            s.catalog_version,
            s.recorded_at,
            s.values,
            replace(s.completeness, combinations=(rij,)),
            passages={env.effect: passages},
            analysis=s.analysis,
        ),
        CONCEPTS,
        MARKET_KEYS,
    )
    adapter = TypeAdapter(Selection)
    opgeslagen = adapter.dump_json(selectie)
    data.pop("ev_posten")
    data["ontbrekende_invoer"] = {
        "minderheidsbelangen": {
            "waarde": 12000,
            "reden": "Schatting uit de toelichting",
            "bron": "Verslag p. 10",
            "bewijs": bewijs,
        }
    }
    env.snapshot = selectie.freeze()
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.uitvoer = [data]
    env.voer_uit()
    eerste = env.runs[-1]
    assert eerste.geen_oordeel is None
    definitie = CONCEPTS["minderheidsbelangen"]
    monkeypatch.setitem(
        CONCEPTS, definitie.key, replace(definitie, unit="aantal", definition="gewijzigd")
    )
    monkeypatch.setattr("aimm.normalization.api.with_meaning", None)
    snapshot = adapter.validate_json(opgeslagen).freeze()
    invoer_ = reken.snapshot_invoer(snapshot)
    assert invoer_.tekorten["minderheidsbelangen"]["definitie"] == definitie.definition
    herhaald = env.dossier.analytics.maak(
        env.effect,
        reken.met_aanvulbewijs(passages, snapshot, invoer_, eerste.aannames),
        eerste.aannames,
        None,
    ).run
    assert herhaald.opgeloste_invoer == eerste.opgeloste_invoer
    assert herhaald.uitvoer == eerste.uitvoer
    assert herhaald.presentatie == eerste.presentatie
    assert env.dossier.analytics.herhaal(eerste.id) == ()
    for schaal in (1000, 1000000):
        antwoord: Document = {"waarde": 12 * schaal, "bewijs": {**bewijs, "scale": schaal}}
        toets = reken.met_aanvulbewijs(
            passages, snapshot, invoer_, {"ontbrekende_invoer": {"minderheidsbelangen": antwoord}}
        )
        resultaat = toets.aanvulbewijs["minderheidsbelangen"]
        if schaal == 1000:
            assert resultaat["fout"] is None
            assert cast(Document, resultaat["bewijs"])["revisie"] == str(passages[-1].revision)
        else:
            assert "schaal" in str(resultaat["fout"])
    andere = replace(passages[-1], revision=uuid4())
    fout = reken.met_aanvulbewijs(
        (andere,),
        snapshot,
        invoer_,
        {"ontbrekende_invoer": {"minderheidsbelangen": {"waarde": 12000, "bewijs": bewijs}}},
    )
    assert fout.aanvulbewijs["minderheidsbelangen"]["fout"]
    assert snapshot == selectie.freeze()


def _balans_met_tekorten(snapshot: Snapshot, *tekorten: str) -> Snapshot:
    """Dezelfde balans in de twee verslagen en de toelichting bij de beleggingen."""
    waarden = []
    for post in snapshot.values:
        if post.concept in tekorten:
            continue
        if post.concept == "kortlopende_beleggingen":
            bron = post.sources[0]
            bronnen = tuple(
                replace(bron, source_path=pad, quote="Minderheidsbelangen (in duizenden EUR) 12")
                for pad in (bron.source_path, "Verslag p. 8", "Annual Report, Note No. 8")
            )
            waarden.append(replace(post, sources=bronnen))
        else:
            waarden.append(post)
    return replace(snapshot, values=tuple(waarden))


@pytest.mark.parametrize("begrip", ["ongeleverde_sectorbeta", "minderheidsbelangen"])
@pytest.mark.parametrize("geleverd", [True, False])
def test_eerste_analyse_vraagt_ontbrekende_markt_of_ev_post(begrip: str, geleverd: bool) -> None:
    env, data = rapportproef(alleen_netto=False)
    env.snapshot = _balans_met_tekorten(env.snapshot, begrip)
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    data.pop("ev_posten")
    waarde = Decimal("0.71") if begrip == "ongeleverde_sectorbeta" else Decimal(12000)
    if geleverd:
        data["ontbrekende_invoer"] = {
            begrip: {
                "waarde": waarde,
                "reden": "Schatting uit de toelichting",
                "bron": "Verslag p. 8",
                "bewijs": celbewijs(
                    env,
                    "Sectorbèta  0,71\n2026-11-28"
                    if begrip == "ongeleverde_sectorbeta"
                    else "Minderheidsbelangen  12\n2025 — in duizend EUR",
                    label="Sectorbèta"
                    if begrip == "ongeleverde_sectorbeta"
                    else "Minderheidsbelangen",
                    column="2026-11-28" if begrip == "ongeleverde_sectorbeta" else "2025",
                    shown="0,71" if begrip == "ongeleverde_sectorbeta" else "12",
                    scale=1 if begrip == "ongeleverde_sectorbeta" else 1000,
                ),
            }
        }
    elif begrip == "minderheidsbelangen":
        data["ontbrekende_invoer"] = {begrip: {"reden": "Geen uitsplitsing in de balans"}}
    env.uitvoer = [data]
    env.voer_uit()
    vraag = json.loads(env.vragen[0].rsplit("\n", 1)[1])
    assert begrip in vraag["gevraagde_invoer"]
    assert "EvEbitdaVerkoop" in vraag["aannamevorm"]["$defs"]
    assert env.opdracht
    if not geleverd:
        if begrip == "minderheidsbelangen":
            assert "Geen uitsplitsing in de balans" in str(env.opdracht.reden)
            assert not env.runs and "het snapshot mist minderheidsbelangen" in str(
                env.opdracht.reden
            )
        else:
            assert "ongeleverde_sectorbeta ontbreekt" in str(env.runs[0].geen_oordeel)
        return
    run = env.runs[0]
    bron = cast(
        Document, cast(Document, run.opgeloste_invoer["herkomst"])[f"ontbrekende_invoer.{begrip}"]
    )
    assert bron["waarde"] == waarde and bron["reden"] == "Schatting uit de toelichting"
    assert bron["bron"] == "Verslag p. 8" and bron["oorsprong"] == "aanname"
    assert analyse_in_dossier(env.dossier, run.id).aanvullingen[begrip] == bron
    assert run.uitvoer["eigenvermogenskosten"] is not None
    rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
    assert any(
        n["soort"] == "aanname" and f"{waarde} · {bron['reden']} · {bron['bron']}" in n["title"]
        for n in rapport["sources7"]
    )


@pytest.mark.parametrize(
    ("geval", "vindplaats"),
    [
        ("open", "Verslag p. 8 (datum onbekend)"),
        ("ontbreekt", "Verslag p. 8, datum onbekend"),
        ("...", "Annual Report, Note No. 8, Non-controlling interests"),
        ("onbekend", "Note No. 8"),
        (" Bron: ONBEKEND. ", "Verslag p. 8"),
        ("n.v.t.", "Verslag p. 8"),
        ("geen bron beschikbaar", "Verslag p. 8"),
        ("geen bron in het snapshot", "Verslag p. 8"),
        ("niet gevonden", "Verslag p. 8"),
        ("In het snapshot is GEEN onderbouwing aangetroffen.", "Verslag p. 8"),
        ("Snapshot (geen bron beschikbaar)", "Verslag p. 8"),
        ("Eigen aanname", "Verslag p. 8"),
        ("Eigen inschatting", "Verslag p. 8"),
        ("Geen bron in het snapshot, analistenaanname", "Verslag p. 8"),
        ("open", "Verslag p. 8 \u2013 datum onbekend"),
        ("Jaarverslag 2025 vermeldt geen sectorbèta, eigen inschatting", "Proefjaarverslag p. 10"),
        ("open", "Proefjaarverslag blz. 10"),
        ("Proefjaarverslag", "Proefjaarverslag pagina 10, datum onbekend"),
        ("Proefjaarverslag p. 100", "Proefjaarverslag p. 10"),
        ("Ander verslag p. 10", "Proefjaarverslag p. 10"),
        ("Proefjaarverslag p. 10 vermeldt geen sectorbèta", "Verslag p. 8"),
        ("Proefjaarverslag p. 10 (geen sectorbèta vermeld)", "Proefjaarverslag p. 10"),
        ("open", "Proefjaarverslag p. 10 onder Minderheidsbelangen"),
        ("open", "Proefjaarverslag p. 10, onder Minderheidsbelangen"),
    ],
)
def test_verantwoording_per_gevraagde_post(geval: str, vindplaats: str) -> None:
    env, data = rapportproef(alleen_netto=False)
    beta = "ongeleverde_sectorbeta"
    ev = "minderheidsbelangen"
    env.snapshot = _balans_met_tekorten(env.snapshot, beta, ev)
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    data.pop("ev_posten")
    antwoorden: Document = {
        ev: {
            "waarde": 12000,
            "reden": "12 duizend euro in de balans",
            "bron": vindplaats,
            "bewijs": celbewijs(
                env,
                "2025 — in duizend EUR\nMinderheidsbelangen  12",
                label="Minderheidsbelangen",
                column="2025",
                shown="12",
                scale=1000,
            ),
        }
    }
    melding = "antwoord ontbreekt"
    if geval == "open":
        melding = "Geen vergelijkbare sector in het snapshot"
        antwoorden[beta] = {"reden": melding}
    elif geval != "ontbreekt":
        melding = "bruikbare bron"
        antwoorden[beta] = {"waarde": Decimal("0.71"), "reden": "Sectorgemiddelde", "bron": geval}
    if geval == "Proefjaarverslag p. 10 (geen sectorbèta vermeld)":
        cast(Document, antwoorden[beta])["bewijs"] = {
            **cast(Document, cast(Document, antwoorden[ev])["bewijs"]),
            "label": "Sectorbèta",
            "shown": "0,71",
            "scale": 1,
        }
    data["ontbrekende_invoer"] = antwoorden
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht and env.opdracht.run_id
    run = env.dossier.analytics.toon(env.opdracht.run_id)
    detail = analyse_in_dossier(env.dossier, run.id)
    uitleg = detail.invoerverantwoording
    vraag = json.loads(env.vragen[0].rsplit("\n", 1)[1])
    assert set(uitleg) == set(vraag["gevraagde_invoer"]) == {ev, beta}
    assert set(detail.aanvullingen) == {ev}
    assert cast(Document, detail.aanvullingen[ev])["waarde"] == 12000
    bewijs = cast(Document, cast(Document, detail.aanvullingen[ev])["bewijs"])
    assert bewijs["citaat"] == "Minderheidsbelangen 12" and bewijs["revisie"]
    assert vindplaats in uitleg[ev] and melding in uitleg[beta]
    assert detail.eigenvermogenskosten is None and detail.geen_oordeel
    scenario = cast(list[Document], run.uitvoer["scenarios"])[0]
    assert cast(list[Document], scenario["jaren"])[0]["cash_fcfe"] is not None
    assert "Eigenvermogenskosten onbekend" in uitleg[beta]
    assert "Kasstroomprojectie beschikbaar" in uitleg[beta]
    rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
    assert rapport["advice"] == "GEEN OORDEEL"
    for tekst in uitleg.values():
        assert any(tekst in n["title"] for n in rapport["sources7"])


def test_gevolg_noemt_eigenvermogenskosten_alleen_bij_hun_invoer() -> None:
    uitleg: Document = {"ongeleverde_sectorbeta": "Open", "capex_totaal": "Open"}
    gereedheid: Document = dict.fromkeys(uitleg, "ontbrekend")
    _invoergevolgen(
        uitleg, {"gereedheid": gereedheid}, {"eigenvermogenskosten": None, "scenarios": []}
    )
    assert "Eigenvermogenskosten onbekend" in str(uitleg["ongeleverde_sectorbeta"])
    assert "Eigenvermogenskosten" not in str(uitleg["capex_totaal"])


@pytest.mark.parametrize("soort", ["snapshot", "cel"])
@pytest.mark.parametrize("geval", ["geldig", "ander_bedrag", "ander_jaar"])
def test_aanvulbewijs_hoort_bij_waarde_en_periode(soort: str, geval: str) -> None:
    env, data = rapportproef(alleen_netto=False)
    env.snapshot = _balans_met_tekorten(env.snapshot, "minderheidsbelangen")
    doel = "minderheidsbelangen"
    data.pop("ev_posten")
    waarde = 0 if soort == "snapshot" else 12000
    jaar = "2024" if geval == "ander_jaar" else "2025"
    if soort == "snapshot":
        if geval == "ander_jaar":
            post = next(v for v in env.snapshot.values if v.concept == "kortlopende_beleggingen")
            assert post.period
            env.snapshot = replace(
                env.snapshot,
                values=(
                    *env.snapshot.values,
                    replace(
                        post,
                        period=replace(
                            post.period,
                            label="2024",
                            start=date(2023, 12, 30),
                            end=date(2024, 12, 28),
                        ),
                    ),
                ),
            )
        bewijs: Document = {"snapshot": "kortlopende_beleggingen", "periode": jaar}
    else:
        bewijs = celbewijs(
            env,
            f"{jaar} — in duizend EUR\nMinderheidsbelangen  12",
            label="Minderheidsbelangen",
            column=jaar,
            shown="12",
            scale=1000,
        )
    data["ontbrekende_invoer"] = {
        doel: {
            "waarde": waarde + (1 if geval == "ander_bedrag" else 0),
            "reden": "De opgegeven bronwaarde",
            "bron": "Snapshotbron",
            "bewijs": bewijs,
        },
    }
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht
    if geval == "geldig" or (soort == "snapshot" and geval == "ander_jaar"):
        assert env.opdracht.run_id
        run = env.dossier.analytics.toon(env.opdracht.run_id)
        herkomst = cast(
            Document,
            cast(Document, run.opgeloste_invoer["herkomst"])[
                "ontbrekende_invoer.minderheidsbelangen"
            ],
        )
        assert herkomst["waarde"] == waarde
        assert cast(Document, herkomst["bewijs"])["doel"]
    else:
        assert not env.runs
        assert ("andere waarde" if geval == "ander_bedrag" else "periode") in str(
            env.opdracht.reden
        )


@pytest.mark.parametrize("verzonnen", [False, True])
def test_diageo_schatting_bewaart_bronjaar_en_doel(verzonnen: bool) -> None:
    """Bron: Diageo Annual Report 2025 p. 150, USD mln, NCI 2,088.

    De overige cijfers zijn de bestaande synthetische rapportproef, geen Diageo-analyse.
    """
    env, data = rapportproef(alleen_netto=False)
    env.snapshot = _balans_met_tekorten(env.snapshot, "minderheidsbelangen")
    huidig = ReportingPeriod("boekjaar", "2026", date(2025, 7, 1), date(2026, 6, 30))
    bronwaarde = Decimal(2088000000)
    bronpost = SnapshotValue(
        "minderheidsbelangen",
        None,
        date(2025, 6, 30),
        bronwaarde,
        "bedrag",
        "USD",
        "bevestigd",
        (
            SnapshotSource(
                "document",
                "proef",
                "Diageo Annual Report 2025 p. 150",
                bronwaarde,
                quote="30 June 2025 ($ million) · Non-controlling interests 2,088",
            ),
        ),
        True,
    )
    env.snapshot = replace(
        env.snapshot,
        values=(
            *(
                replace(
                    v,
                    period=huidig if v.period else None,
                    on_date=huidig.end if v.on_date == date(2025, 12, 28) else v.on_date,
                    currency="USD" if v.currency == "EUR" else v.currency,
                )
                for v in env.snapshot.values
            ),
            bronpost,
        ),
    )
    data.pop("ev_posten")
    data["historische_kasbasis"] = {
        "2026": {
            "leasebetalingen_buiten_cfo": True,
            "vindplaats": "Proefjaarverslag p. 10",
        }
    }
    data.pop("alternatieven", None)
    cast(Document, data["opening"])["omzet"] = {"snapshot": "netto_omzet", "periode": "2026"}
    reden = (
        "Schatting per 30 juni 2026 gelijk aan de bekende stand per 30 juni 2025 "
        "($ 2,088 mrd); verondersteld gelijkblijven. EABL-transacties kunnen dit wijzigen."
    )
    data["ontbrekende_invoer"] = {
        "minderheidsbelangen": {
            "waarde": bronwaarde + int(verzonnen),
            "reden": reden,
            "bron": "Diageo Annual Report 2025 p. 150",
            "bewijs": {"snapshot": "minderheidsbelangen", "datum": "2025-06-30"},
        }
    }
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht
    if verzonnen:
        assert not env.runs
        assert "andere waarde" in str(env.opdracht.reden)
        return
    assert env.opdracht.run_id
    run = env.dossier.analytics.toon(env.opdracht.run_id)
    detail = analyse_in_dossier(env.dossier, run.id)
    aanname = cast(Document, detail.aanvullingen["minderheidsbelangen"])
    assert aanname["waarde"] == bronwaarde and aanname["oorsprong"] == "aanname"
    assert cast(Document, aanname["periode"])["end"] == "2026-06-30"
    bewijs = cast(Document, aanname["bewijs"])
    assert bewijs["datum"] == "2025-06-30" and bewijs["bronwaarde"] == bronwaarde
    assert bronpost in env.snapshot.values
    tekst = detail.invoerverantwoording["minderheidsbelangen"]
    assert "Schatting" in tekst and reden in tekst
    assert "30-06-2025" in tekst and "30-06-2026" in tekst
    # Na de analyse mogen hernoemen en een latere adviesbeurt de gekozen versie niet wijzigen.
    bron = replace(rapportinvoer(), run=run, snapshot=env.snapshot)
    assert bron.aanbeveling is not None
    for advies in (None, bron.aanbeveling):
        gekozen = replace(bron, aanbeveling=advies)
        opgeslagen = gekozen.invoer()
        rapport = report.schema8(opgeslagen)
        assert any(tekst in noot["title"] for noot in rapport["sources7"])
        assert rapport["advice"] == (advies.uitkomst if advies else detail.modelzone["waarde"])
        pdf = render(rapport)
        hernoemd = replace(gekozen, security=replace(gekozen.security, name="Nieuwe naam"))
        assert render(report.schema8(hernoemd.invoer())) == pdf


def rapportantwoorden(data: Document) -> list[Document]:
    eerste = deepcopy(data)
    verklaring = eerste.pop("kasbrugafwijking", None)
    return [eerste, wijzigingen(("kasbrugafwijking", verklaring))] if verklaring else [eerste]


def ahold_rapportproef() -> tuple[Omgeving, Document]:
    """Twee boekjaren, € 1,07 mrd betaald dividend en een latere rendementsbron."""
    env, data = rapportproef(alleen_netto=True)
    ouder = ReportingPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29))
    waarden = tuple(
        replace(
            v,
            value=Decimal(1070000000),
            sources=tuple(
                replace(bron, value=Decimal(1070000000), available_on=date(2026, 12, 1))
                for bron in v.sources
            ),
        )
        if v.concept == "betaald_dividend"
        else v
        for v in env.snapshot.values
    )
    env.snapshot = replace(
        env.snapshot,
        values=waarden
        + tuple(
            replace(v, period=ouder, on_date=None)
            for v in waarden
            if v.period is not None or v.concept == "bruto_schuld_totaal"
        ),
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    koersen = {
        ouder.end: SnapshotSource(
            "eodhd", "jaarultimolevering", "Proefkoers 2024", Decimal(25), ouder.end
        ),
        date(2025, 12, 28): SnapshotSource(
            "eodhd", "jaarultimolevering", "Proefkoers 2025", Decimal("31.25"), date(2025, 12, 26)
        ),
    }
    env.snapshot = replace(env.snapshot, year_end_closes=tuple(koersen.items()))
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    dividend = cast(Document, cast(Document, data["uitkeringen"])["dividend"])
    dividend["bedrag"] = Decimal(1070000000) / Decimal(881000000)
    cast(Document, data["kasbrugafwijking"])["reden"] = KASBRUGVERKLARING
    alternatieven = cast(list[Document], cast(Document, data["alternatieven"])["rijen"])
    alternatieven[0]["source_refs"] = [ALTERNATIEFBRON]
    multiples = {
        "negatief": "5.5",
        "bescheiden tegenvaller": "5.9",
        "basis": "6.2",
        "positief": "6.8",
    }
    for scenario in cast(list[Document], data["scenarios"]):
        inhoud = cast(Document, scenario["waarde"])
        rol = str(inhoud["rol"])
        inhoud["verkoopaanname"] = {
            "waarde": {"naam": "EV/EBITDA", "ev_ebitda": Decimal(multiples[rol])},
            "reden": f"{rol}: {multiples[rol]}x op dezelfde financieringsleasebasis; "
            "historie 2024-2025 rond 5,7-6,6x. De korting of opslag weerspiegelt het "
            "scenario. Proefjaarverslag p. 10 en Proefkoersen 2024-2025.",
        }
    return env, data


def _controleer_rapportopdracht(vraag: str) -> None:
    # De provider krijgt de opdracht én de vorm van de echte Analytics-lezers.
    assert vraag.startswith(prompt("aanname").tekst + "\n")
    context = lees_document(vraag.rsplit("\n", 1)[1])
    vorm = cast(Document, context["aannamevorm"])
    definities = cast(Document, vorm["$defs"])

    def eigenschappen(naam: str) -> Document:
        return cast(Document, cast(Document, definities[naam])["properties"])

    historie = cast(list[Document], context["boekjaarhistorie"])
    koers = cast(Document, historie[-1]["koers"])
    assert historie[-1]["jaar"] == "2025" and Decimal(str(koers["slotkoers"])) == Decimal("31.25")
    assert koers["levering"] == "jaarultimolevering" and koers["vindplaats"] == "Proefkoers 2025"
    assert koers["handelsdatum"] == "2025-12-26"
    assert "Proefjaarverslag p. 10" in str(historie[-1]["herkomst"])
    waardering = cast(Document, context["historische_waardering"])
    assert waardering["leases"] == "financiering"
    assert "methode.leases = financiering" in vraag
    assert "laag" in cast(Document, waardering["ev_band"])
    bedrag = cast(Document, eigenschappen("Uitkeringsbron")["bedrag"])
    if "$ref" in bedrag:
        bedrag = cast(Document, definities[str(bedrag["$ref"]).rsplit("/", 1)[-1]])
    assert bedrag["type"] == "number" and "anyOf" not in bedrag
    assert {"uitkeringen", "alternatieven", "historische_kasbasis", "kasbrugafwijking"} <= set(
        cast(Document, vorm["properties"])
    )
    assert not {
        "uitkeringen",
        "alternatieven",
        "historische_kasbasis",
        "kasbrugafwijking",
    } & set(cast(list[str], vorm["required"]))
    assert eigenschappen("Uitkeringsinvoer").keys() == {"dividend", "inkoop", "uitgifte"}
    assert {"bedrag", "valuta", "periode", "grondslag", "bron"} <= eigenschappen(
        "Uitkeringsbron"
    ).keys()
    assert "peildatum" not in eigenschappen("Uitkeringsbron")
    assert {"beleggersvaluta", "rijen"} <= eigenschappen("Alternatieveninvoer").keys()
    assert {
        "annual_return",
        "currency",
        "as_of",
        "source_refs",
        "comparison",
        "return_kind",
    } <= eigenschappen("Alternatiefinvoer").keys()
    assert {"leasebetalingen_buiten_cfo", "vindplaats"} <= eigenschappen(
        "HistorischeKasbasis"
    ).keys()
    assert {"waarde", "reden"} <= eigenschappen("Kasbrugafwijking").keys()
    assert "kasbasis" not in eigenschappen("Jaarinvoer")
    assert "Kasbasis" not in definities


@pytest.mark.parametrize("alleen_netto", [False, True])
def test_eerste_analyse_levert_rapportinvoer_tot_in_het_rapport(alleen_netto: bool) -> None:
    env, data = rapportproef(alleen_netto=alleen_netto)
    koersen = {
        date(2025, 12, 28): SnapshotSource(
            "eodhd", "jaarultimolevering", "Proefkoers 2025", Decimal("31.25"), date(2025, 12, 26)
        )
    }
    env.snapshot = replace(env.snapshot, year_end_closes=tuple(koersen.items()))
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.uitvoer = rapportantwoorden(data)

    def schrijf(schema: dict[str, object], vraag: str) -> HeadlessReading:
        if not env.vragen:
            _controleer_rapportopdracht(vraag)
        return env.beurt(schema, vraag)

    env.schrijver.read_json.side_effect = schrijf
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == len(env.runs) == (2 if alleen_netto else 1)
    run = env.runs[-1]
    aanvullend = cast(Document, run.opgeloste_invoer["aanvullend"])
    for veld in ("alternatieven", "historische_kasbasis"):
        assert aanvullend[veld] == data[veld]
    # AIMM dateert het dividend met de bewezen beschikbaarheid uit het snapshot; bruto inkoop
    # en uitgifte hebben geen eigen snapshotpost en blijven ongedateerd.
    assert aanvullend["uitkeringen"] == {
        naam: {**cast(Document, rij), "peildatum": "2026-03-01"} if naam == "dividend" else rij
        for naam, rij in cast(Document, data["uitkeringen"]).items()
    }
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    for scenario in cast(list[Document], waarden["scenarios"]):
        assert scenario["verkoopaanname"] == {"naam": "EV/EBITDA", "ev_ebitda": Decimal("6.2")}
    kasbrug = cast(Document, run.uitvoer["kasbrugtoets"])
    assert kasbrug["status"] == ("afwijkend" if alleen_netto else "aansluitend")
    assert kasbrug["basis_j1"] == Decimal(1585000000 if alleen_netto else 2220000000)
    if alleen_netto:
        assert aanvullend["kasbrugafwijking"] is True and kasbrug["duiding"] == "verklaard"
        assert kasbrug["redenen"] == [cast(Document, data["kasbrugafwijking"])["reden"]]
    assert len(cast(list[Json], kasbrug["scenario_op_h"])) == 4
    rendement = cast(Document, run.uitvoer["uitkeringsrendement"])
    dividend = cast(Document, rendement["dividend"])
    assert dividend["status"] == "bruikbaar" and dividend["periode"] == "2025"
    betaald = next(v.value for v in env.snapshot.values if v.concept == "betaald_dividend")
    terug = cast(Decimal, dividend["waarde"]) * Decimal(10) * Decimal(881000000)
    assert abs(terug / betaald - 1) <= Decimal(".005")
    assert cast(Document, rendement["totaal"])["status"] == "niet van toepassing"
    assert cast(Document, run.uitvoer["alternatieven"])["status"] == "bruikbaar"
    assert env.dossier.analytics.herhaal(run.id) == ()
    rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
    curve = rapport["confidence_page"]["valuation_view"]["curve"]
    assert curve["points"] and curve["multiple"]["model"] == 6.2
    payout = rapport["cover"]["payout"]
    assert payout["dividend"] == float(cast(Decimal, dividend["waarde"]))
    assert payout["period"] == "2025"
    assert payout["dividend_paid_label"] == "€1.045.000.123,45" and payout["source_refs"]
    brug = rapport["company_page"]["cash_bridge"]
    assert any(r["name"] == "Leaseaflossing" for r in brug["comparison"])
    tekst = str(rapport)
    assert "Marktrendementseis" in tekst and "Proefjaarverslag p. 10" in tekst
    if alleen_netto:
        assert "alleen netto-inkoop € 1,008 mrd" in tekst
        assert "inkoop" not in cast(Document, aanvullend["uitkeringen"])
    assert render(rapport).startswith(b"%PDF-")


def test_herstel_vult_bovengrens_van_gemotiveerd_interval_aan() -> None:
    env = Omgeving()
    data = invoer()
    reden = "Analistenaanname: ruime band rond de kapitaalkosten uit het snapshot."
    data["k_e_zoekinterval"] = {"waarde": {"ondergrens": Decimal(".01")}, "reden": reden}
    env.uitvoer = [data, wijzigingen(("k_e_zoekinterval.bovengrens", Decimal(".30")))]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == 2 and len(env.runs) == 1
    run = env.runs[0]
    assert run.aannames["k_e_zoekinterval"] == {
        "waarde": {"ondergrens": Decimal(".01"), "bovengrens": Decimal(".30")},
        "reden": reden,
    }
    assert cast(Document, data["k_e_zoekinterval"])["waarde"] == {"ondergrens": Decimal(".01")}
    assert env.dossier.analytics.herhaal(run.id) == ()


def test_leasegrondslag_herstelt_tot_bruikbare_verkoop_per_scenario() -> None:
    env, data = ahold_rapportproef()
    # Houd de kasbrug gelijk bij de methodewissel: deze proef toetst de EV/EBITDA-
    # grondslag. Een gewijzigde kasbrug vergt terecht eerst een nieuwe berekening.
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["leaseaflossingsratio"] = 0
            jaar["cashcorrectie"] = cast(Decimal, jaar["cashcorrectie"]) - Decimal(1944000000)
    cast(Document, cast(Document, data["methode"])["waarde"])["leases"] = "operationeel"
    eerste = deepcopy(data)
    verklaring = eerste.pop("kasbrugafwijking")
    env.uitvoer = [
        eerste,
        wijzigingen(("methode.leases", "financiering"), ("kasbrugafwijking", verklaring)),
    ]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.runs) == 2 and len(env.vragen) == 2
    assert "Verkoopwaardering basis niet bruikbaar" in env.vragen[1]
    assert "historie met leaseschuld" in env.vragen[1]
    run = env.runs[-1]
    context = lees_document(env.vragen[0].rsplit("\n", 1)[1])
    band = cast(Document, cast(Document, context["historische_waardering"])["ev_band"])
    opgeslagen = cast(Document, cast(Document, run.uitvoer["historie"])["ev_band"])
    assert [Decimal(str(band[k])) for k in ("laag", "hoog")] == [
        opgeslagen[k] for k in ("laag", "hoog")
    ]
    assert band["jaren"] == ["2024", "2025"]
    for scenario in cast(list[Document], run.uitvoer["scenarios"]):
        assert cast(Document, scenario["gekozen_verkoop"])["status"] == "bruikbaar"
        assert cast(Document, scenario["horizonbrug"])["operationele_leases"] is False
    assert env.dossier.analytics.herhaal(run.id) == ()


def kasbrug5045() -> tuple[Omgeving, Document]:
    env, data = rapportproef(alleen_netto=True)
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["cashcorrectie"] = -395640000
    data["kasbrugafwijking"] = {
        "waarde": True,
        "reden": "€ 1,3 mrd ligt binnen 10% van € 2,22 mrd; Proefjaarverslag p. 10.",
    }
    return env, data


def kasbrugfeedback(vraag: str) -> Document:
    return lees_document(weigeringen(vraag).rsplit("Kasbrug groter dan 10%: ", 1)[1])


@pytest.mark.parametrize("variant", ["verklaren", "aansluiten", "ontbreekt", "achterhaald"])
def test_kasbrug5045_herstelt_op_berekende_bedragen_en_bewaart_geen_oude_tekst(
    variant: str,
) -> None:
    env, data = kasbrug5045()
    fout = cast(Document, data["kasbrugafwijking"])["reden"]
    verklaring: Document = {
        "waarde": True,
        "reden": "€ 920 mln lagere overige kasinstroom verklaart € 1,3 mrd tegenover "
        "€ 2,22 mrd; Proefjaarverslag p. 10, kasstroomoverzicht. Capex, rente en leases "
        "blijven gelijk; er is geen nieuwe nettoschuld.",
    }
    tweede = wijzigingen()
    if variant in ("verklaren", "achterhaald"):
        tweede = wijzigingen(("kasbrugafwijking", verklaring))
    if variant in ("aansluiten", "achterhaald"):
        correctie = 524360000 if variant == "aansluiten" else -195640000
        tweede = wijzigingen(("scenarios[basis].jaren[1].cashcorrectie", correctie))
        if variant == "achterhaald":
            tweede = wijzigingen(
                ("scenarios[basis].jaren[1].cashcorrectie", correctie),
                ("kasbrugafwijking", verklaring),
            )
    env.uitvoer = [data, tweede, wijzigingen()]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    # De stappen sluiten aan vanaf de opdrachtstart; de eerste controle draagt de kasbrugreden.
    stappen = [env.stappen[n] for n in sorted(env.stappen)]
    assert stappen[0].soort == "snapshot" and stappen[0].begin == env.opdracht.gestart
    assert all(a.einde == b.begin for a, b in pairwise(stappen))
    assert [(s.soort, s.poging, s.uitkomst) for s in stappen[:4]] == [
        ("snapshot", 1, "klaar"),
        ("aannames", 1, "klaar"),
        ("controle", 1, "bijstellen"),
        ("bijstellen", 2, "klaar"),
    ]
    reden = stappen[2].reden
    assert isinstance(reden, Kasbrugreden)
    assert (reden.boekjaar, reden.gerealiseerd, reden.basis_j1) == (
        "2025",
        Decimal(2220000000),
        Decimal(1300000000),
    )
    assert reden.richting == "lager" and round(reden.afwijking, 4) == Decimal("0.4144")
    assert stappen[-1].soort == "controle" and stappen[-1].uitkomst == "klaar"
    feedback = kasbrugfeedback(env.vragen[1])
    assert cast(Document, feedback["gerealiseerd"])["waarde"] == Decimal(2220000000)
    assert feedback["basis_j1"] == Decimal(1300000000) and feedback["verschil"] == Decimal(
        -920000000
    )
    assert cast(list[Document], feedback["verschilposten"])[0]["naam"] == "Overige niet-kasposten"
    assert "Proefjaarverslag p. 10" in str(feedback["vindplaatsen"])
    assert cast(Document, env.runs[0].uitvoer["kasbrugtoets"])["duiding"] == "onverklaard"
    run = env.runs[-1]
    toets = cast(Document, run.uitvoer["kasbrugtoets"])
    assert toets["duiding"] == {"verklaren": "verklaard", "aansluiten": "aansluitend"}.get(
        variant, "onverklaard"
    )
    if variant == "verklaren":
        assert toets["redenen"] == [verklaring["reden"]]
    else:
        assert "kasbrugafwijking" not in run.aannames
    if variant == "achterhaald":
        assert kasbrugfeedback(env.vragen[2])["basis_j1"] == Decimal(1500000000)
        assert toets["verschil"] == Decimal(-720000000)
    rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
    assert str(fout) not in str(rapport)
    if variant in ("ontbreekt", "achterhaald"):
        assert str(verklaring["reden"]) not in str(rapport)
        assert "onverklaard" in rapport["company_page"]["cash_bridge"]["note"]
    assert env.dossier.analytics.herhaal(run.id) == ()


def test_herstel_kan_ontbrekende_rapportinvoer_aanvullen() -> None:
    env = Omgeving()
    data = invoer()
    cash = cast(Document, data["opening"]).pop("cash")
    aanvulling: Document = {"2025": {"leasebetalingen_buiten_cfo": True, "vindplaats": "p. 10"}}
    env.uitvoer = [
        data,
        wijzigingen(("opening.cash", cash), ("historische_kasbasis", aanvulling)),
    ]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == 2 and len(env.runs) == 1
    assert (
        cast(Document, env.runs[0].opgeloste_invoer["aanvullend"])["historische_kasbasis"]
        == aanvulling
    )


def ahold_replay() -> tuple[Omgeving, Document]:
    """Replay #4635: echte aannames en de daarbij gebruikte snapshotwaarden."""
    brondata = lees_document(
        (Path(__file__).parent / "fixtures/eerste-analyse-4635.json").read_text()
    )
    env = Omgeving()
    env.snapshot = replace(
        env.snapshot,
        values=TypeAdapter(tuple[SnapshotValue, ...]).validate_python(brondata["snapshotwaarden"]),
    )
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.store.profiel.return_value = TypeAdapter(Beslisprofiel).validate_python(brondata["profiel"])
    data = cast(Document, brondata["aannames"])
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            assert jaar["dividendvloer"] == 1000000000
            jaar["dividendvloer"] = {
                "waarde": jaar["dividendvloer"],
                "eenheid": "bedrag_per_aandeel",
            }
    return env, data


def test_replay_4635_met_dividend_en_bufferherstel_tot_rapport(tmp_path: Path) -> None:
    env, fout = ahold_replay()
    verbeterd = deepcopy(fout)
    for scenario in cast(list[Document], verbeterd["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": "1.20", "eenheid": "bedrag_per_aandeel"}
    buffer: Document = {
        "waarde": [3500000000, 3000000000, 2400000000, 1800000000, 1200000000, 600000000],
        "reden": "Analistenaanname: aflopende buffer bij de verwachte kasuitstroom.",
    }
    bufferherstel = wijzigingen(
        *(
            (f"scenarios[{cast(Document, s['waarde'])['rol']}].bufferpad", buffer)
            for s in cast(list[Document], verbeterd["scenarios"])
        )
    )
    env.uitvoer = [fout, dividendwijzigingen(verbeterd), bufferherstel]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == 3 and len(env.runs) == 2
    assert "totaaldividend=881000000000000000" in env.vragen[1]
    assert "buffertekort" in env.vragen[2]
    assert eigen(env.runs[0].aannames) == eerste_analyse._aannames(verbeterd, P.isoformat())
    run = env.runs[-1]
    assert env.opdracht.run_id == run.id
    zone = cast(Document, run.uitvoer["modelzone"])
    assert zone["status"] == "bruikbaar" and zone["waarde"] in ("KOPEN", "HOUDEN", "VERKOPEN")
    # Spec 32: voorbehouden staan in de opgeloste invoer, niet achter de modelzone.
    assert not zone["redenen"]
    assert env.dossier.analytics.herhaal(run.id) == ()
    rapport = replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None)
    rapport = replace(rapport, security=replace(rapport.security, name="Ahold replay #4635"))
    pdf = render(schema8(rapport))
    assert pdf.startswith(b"%PDF-")
    (tmp_path / "ahold-rapport.pdf").write_bytes(pdf)
    gewogen = cast(Document, run.uitvoer["gewogen"])
    print(f"Ahold replay: modelzone={zone['waarde']}, koopgrens={gewogen['koopgrens']}")


@pytest.mark.parametrize("eenheid", [None, "bedrag", "bedrag_per_aandeel"])
@pytest.mark.parametrize("herstel", [False, True])
def test_totaaldividend_wordt_geen_geslaagde_eerste_analyse(
    eenheid: str | None, herstel: bool
) -> None:
    env, geldig = grootbedrijf()
    fout = deepcopy(geldig)
    for scenario in cast(list[Document], fout["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            # De opgeslagen run had op alle paden een onbenoemd totaal in dit veld.
            jaar["dividendvloer"] = (
                1000000000 if eenheid is None else {"waarde": 1000000000, "eenheid": eenheid}
            )
    env.uitvoer = [fout, wijzigingen(), dividendwijzigingen(geldig)] if herstel else [fout]
    env.voer_uit()
    assert env.opdracht is not None
    assert len(env.vragen) == 3
    assert "bedrag_per_aandeel" in env.vragen[1] and "jaarultimo" in env.vragen[1]
    assert "jaren[5].dividendvloer" in env.vragen[1]
    if not herstel:
        assert env.opdracht.status == "mislukt"
        assert env.opdracht.reden is not None and "totaaldividend" in env.opdracht.reden
        assert env.runs == []
        return
    assert env.opdracht.status == "gereed" and len(env.runs) == 1
    for scenario in cast(list[Document], env.runs[0].uitvoer["scenarios"]):
        brug = cast(list[Document], scenario["jaren"])[0]
        assert brug["gewoon_dividend"] == Decimal(1057200000)  # 1.20 * 881 miljoen.
        assert brug["cash_fcfe"] == Decimal(1747127988)
        assert brug["extra_dividend"] == Decimal(736927988)
        assert cast(Document, brug["eind"])["cash"] == Decimal(3500000000)
        assert all(
            p["soort"] == "toereikend" for p in cast(list[Document], scenario["liquiditeit"])
        )
    assert (
        cast(Document, cast(Document, env.runs[0].uitvoer["gewogen"])["irr"])["waarde"] is not None
    )


@pytest.mark.parametrize("aandelen", ["10", "10000000"])
def test_dividendschaal_grens_volgt_opgeloste_snapshot(aandelen: str) -> None:
    env = Omgeving()
    # Dezelfde vloer is op tien aandelen toelaatbaar en op tien miljoen evident fout.
    env.snapshot = replace(
        env.snapshot,
        values=tuple(
            replace(v, value=Decimal(aandelen)) if v.concept == "aandelen_uitstaand" else v
            for v in env.snapshot.values
        ),
    )
    data = invoer()
    snapshot = snapshot_invoer(env.dossier, env.snapshot)
    scenarios = cast(list[Document], data["scenarios"])
    jaar = cast(list[Document], cast(Document, scenarios[2]["waarde"])["jaren"])[0]
    # Opening.omzet is een snapshotverwijzing, niet de ruwe aannamewaarde.
    cast(Document, data["opening"])["omzet"] = {"snapshot": "netto_omzet", "periode": "2025"}
    jaar["dividendvloer"] = {"waarde": "1000", "eenheid": "bedrag_per_aandeel"}
    aannames = eerste_analyse._aannames(data, P.isoformat())
    if aandelen == "10":
        # Exact 100 * omzet mag; een fractie erboven wordt geweigerd.
        eerste_analyse._dividendschaal(aannames, snapshot, PROFIEL)
        cast(list[Document], cast(Document, scenarios[2]["waarde"])["jaren"])[0][
            "dividendvloer"
        ] = {"waarde": "1000.01", "eenheid": "bedrag_per_aandeel"}
        aannames = eerste_analyse._aannames(data, P.isoformat())
    with pytest.raises(ValueError, match="Schaalreferentie"):
        eerste_analyse._dividendschaal(aannames, snapshot, PROFIEL)


def test_geldig_financieringstekort_blijft_zichtbaar() -> None:
    env, data = grootbedrijf()
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {
                "waarde": "7",
                "eenheid": "bedrag_per_aandeel",
                "reden": "Expliciet uitkeringsbeleid.",
            }
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.vragen) == len(env.runs) == 3
    assert "financieringstekort" in env.vragen[1]
    assert env.opdracht.run_id == env.runs[-1].id
    for scenario in cast(list[Document], env.runs[0].uitvoer["scenarios"]):
        brug = cast(list[Document], scenario["jaren"])[0]
        punt = cast(list[Document], scenario["liquiditeit"])[1]
        assert brug["gewoon_dividend"] == Decimal(6167000000)  # 7 * 881 miljoen.
        assert brug["cash_voor_sweep"] == Decimal(-872872012)
        assert punt["soort"] == "financieringstekort" and punt["tekort"] == Decimal(872872012)
    opgeslagen = cast(list[Document], env.runs[0].aannames["scenarios"])[0]
    jaar = cast(list[Document], cast(Document, opgeslagen["waarde"])["jaren"])[0]
    assert jaar["dividendvloer"] == {"waarde": "7", "reden": "Expliciet uitkeringsbeleid."}


def test_kern_vult_rapportinvoer_tot_in_het_rapport(monkeypatch: pytest.MonkeyPatch) -> None:
    """Spec 34: de agent laat dividend, kasbasis en alternatieven weg; AIMM vult ze uit het
    snapshot en het rapport noemt hun snapshotwaarden, niet het aannamebestand."""
    env, data = rapportproef(alleen_netto=False)
    tag = "R1 ifrs-full:PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities 2025"
    env.snapshot = replace(
        env.snapshot,
        values=tuple(
            replace(
                v,
                sources=tuple(
                    replace(s, source_path=tag, lease_outside_cfo=True) for s in v.sources
                ),
            )
            if v.concept == "leasebetalingen"
            else v
            for v in env.snapshot.values
        ),
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    for veld in ("uitkeringen", "historische_kasbasis", "alternatieven"):
        data.pop(veld)
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed", env.opdracht
    run = env.runs[-1]
    assert {"uitkeringen", "historische_kasbasis", "alternatieven"} <= set(run.aannames)
    kasbrug = cast(Document, run.uitvoer["kasbrugtoets"])
    assert (kasbrug["status"], kasbrug["boekjaar"]) == ("aansluitend", "2025")
    dividend = cast(Document, cast(Document, run.uitvoer["uitkeringsrendement"])["dividend"])
    assert dividend["status"] == "bruikbaar" and dividend["peildatum"] == "2026-03-01"
    rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
    bronnen = {rij["id"]: rij for rij in rapport["sources7"]}
    payout = rapport["cover"]["payout"]
    assert payout["source_refs"]
    # De beurswaarde (P0 maal aandelen) blijft haar eigen regel; het dividend is een
    # snapshotwaarde.
    assert {bronnen[n]["kind"] for n in payout["source_refs"]} == {"snapshot", "berekening"}
    assert any(bronnen[n]["kind"] == "snapshot" for n in payout["source_refs"])
    definitie = rapport["company_page"]["cash_bridge"]["definition"]
    nummers = [int(n) for n in re.findall(r"\[(\d+)\]", definitie)]
    assert nummers and all(bronnen[n]["kind"] == "snapshot" for n in nummers)
    assert INDEXLABEL in str(rapport)
    analist = " ".join(str(r["title"]) for r in bronnen.values() if r["kind"] == "analist")
    assert not any(w in analist for w in ("betaald_dividend", "leasebetalingen", "index"))

    # P. 1 toont het dividendrendement op twee decimalen: bij Ahold € 1,070 mrd / 881 mln
    # aandelen / € 35,99 = 3,37%, niet 3,4%. P. 5 toont de indexrij met 'beperkt
    # vergelijkbaar', route, bronnen en peildatum, zonder afkapping.
    rapport["cover"]["payout"]["dividend"] = 1070000000 / 881000000 / 35.99
    getekend: list[str] = []
    passen = canvas.fit_paragraph

    def opnemen(paragraaf: Any, *a: Any, **k: Any) -> tuple[Any, float]:
        uitkomst = passen(paragraaf, *a, **k)
        getekend.append(uitkomst[0].getPlainText())
        return uitkomst

    omslag: list[str] = []
    omslagtekst = Pen.text

    def omslag_opnemen(self: Pen, content: Any, *a: Any, **k: Any) -> float:
        omslag.append(str(content))
        return omslagtekst(self, content, *a, **k)

    monkeypatch.setattr(canvas, "fit_paragraph", opnemen)
    monkeypatch.setattr(Pen, "text", omslag_opnemen)
    render(rapport)
    monkeypatch.undo()
    assert any("dividendrendement +3,37%" in t for t in omslag), omslag
    index = next(t for t in getekend if INDEXLABEL in t)
    assert "impliciet indexrendement [" in index and "peildatum 10 mrt 2026" in index
    assert any(t.startswith("beperkt vergelijkbaar [") for t in getekend)
    assert not any("…" in t for t in getekend if "beperkt" in t or "peildatum" in t)


type Antwoord = Callable[[Document], Document]


def _herzien(env: Omgeving, vertrekpunt: Run, eerste: Antwoord, *herstel: Document) -> None:
    """Herzie `vertrekpunt`: de eerste beurt maakt van het vertrekpunt uit de vraag haar
    aannamebestand, elke herstelbeurt levert de volgende gerichte wijzigingen."""
    beurten = iter(herstel)

    def lees(schema: dict[str, object], vraag: str) -> HeadlessReading:
        env.vragen.append(vraag)
        if "aannames_json" not in cast(Document, schema["properties"]):
            return HeadlessReading(next(beurten), "test-cli", "testmodel")
        vertrek = cast(Document, lees_document(vraag.rsplit("\n", 1)[1])["vertrekpunt"])
        return HeadlessReading({"aannames_json": json_tekst(eerste(vertrek))}, "test-cli", "x")

    env.schrijver.read_json.side_effect = lees
    env.vragen.clear()
    env.dossier.opdrachten.start.reset_mock()
    opdracht, _ = eerste_analyse.start_met_peildatum(
        env.open, env.effect, "codex", vertrekpunt_id=vertrekpunt.id
    )
    assert opdracht.run_id is None
    eerste_analyse.uitvoer(env.open, opdracht, env.schrijver, vertrekpunt.id)


def _jaar(data: Document, rol: str) -> Document:
    scenario = next(
        cast(Document, s["waarde"])
        for s in cast(list[Document], data["scenarios"])
        if cast(Document, s["waarde"])["rol"] == rol
    )
    return cast(list[Document], scenario["jaren"])[0]


def _geen_wijziging(env: Omgeving, vertrekpunt: Run, runs: int) -> None:
    # Resultaat 3: geen nieuwe run en geen advies.
    env.dossier.opdrachten.start.assert_not_called()
    assert env.opdracht is not None
    assert (env.opdracht.status, env.opdracht.reden) == ("gereed", GEEN_WIJZIGING)
    assert env.opdracht.run_id == vertrekpunt.id and len(env.runs) == runs


def test_profiel_blijft_gelijk_tijdens_beurt_en_herziening() -> None:
    env = Omgeving()
    origineel = env.store.profiel.return_value

    def wijzig_profiel(schema: dict[str, object], vraag: str) -> HeadlessReading:
        env.store.profiel.return_value = replace(origineel, q=Decimal(".35"))
        return env.beurt(schema, vraag)

    env.schrijver.read_json.side_effect = wijzig_profiel
    env.voer_uit()
    (run,) = env.runs
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    assert waarden["q"] == origineel.q
    controle = Omgeving()
    controle.voer_uit()
    (verwacht,) = controle.runs
    assert run.uitvoer == verwacht.uitvoer
    assert run.invoerhash == verwacht.invoerhash
    _herzien(env, run, lambda invoer: invoer)
    vraag = json.loads(env.vragen[0].rsplit("\n", 1)[1])
    assert Decimal(vraag["beslisprofiel"]["q"]) == origineel.q
    _geen_wijziging(env, run, 1)
    env.store.profiel.assert_called_once_with()


def test_herziening_van_een_vertrekpunt_met_kansen_van_de_eigenaar() -> None:
    """R1-F1: kansen via Nieuwe analyse dragen `bron: eigenaar`; letterlijk overgenomen is dat
    'Geen aanname gewijzigd', niet mislukt."""
    env = Omgeving()
    env.voer_uit()
    (ouder,) = env.runs
    kansen = {"negatief": Decimal("0.1"), "bescheiden tegenvaller": Decimal("0.2")}
    kansen |= {"basis": Decimal("0.4"), "positief": Decimal("0.3")}
    invoer_ = snapshot_invoer(env.dossier, env.snapshot)
    vertrekpunt = env.dossier.analytics.nieuwe_analyse(
        env.effect, invoer_, ouder, kansen=kansen, reden="Eigen weging na het jaarverslag."
    ).run
    assert "eigenaar" in json_tekst(vertrekpunt.aannames)
    _herzien(env, vertrekpunt, lambda vertrek: vertrek)
    assert len(env.vragen) == 1
    _geen_wijziging(env, vertrekpunt, 2)


def test_herziening_weigert_een_andere_waarde_met_de_oude_reden() -> None:
    """R1-F2: een hogere marge met de reden van het vertrekpunt noemt geen feit; de herstelbeurt
    neemt de waarde van het vertrekpunt weer over."""
    env = Omgeving()
    env.voer_uit()
    (vertrekpunt,) = env.runs
    oud = deepcopy(_jaar(invoer(), "basis")["ebitmarge"])

    def hoger(vertrek: Document) -> Document:
        marge = cast(Document, _jaar(vertrek, "basis")["ebitmarge"])
        marge["waarde"] = str(Decimal(str(marge["waarde"])) + Decimal("0.01"))
        return vertrek

    _herzien(env, vertrekpunt, hoger, wijzigingen(("scenarios[basis].jaren[1].ebitmarge", oud)))
    assert len(env.vragen) == 2
    assert (
        "Gewijzigde waarde met de reden van het vertrekpunt: scenarios[basis].jaren[1].ebitmarge"
        in env.vragen[1]
    )
    _geen_wijziging(env, vertrekpunt, 1)


def test_herziening_bewaart_geen_tussenrun() -> None:
    """R1-F3: een geblokkeerde eerste poging die in herstel terugkeert naar het vertrekpunt laat
    geen analyse achter; de getoonde analyse blijft de nieuwste."""
    env = Omgeving()
    env.voer_uit()
    (vertrekpunt,) = env.runs
    rol = cast(Document, cast(list[Document], invoer()["scenarios"])[0]["waarde"])["rol"]

    def geblokkeerd(vertrek: Document) -> Document:
        scenario = cast(Document, cast(list[Document], vertrek["scenarios"])[0]["waarde"])
        scenario["bufferpad"] = {"waarde": [1000] * 6, "reden": "Q3 2026, p. 9: hogere buffer."}
        return vertrek

    _herzien(env, vertrekpunt, geblokkeerd, wijzigingen((f"scenarios[{rol}].bufferpad", [0] * 6)))
    assert len(env.vragen) == 2 and "Modelzone niet bruikbaar" in env.vragen[1]
    _geen_wijziging(env, vertrekpunt, 1)


def test_herziening_bewaart_de_kasbasis_uit_het_eigen_snapshot() -> None:
    """R1-F1: een herziening op hetzelfde snapshot slaat de kasbasis die AIMM daar nu uit de
    standaard afleidt op als snapshotinvoer, zonder reden van de agent."""
    env, data = rapportproef(alleen_netto=False)
    data.pop("historische_kasbasis")
    env.uitvoer = [data]
    env.voer_uit()
    (vertrekpunt,) = env.runs
    assert "historische_kasbasis" not in vertrekpunt.aannames
    cfo = "R1 ifrs-full:CashFlowsFromUsedInOperatingActivities 2025"
    env.snapshot = replace(
        env.snapshot,
        values=tuple(
            replace(
                v,
                sources=tuple(
                    replace(s, source="esef", source_path=cfo, lease_outside_cfo=True)
                    for s in v.sources
                ),
            )
            if v.concept == "operationele_kasstroom" and v.period is not None
            else v
            for v in env.snapshot.values
        ),
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    _herzien(env, vertrekpunt, lambda vertrek: vertrek)
    assert env.opdracht is not None and env.opdracht.status == "gereed", env.opdracht
    basis = cast(Document, env.runs[-1].aannames["historische_kasbasis"])["2025"]
    assert "IFRS 16.50(a)" in str(cast(Document, basis)["vindplaats"])


def _kasbrugvertrekpunt() -> tuple[Omgeving, Run]:
    env, data = rapportproef(alleen_netto=True)
    env.uitvoer = rapportantwoorden(data)
    env.voer_uit()
    (vertrekpunt,) = [r for r in env.runs if "kasbrugafwijking" in r.aannames]
    assert env.opdracht is not None and env.opdracht.run_id == vertrekpunt.id
    return env, vertrekpunt


def test_herziening_houdt_de_bevestigde_kasbrugverklaring_van_het_vertrekpunt() -> None:
    """R1-F4: op dezelfde berekening blijft de bevestigde verklaring staan. Laat de herziening
    haar vallen, dan vraagt een herstel haar terug; letterlijk is dat dezelfde invoer."""
    env, vertrekpunt = _kasbrugvertrekpunt()
    runs = len(env.runs)
    _herzien(env, vertrekpunt, lambda vertrek: vertrek)
    _geen_wijziging(env, vertrekpunt, runs)

    verklaring = vertrekpunt.aannames["kasbrugafwijking"]

    def zonder(vertrek: Document) -> Document:
        vertrek.pop("kasbrugafwijking")
        return vertrek

    _herzien(env, vertrekpunt, zonder, wijzigingen(("kasbrugafwijking", verklaring)))
    assert "neem de verklaring van het vertrekpunt letterlijk over" in env.vragen[1]
    _geen_wijziging(env, vertrekpunt, runs)


def test_herziening_verklaart_een_gewijzigde_kasbrugberekening_opnieuw() -> None:
    """R1-F4: een gewijzigde J1-aanname verandert de kasbrug; de oude verklaring telt dan niet
    en een nieuwe reden geldt pas na de nieuwe berekening."""
    env, vertrekpunt = _kasbrugvertrekpunt()
    feit = "Q3 2026, p. 4: brutomarge 0,4 procentpunt hoger door lagere inkoopprijzen."
    nieuw: Document = {
        "waarde": True,
        "reden": "Kasbrug op de hogere marge: Q3 2026, p. 4 en p. 12.",
    }

    def marge(vertrek: Document) -> Document:
        jaar = _jaar(vertrek, "basis")
        oud = jaar["ebitmarge"]
        waarde = oud["waarde"] if isinstance(oud, dict) else oud
        jaar["ebitmarge"] = {"waarde": str(Decimal(str(waarde)) + Decimal("0.004")), "reden": feit}
        return vertrek

    _herzien(env, vertrekpunt, marge, wijzigingen(("kasbrugafwijking", nieuw)))
    assert "Kasbrugberekening gewijzigd ten opzichte van het vertrekpunt" in env.vragen[1]
    assert env.opdracht is not None and env.opdracht.status == "gereed", env.opdracht
    run = env.runs[-1]
    assert run.id == env.opdracht.run_id and run.ouder_id == vertrekpunt.id
    assert run.aannames["kasbrugafwijking"] == nieuw
    assert cast(Document, run.uitvoer["kasbrugtoets"])["redenen"] in ([nieuw["reden"]], [])


@pytest.mark.parametrize(
    "geval", ["verouderd", "uitgelijnd", "ontbrekend", "aanname", "zonder_bron", "werkkapitaal"]
)
def test_gereedheid_van_snapshot_tot_advies_en_rapport(geval: str) -> None:
    env = Omgeving()
    jaar = next(v.period for v in env.snapshot.values if v.concept == "netto_omzet")
    opening = date(2026, 6, 30)
    nieuwste = date(2026, 9, 30) if geval == "verouderd" else date(2026, 7, 3)
    standen = tuple(
        SnapshotValue(
            k,
            None,
            P,
            Decimal(10),
            "bedrag",
            "EUR",
            "bevestigd",
            (SnapshotSource("sec", "Q2", k, Decimal(10), opening),),
            False,
        )
        for k in (
            "liquide_middelen",
            "bruto_schuld_totaal",
            "voorraden",
            "handelsvorderingen",
            "schulden_aan_leveranciers",
        )
    )
    gat = geval in ("ontbrekend", "aanname", "zonder_bron")
    rij = CombinationResult("capex_totaal", "V", "ontbrekend", jaar, None, None)
    env.snapshot = replace(
        env.snapshot,
        values=tuple(
            replace(
                v,
                sources=(
                    SnapshotSource(
                        "document", "proef", "Jaarverslag p. 12", v.value, quote="Investeringen 5"
                    ),
                ),
            )
            if v.concept == "netto_omzet" and gat
            else v
            for v in env.snapshot.values
        )
        + standen,
        completeness=replace(
            env.snapshot.completeness, combinations=(rij,) if gat else (), latest_quarter=nieuwste
        ),
    )
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    if geval == "werkkapitaal":
        cast(Document, env.uitvoer[0]["opening"])["werkkapitaal"] = {
            "waarde": -123,
            "reden": "Seizoenscorrectie",
        }
    if geval in ("aanname", "zonder_bron"):
        doel = snapshot_invoer(env.dossier, env.snapshot).tekorten["capex_totaal"]
        periode = doel["periode"]
        kolom = str(periode["label"]) if isinstance(periode, dict) else str(doel["datum"])
        env.uitvoer[0]["ontbrekende_invoer"] = {
            "capex_totaal": {
                "waarde": 5,
                "reden": "Investeringen volgens kasstroom",
                "bron": "Jaarverslag p. 12" if geval == "aanname" else "",
                "bewijs": celbewijs(
                    env,
                    f"{kolom}\nInvesteringen  5\nEUR",
                    label="Investeringen",
                    column=kolom,
                    shown="5",
                ),
            }
        }
    advies = env.voer_uit()
    assert env.opdracht and env.opdracht.status == "gereed", env.opdracht
    run = env.runs[-1]
    context = json.loads(env.vragen[0].rsplit("\n", 1)[1])
    assert ("capex_totaal" in context["gevraagde_invoer"]) == gat
    assert (context["gereedheid"].get("opening") == "verouderd") == (geval == "verouderd")
    assert len(cast(list[Json], run.uitvoer["scenarios"])) == 4
    waardering = cast(Document, run.uitvoer["waardering"])
    assert cast(Document, waardering["gewogen_v0"])["met_aanname"] is True
    historie = cast(Document, run.uitvoer["historie"])
    assert cast(Document, cast(Document, historie["op_h"])["ev_ebitda"])["met_aanname"] is True
    rapport = schema8(replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None))
    assert rapport["business_page"]["price_quality_data"]["tiles"][0]["label"] == "KOERS P0 · F"
    assert "V0 met aannames" in rapport["confidence_page"]["valuation_view"]["tiles"][0]["sub"]
    assert render(rapport).startswith(b"%PDF-")
    if geval in ("aanname", "uitgelijnd"):
        assert advies and run.geen_oordeel is None
        if geval == "aanname":
            assert any(
                n["soort"] == "aanname"
                and "Investeringen volgens kasstroom" in n["title"]
                and "Jaarverslag p. 12" in n["title"]
                for n in rapport["sources7"]
            )
    else:
        assert not advies and rapport["advice"] == "GEEN OORDEEL"
        reden = {
            "verouderd": "verouderd",
            "werkkapitaal": "opening.werkkapitaal mist een bron",
        }.get(geval, "capex_totaal")
        assert reden in rapport["cover"]["advice"]["status"]
        env.dossier.opdrachten.start.assert_not_called()
