"""Echte analysevalidatie achter de testprovider, inclusief herstel en transactiegrens."""

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from pydantic import TypeAdapter
from rapport_fixture import rapportinvoer
from test_marktinvoer import PROFIEL, aannames
from test_marktinvoer import snapshot as markt_snapshot

from aimm.analytics.run_contracts import Beslisprofiel, Document, Json, Run, RunMade
from aimm.analytics.runs import Runs, RunStore, json_tekst, lees_document
from aimm.application import eerste_analyse
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdracht
from aimm.application.rapport_schema import schema8
from aimm.application.use_cases import Dossier, snapshot_invoer
from aimm.evidence.api import Evidence
from aimm.evidence.contracts import (
    CompletenessResult,
    DocumentPassage,
    HeadlessReading,
    ReportingPeriod,
    Snapshot,
    SnapshotSource,
    SnapshotValue,
)
from aimm.report import render

P = date(2026, 11, 28)
DRAGENDE_REDEN = (
    "Dragende aanname: stabiele EBIT-marge door kostenbeheersing; "
    "Proefrapport, passage 1: stabiele kasstromen."
)


def invoer() -> Document:
    data = aannames()
    for key in ("markt", "q", "houdgrens", "verliesbudget", "concentratiegrens"):
        data.pop(key, None)
    data["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    cast(Document, data["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": P.isoformat(),
    }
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
            waarde = replace(waarde, unit="bedrag_per_aandeel")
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
        self.doc = uuid4()
        self.runs: list[Run] = []
        self.opdracht: EersteAnalyseOpdracht | None = None
        self.actief = False
        self.dossier = MagicMock(spec=Dossier)
        self.dossier.securities.get_security.return_value = MagicMock(
            id=self.effect, company_id=self.snapshot.company_id
        )
        self.dossier.evidence.snapshots.return_value = (self.snapshot,)
        self.dossier.evidence.snapshot.return_value = self.snapshot
        self.dossier.evidence.missing_snapshot_market_concepts.side_effect = lambda snapshot: (
            Evidence(MagicMock(), MagicMock()).missing_snapshot_market_concepts(snapshot)
        )
        self.dossier.evidence.snapshot_year_end_closes.return_value = {}
        self.dossier.evidence.aanbevelingspassages.return_value = (
            (DocumentPassage(self.doc, 1, "Proefrapport: stabiele kasstromen."), uuid4()),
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
    # De bestaande analysevalidatie levert beide ontbrekende openingsvelden terug.
    del cast(Document, ongeldig["opening"])["cash"]
    del cast(Document, ongeldig["opening"])["omzet"]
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
    assert run.aannames == verwacht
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
    assert (
        "scenarios[basis].jaren[1].payout moet tussen 0 en 1 liggen"
        in env.vragen[2].rsplit("Alle weigeringen van deze poging:\n", 1)[1]
    )
    assert all(
        "alleen wijzigingen_json" in v.rsplit("Alle weigeringen van deze poging:\n", 1)[1]
        for v in env.vragen[1:]
    )
    assert [call.args[0]["required"] for call in env.schrijver.read_json.call_args_list] == [
        ["aannames_json"],
        ["wijzigingen_json"],
        ["wijzigingen_json"],
    ]
    if laatste_payout == "ongeldig":
        assert env.opdracht.status == "mislukt"
        assert env.opdracht.reden == "scenarios[basis].jaren[1].payout vereist een eindig getal"
        assert env.runs == []
        return
    assert env.opdracht.status == "gereed" and len(env.runs) == 1
    verwacht = eerste_analyse._aannames(geldig, P.isoformat())
    assert env.runs[0].aannames == verwacht  # Alle overige jaarwaarden en bronredenen behouden.
    assert env.dossier.analytics.herhaal(env.runs[0].id) == ()


def test_decimale_h_behoudt_oorspronkelijke_validatiereden_zonder_run() -> None:
    env = Omgeving()
    data = invoer()
    data["h"] = Decimal("5.0")
    env.uitvoer = [{"aannames_json": json_tekst(data, behoud_schaal=True)}]
    env.voer_uit()
    reden = "h heeft een ongeldige waarde: Decimal('5.0')"
    assert len(env.vragen) == 3
    assert reden in env.vragen[1]  # Al de eerste beurt weigert het oorspronkelijke getaltype.
    assert env.opdracht is not None and env.opdracht.status == "mislukt"
    assert env.opdracht.reden == reden
    assert env.runs == []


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
    assert "alleen wijzigingen_json" in env.vragen[1]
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
    assert env.runs[0].aannames == eerste_analyse._aannames(geldig, P.isoformat())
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
    assert env.runs[0].aannames == verwacht
    # De providerinvoer en haar eenheden zijn ook na validatie niet gemuteerd.
    assert jaren == eerste_vier and len(jaren) == 4
    assert env.dossier.analytics.herhaal(env.runs[0].id) == ()


def test_onbekend_pad_verwerpt_ook_eerdere_wijzigingen_in_de_lijst() -> None:
    env = Omgeving()
    data = invoer()
    opening = cast(Document, data["opening"])
    omzet = opening.pop("omzet")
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
    herstel = env.vragen[1].rsplit("Alle weigeringen van deze poging:\n", 1)[1]
    assert "volledige verbeterde aannamebestand" in herstel
    assert "alleen wijzigingen_json" not in herstel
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


def test_nieuwste_snapshot_en_geen_actualiteitspoort() -> None:
    env = Omgeving()
    ouder = replace(
        env.snapshot, id=uuid4(), recorded_at=env.snapshot.recorded_at - timedelta(days=1)
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot, ouder)
    assert eerste_analyse.stand(env.open, env.effect).snapshot_id == env.snapshot.id
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.snapshot_id == env.snapshot.id
    prompt = env.vragen[0]
    assert (
        str(env.doc) in prompt and "proefrapport.txt" in prompt and "stabiele kasstromen" in prompt
    )
    assert '"aannamevorm"' in prompt and '"beslisprofiel"' in prompt
    env.dossier.evidence.document_actualiteit.assert_not_called()
    with pytest.raises(ValueError, match="al een analyse"):
        eerste_analyse.start(env.open, env.effect, "codex")


def test_zonder_passages_en_opnieuw_na_mislukking() -> None:
    env = Omgeving()
    env.dossier.evidence.aanbevelingspassages.return_value = ()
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
    context = lees_document(env.vragen[0].split("\n", 1)[1])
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
        "bruto_schuld": {"waarde": 18403000000, "reden": "Proefbalans."},
        "cash": {"waarde": 3547000000, "reden": "Proefbalans."},
        "werkkapitaal": {"waarde": -1457000000, "reden": "Proefbalans."},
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
    assert env.runs[0].aannames == eerste_analyse._aannames(verbeterd, P.isoformat())
    run = env.runs[-1]
    assert env.opdracht.run_id == run.id
    zone = cast(Document, run.uitvoer["modelzone"])
    assert zone["status"] == "bruikbaar" and zone["waarde"] in ("KOPEN", "HOUDEN", "VERKOPEN")
    assert zone["redenen"] == verbeterd["beslissende_lacunes"]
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
