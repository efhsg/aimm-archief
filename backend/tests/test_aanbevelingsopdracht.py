"""Adviescontract, laatste schrijver en transactiegrens van de headless opdracht."""

import copy
import json
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Literal
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from pydantic import TypeAdapter
from rapport_fixture import rapportinvoer

from aimm.application import aanbevelingsopdracht
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.aanbeveling_validatie import geldigheid
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.prompts import prompt
from aimm.equity_intelligence.api import EquityIntelligence
from aimm.equity_intelligence.contracts import AanbevelingInput, InvalidOnderbouwingError
from aimm.evidence.contracts import (
    AnalysisContext,
    Citation,
    DocumentActualiteit,
    DocumentPassage,
    HeadlessReading,
    SnapshotPassage,
)

DOC = uuid4()
REV = uuid4()
CITAAT = "de omzet groeit met 4%"
PASSAGE = DocumentPassage(DOC, 1, f"2026-Q3: {CITAAT}. Niet geciteerde rest.")
ACTUEEL = DocumentActualiteit("actueel", document_id=DOC)


def advies_json() -> dict[str, Any]:
    bron = {"document_id": str(DOC), "positie": 1}
    deel = {"tekst": "Stabiel: omzetgroei houdt aan.", "bronnen": [bron]}
    return {
        "uitkomst": "HOUDEN",
        "these": "Groei ondersteunt de positie.",
        "dragende_aannames": [
            {
                "aanname": "Groei houdt aan",
                "anker": "4% omzetgroei Q3 2026",
                "bereik": "2 tot 5% in 2027",
                "tegenbewijs": "Krimp",
                "omslagvoorwaarde": "Groei onder 2%",
                "bronnen": [bron],
            }
        ],
        "tegenbewijs": "Omzetkrimp",
        "auteur": "Genegeerde auteur",
        "onderbouwing": {
            "kwaliteitsoordeel": copy.deepcopy(deel),
            "kans": copy.deepcopy(deel),
            "risico": copy.deepcopy(deel),
            "afwijking": copy.deepcopy(deel),
            "volgmoment": {
                **copy.deepcopy(deel),
                "datum": "2027-02-01",
                "drempel": {"begrip": "omzetgroei", "periode": "2027-Q1", "waarde": "2"},
            },
        },
    }


def _advies(raw: dict[str, Any] | None = None) -> AanbevelingInput:
    return TypeAdapter(AanbevelingInput).validate_python(raw or advies_json())


def test_geldig_advies_en_kopen_alleen_met_q() -> None:
    run = rapportinvoer().run
    assert geldigheid(run, _advies())
    assert geldigheid(run, replace(_advies(), uitkomst="KOPEN"))
    slecht = replace(run, uitvoer={**run.uitvoer, "q_toets": {"status": "q niet gehaald"}})
    with pytest.raises(ValueError, match="KOPEN vereist q gehaald"):
        geldigheid(slecht, replace(_advies(), uitkomst="KOPEN"))


@pytest.mark.parametrize(
    "verandering,reden",
    [
        (lambda a: a["onderbouwing"]["kans"].update(bronnen=[]), "minstens één bron"),
        (lambda a: a["dragende_aannames"][0].update(bronnen=[]), "Elke aanname"),
    ],
)
def test_weigeringen(verandering: Any, reden: str) -> None:
    raw = advies_json()
    verandering(raw)
    with pytest.raises(ValueError, match=reden):
        geldigheid(rapportinvoer().run, _advies(raw))


class Omgeving:
    def __init__(self) -> None:
        self.run = rapportinvoer().run
        self.dossier = MagicMock()
        self.dossier.analytics.toon.return_value = self.run
        self.dossier.evidence.snapshot.return_value.analysis = AnalysisContext(
            self.run.effect_id, ACTUEEL, {}
        )
        self.dossier.evidence.snapshot_passages.return_value = (
            SnapshotPassage(PASSAGE, REV, (CITAAT,)),
        )
        self.dossier.evidence.snapshot.return_value.model_scope_reason = None
        self.dossier.evidence.cite.return_value = Citation(
            uuid4(), DOC, 1, REV, "passage 1", PASSAGE.text, datetime.now(UTC)
        )
        self.opdracht: Aanbevelingsopdracht | None = None
        self.dossier.opdrachten.start.side_effect = self.bewaar
        self.dossier.opdrachten.bewaar.side_effect = self.bewaar
        self.dossier.opdrachten.laatste.side_effect = lambda *a, **k: self.opdracht
        self.actief = False
        self.schrijver = MagicMock(provider="codex")
        self.schrijver.read_json.side_effect = self.beurt

    def bewaar(self, opdracht: Aanbevelingsopdracht) -> None:
        self.opdracht = opdracht

    @contextmanager
    def open(self) -> Any:
        assert not self.actief
        self.actief = True
        try:
            yield self.dossier
        finally:
            self.actief = False

    def beurt(self, schema: Any, vraag: str) -> HeadlessReading:
        assert not self.actief
        for gelezen in self.dossier.evidence.snapshot_passages.return_value:
            assert str(gelezen.passage.document_id) in vraag
            assert all(citaat in vraag for citaat in gelezen.quotes)
        assert "Niet geciteerde rest" not in vraag
        return HeadlessReading(advies_json(), "0.169.0", "testmodel")

    def start(self) -> Aanbevelingsopdracht:
        return aanbevelingsopdracht.start(self.open, self.run.effect_id, self.run.id, "codex")

    def uitvoer(self, opdracht: Aanbevelingsopdracht | None = None) -> None:
        aanbevelingsopdracht.uitvoer(self.open, opdracht or self.start(), self.schrijver)


def test_verouderde_opening_blokkeert_handmatig_advies_en_opdracht() -> None:
    env = Omgeving()
    env.dossier.analytics.toon.return_value = replace(
        env.run,
        opgeloste_invoer={
            **env.run.opgeloste_invoer,
            "geen_oordeel": "Geen oordeel. Opening verouderd",
        },
    )
    with pytest.raises(ValueError, match="Opening verouderd"):
        env.start()
    with pytest.raises(ValueError, match="Opening verouderd"):
        aanbeveling_vastleggen(env.open, env.run.id, _advies())
    env.dossier.opdrachten.start.assert_not_called()
    env.dossier.evidence.cite.assert_not_called()


def test_geslaagde_provider_auteur_citaten_en_status() -> None:
    env = Omgeving()
    with patch.object(aanbevelingsopdracht._logger, "info") as log:
        env.uitvoer()
    # De acceptatieproef leest het werkelijk meegegeven aantal uit deze logregel.
    log.assert_called_once_with("Aanbeveling run %s: %d snapshotpassages meegegeven", env.run.id, 1)
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    args = env.dossier.equity_intelligence.recommend.call_args.args
    assert args[1].auteur == f"AIMM · codex testmodel · {date.today()}"
    assert args[4][0].bronnen[0].citaat_id == env.dossier.evidence.cite.return_value.id
    assert env.opdracht.cli_versie == "0.169.0" and env.opdracht.model == "testmodel"
    env.schrijver.read_json.assert_called_once()


@pytest.mark.parametrize("reden", [None, "Verzekeraar (GICS Insurance): buiten de modelvorm."])
def test_adviesbeurt_krijgt_de_beperking_uit_het_snapshot(reden: str | None) -> None:
    env = Omgeving()
    env.dossier.evidence.snapshot.return_value.model_scope_reason = reden
    env.uitvoer()
    vraag = env.schrijver.read_json.call_args.args[1]
    assert ('"B": ' in vraag) is (reden is not None)
    assert reden is None or f'"B": "{reden}"' in vraag


def test_schrijver_ontvangt_verkoop_en_eindmultiple_met_vergelijkbare_band_per_rol() -> None:
    env = Omgeving()
    uitvoer: Any = copy.deepcopy(env.run.uitvoer)
    band = {"laag": Decimal("23.9"), "hoog": Decimal("37.8"), "jaren": ["2024", "2025"]}
    uitvoer["historie"]["ev_band"] = band
    uitvoer["p_fcfe_toets"]["multiple"] = Decimal("16.5")
    aannames: dict[str, tuple[dict[str, Decimal | str], Decimal | None]] = {
        "negatief": ({"ev_ebitda": Decimal(23)}, Decimal("8.3")),
        "bescheiden tegenvaller": ({"p_fcfe": "zonder herwaardering"}, Decimal("12.1")),
        "basis": ({"ev_ebitda": Decimal(27)}, Decimal("9.659")),
        "positief": ({"bedrag_per_aandeel": Decimal(140)}, None),
    }
    for scenario in uitvoer["scenarios"]:
        aanname, einde = aannames[scenario["rol"]]
        scenario["verkoopaanname"] = {"naam": "Proef", **aanname}
        if einde is not None:
            scenario["eindmultiple"] = {"waarde": einde, "status": "bruikbaar", "redenen": []}
    env.run = replace(env.run, uitvoer=uitvoer)
    env.dossier.analytics.toon.return_value = env.run

    env.uitvoer()

    assert env.opdracht is not None and env.opdracht.status == "gereed"
    instructie, gegevens = env.schrijver.read_json.call_args.args[1].rsplit("\n", 1)
    assert instructie == prompt("advies").tekst
    ontvangen = {s["rol"]: s for s in json.loads(gegevens)["M"]["scenarios"]}
    assert ontvangen.keys() == aannames.keys()
    waarden = {
        "negatief": ("23", "8.3", "EV/EBITDA", "bruikbaar"),
        "bescheiden tegenvaller": ("16.5", "12.1", "P/FCFE", "onbeschikbaar"),
        "basis": ("27", "9.659", "EV/EBITDA", "bruikbaar"),
        "positief": (None, None, "multiple", "niet van toepassing"),
    }
    for rol, (verkoop, verwacht_einde, eenheid, bandstatus) in waarden.items():
        scenario = ontvangen[rol]
        assert scenario["verkoopmultiple"]["waarde"] == verkoop
        assert scenario["verkoopmultiple"]["eenheid"] == eenheid
        assert scenario["eindmultiple"]["waarde"] == verwacht_einde
        assert scenario["eindmultiple"]["eenheid"] == eenheid
        assert scenario["historische_band"]["status"] == bandstatus
        if bandstatus == "bruikbaar":
            assert scenario["historische_band"] == {
                "laag": "23.9",
                "hoog": "37.8",
                "jaren": ["2024", "2025"],
                "status": "bruikbaar",
                "eenheid": eenheid,
            }
        else:
            assert (
                "laag" not in scenario["historische_band"]
                and scenario["historische_band"]["redenen"]
            )
    assert ontvangen["positief"]["eindmultiple"]["status"] == "niet van toepassing"


def test_modelwitruimte_wordt_genormaliseerd_vastgelegd() -> None:
    env = Omgeving()
    opslag = MagicMock()
    env.dossier.equity_intelligence = EquityIntelligence(opslag)
    raw = advies_json()
    raw["auteur"] = " "
    raw["these"] = "  Groei\n ondersteunt\tde positie.  "
    raw["dragende_aannames"][0]["anker"] = "4% omzetgroei\r\nQ3 2026"
    raw["onderbouwing"]["kans"]["tekst"] = "Stabiel:\t omzetgroei houdt aan."
    env.schrijver.read_json.side_effect = None
    env.schrijver.read_json.return_value = HeadlessReading(raw, model="testmodel")

    env.uitvoer()

    assert env.opdracht is not None and env.opdracht.status == "gereed"
    opslag.add_recommendation.assert_called_once()
    advies = opslag.add_recommendation.call_args.args[1]
    assert advies.auteur == f"AIMM · codex testmodel · {date.today()}"
    assert advies.these == "Groei ondersteunt de positie."
    assert advies.dragende_aannames[0].anker == "4% omzetgroei Q3 2026"
    assert next(deel.tekst for deel in advies.onderbouwing if deel.veld == "kans") == (
        "Stabiel: omzetgroei houdt aan."
    )


@pytest.mark.parametrize(
    "tekst,reden",
    [
        ("x" * 2_001, "langer dan 2.000 tekens"),
        ("\n \t", "tekst is leeg"),
        ("\x1cOmzetkrimp", "bevat een stuurteken"),
    ],
)
def test_modeltekstweigering_noemt_veld_en_regel(tekst: str, reden: str) -> None:
    env = Omgeving()
    raw = advies_json()
    raw["dragende_aannames"][0]["tegenbewijs"] = tekst
    env.schrijver.read_json.side_effect = None
    env.schrijver.read_json.return_value = HeadlessReading(raw)

    env.uitvoer()

    assert env.opdracht is not None and env.opdracht.status == "mislukt"
    assert env.opdracht.reden == f"dragende_aannames[0].tegenbewijs: {reden}"
    env.dossier.equity_intelligence.recommend.assert_not_called()


@pytest.mark.parametrize(
    "kasbegrip,bronbegrip,koersvaluta,gerealiseerde_valuta,modelvaluta",
    [
        ("vrije_kasstroom_onderneming", "vrije_kasstroom_onderneming", "EUR", "EUR", "EUR"),
        ("vrije_kasstroom_onderneming", "vrije_kasstroom_ahold", "EUR", "EUR", "EUR"),
        ("vrije_kasstroom_ahold", "vrije_kasstroom_ahold", "EUR", "EUR", "EUR"),
        ("vrije_kasstroom_onderneming", "vrije_kasstroom_onderneming", "USD", "EUR", "EUR"),
        ("vrije_kasstroom_onderneming", "vrije_kasstroom_onderneming", "USD", "EUR", "GBP"),
        ("vrije_kasstroom_onderneming", "vrije_kasstroom_onderneming", "USD", None, "EUR"),
        ("vrije_kasstroom_onderneming", "vrije_kasstroom_onderneming", "USD", "EUR", None),
        (None, None, "USD", "USD", "USD"),
    ],
)
def test_adviesbeurt_toetst_opgeslagen_run_met_model_en_jaarfeiten(
    kasbegrip: str | None,
    bronbegrip: str | None,
    koersvaluta: str,
    gerealiseerde_valuta: str | None,
    modelvaluta: str | None,
) -> None:
    env = Omgeving()
    citaat = "eenmalige cyberkosten van EUR 75-100 miljoen"
    gebeurtenis = DocumentPassage(DOC, 1, f"Q4 2026: {citaat}.")
    env.dossier.evidence.snapshot_passages.return_value = (
        SnapshotPassage(gebeurtenis, REV, (citaat,)),
    )
    env.dossier.evidence.cite.return_value = replace(
        env.dossier.evidence.cite.return_value, text=gebeurtenis.text
    )
    opgelost: Any = copy.deepcopy(env.run.opgeloste_invoer)
    uitvoer: Any = copy.deepcopy(env.run.uitvoer)
    opgelost["herkomst"]["p0"]["valuta"] = koersvaluta
    opgelost["herkomst"]["opening.omzet"] = {"valuta": modelvaluta}
    gewichten = {
        "negatief": "0.30",
        "bescheiden tegenvaller": "0.20",
        "basis": "0.35",
        "positief": "0.15",
    }
    for scenario in uitvoer["scenarios"]:
        rol = scenario["rol"]
        scenario["gewicht"] = Decimal(gewichten[rol])
        opgelost["herkomst"][f"scenarios[{rol}].gewicht"] = {"reden": f"Bronreden voor {rol}"}
    opgelost["waarden"]["beslissende_lacunes"] = ["Schuldverval is onbekend."]
    kasfeiten = (
        {"vrije_kasstroom_ahold": Decimal(123), kasbegrip: Decimal(2600000000)} if kasbegrip else {}
    )
    opgelost["aanvullend"]["historie"] = [
        {
            "jaar": "2024",
            "waarden": {kasbegrip or "vrije_kasstroom_onderneming": Decimal(999)},
            "herkomst": {"operationele_kasstroom": {"valuta": "USD"}},
        },
        {
            "jaar": "2025",
            "begin": "2024-12-30",
            "einde": "2025-12-28",
            "waarden": {
                **kasfeiten,
                "betaald_dividend": Decimal(1060000000),
                "inkoop_eigen_aandelen": Decimal(1000000000),
            },
            "herkomst": {
                "operationele_kasstroom": {"eenheid": "bedrag", "valuta": gerealiseerde_valuta},
                **({bronbegrip: {"eenheid": "bedrag", "valuta": "EUR"}} if bronbegrip else {}),
                "betaald_dividend": {"eenheid": "bedrag", "valuta": "EUR"},
                "inkoop_eigen_aandelen": {"eenheid": "bedrag", "valuta": "EUR"},
            },
        },
    ]
    uitvoer.update(
        kasrendement_j1={
            "waarde": Decimal("0.0651840583539569416274352914906682"),
            "status": "bruikbaar",
            "redenen": [],
        },
        kasbrugtoets={
            "status": "afwijkend",
            "duiding": "onverklaard",
            "redenen": ["Verschil groter dan 10%; geen kasbrugafwijking opgegeven."],
            "definitie": "CFO - kascapex - rente en leases buiten CFO",
            "boekjaar": "2025",
            "gerealiseerd": {"waarde": Decimal(2220000000), "status": "bruikbaar", "redenen": []},
            "basis_j1": Decimal(1585000000),
            "herkomst": opgelost["aanvullend"]["historie"][-1]["herkomst"],
        },
        omslaggewicht={"waarde": Decimal("4.2"), "scenario": "positief", "status": "bruikbaar"},
        omslag_k_e={"waarde": Decimal("0.08"), "status": "bruikbaar", "redenen": []},
        eigenvermogenskosten=Decimal("0.09"),
    )
    uitvoer["uitkeringsrendement"]["totaal"] = {
        "waarde": Decimal("0.061"),
        "status": "bruikbaar",
        "redenen": [],
    }
    env.run = replace(env.run, opgeloste_invoer=opgelost, uitvoer=uitvoer)
    env.dossier.analytics.toon.return_value = env.run
    voor = copy.deepcopy(env.run)
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    env.schrijver.read_json.assert_called_once()
    vraag = env.schrijver.read_json.call_args.args[1]
    instructie, gegevens = vraag.rsplit("\n", 1)
    assert instructie == prompt("advies").tekst
    assert "als enige noemer" not in instructie
    assert "dezelfde gerealiseerde kasstroom" not in instructie
    assert "af tegen F.vrije_kasstroom_onderneming" not in instructie
    assert "gerealiseerd bedrag uit de kasbrug als noemer" not in instructie
    assert vraag.count("2220000000") == 1
    invoer = json.loads(gegevens)
    model = invoer["M"]
    assert model["kasrendement_j1"] == {
        "waarde": "0.0651840583539569416274352914906682",
        "status": "bruikbaar",
        "redenen": [],
        "eenheid": "fractie",
    }
    assert model["uitkeringsrendement"] == {
        "waarde": "0.061",
        "status": "bruikbaar",
        "redenen": [],
        "eenheid": "fractie",
    }
    assert model["kasbrugtoets"] == {
        "status": "afwijkend",
        "duiding": "onverklaard",
        "redenen": ["Verschil groter dan 10%; geen kasbrugafwijking opgegeven."],
        "definitie": "CFO - kascapex - rente en leases buiten CFO",
        "boekjaar": "2025",
        "gerealiseerd": {
            "waarde": "2220000000",
            "status": "bruikbaar",
            "redenen": [],
            "eenheid": gerealiseerde_valuta or "ontbrekend",
        },
        "basis_j1": {"waarde": "1585000000", "eenheid": modelvaluta or "ontbrekend"},
    }
    assert model["omslaggewicht"] == {
        "waarde": "4.2",
        "scenario": "positief",
        "status": "bruikbaar",
        "eenheid": "procentpunten",
    }
    assert model["omslag_k_e"] == {
        "waarde": "0.08",
        "status": "bruikbaar",
        "redenen": [],
        "eenheid": "fractie",
    }
    assert model["eigenvermogenskosten"] == {"waarde": "0.09", "eenheid": "fractie"}
    assert model["beslissende_lacunes"] == ["Schuldverval is onbekend."]
    assert len(model["scenarios"]) == 4
    for scenario in model["scenarios"]:
        rol = scenario["rol"]
        assert scenario["gewicht"] == gewichten[rol]
        assert scenario["gewicht_eenheid"] == "fractie"
        assert scenario["gewicht_reden"] == f"Bronreden voor {rol}"
    assert invoer["F"] == {
        "boekjaar": "2025",
        kasbegrip or "vrije_kasstroom_onderneming": (
            {"waarde": "2600000000", "eenheid": "EUR", "valuta": "EUR"}
            if kasbegrip
            else {
                "waarde": None,
                "status": "ontbrekend",
                "eenheid": "ontbrekend",
                "valuta": "ontbrekend",
            }
        ),
        "betaald_dividend": {"waarde": "1060000000", "eenheid": "EUR", "valuta": "EUR"},
        "inkoop_eigen_aandelen": {"waarde": "1000000000", "eenheid": "EUR", "valuta": "EUR"},
    }
    assert invoer["passages"] == [{"document_id": str(DOC), "positie": 1, "citaten": [citaat]}]
    assert env.run == voor


def test_adviesbeurt_krijgt_de_kwaliteitsmaatstaven_uit_de_historie() -> None:
    env = Omgeving()
    uitvoer: Any = copy.deepcopy(env.run.uitvoer)
    marge = {"waarde": Decimal("0.369"), "status": "bruikbaar", "redenen": []}
    uitvoer["historie"].update(
        boekjaren=[{"jaar": "2025", "maatstaven": {"ebitmarge": marge}}],
        rendement_op_kapitaal={"waarde": Decimal("0.93"), "status": "bruikbaar", "redenen": []},
        cyclus={"status": "niet van toepassing", "redenen": ["Minder dan drie boekjaren."]},
    )
    env.run = replace(env.run, uitvoer=uitvoer)
    env.dossier.analytics.toon.return_value = env.run
    env.uitvoer()
    kwaliteit = json.loads(env.schrijver.read_json.call_args.args[1].rsplit("\n", 1)[1])["M"][
        "kwaliteit"
    ]
    assert kwaliteit["jaarmaatstaven"] == [
        {"jaar": "2025", "ebitmarge": {"waarde": "0.369", "status": "bruikbaar", "redenen": []}}
    ]
    assert kwaliteit["rendement_op_kapitaal"]["waarde"] == "0.93"
    assert kwaliteit["cyclus"]["redenen"] == ["Minder dan drie boekjaren."]


@pytest.mark.parametrize("kasbrug_aanwezig", [True, False])
def test_adviesbeurt_gaat_door_met_ontbrekende_beoordelingsinvoer(kasbrug_aanwezig: bool) -> None:
    env = Omgeving()
    opgelost: Any = copy.deepcopy(env.run.opgeloste_invoer)
    opgelost["aanvullend"].pop("historie")
    opgelost["herkomst"] = {}
    opgelost["waarden"].pop("beslissende_lacunes")
    uitvoer = {
        k: v
        for k, v in env.run.uitvoer.items()
        if k
        not in (
            "kasrendement_j1",
            "uitkeringsrendement",
            "omslaggewicht",
            "omslag_k_e",
            "eigenvermogenskosten",
        )
    }
    reden = "capex_totaal ontbreekt."
    if kasbrug_aanwezig:
        uitvoer["kasbrugtoets"] = {
            "status": "niet van toepassing",
            "gerealiseerd": {"waarde": None, "status": "niet van toepassing", "redenen": [reden]},
        }
    else:
        uitvoer.pop("kasbrugtoets")
    env.run = replace(env.run, opgeloste_invoer=opgelost, uitvoer=uitvoer)
    env.dossier.analytics.toon.return_value = env.run
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    env.schrijver.read_json.assert_called_once()
    instructie, gegevens = env.schrijver.read_json.call_args.args[1].rsplit("\n", 1)
    assert instructie == prompt("advies").tekst
    invoer = json.loads(gegevens)
    model = invoer["M"]
    assert model["kasbrugtoets"]["status"] == (
        "niet van toepassing" if kasbrug_aanwezig else "ontbrekend"
    )
    assert model["kasbrugtoets"]["duiding"] == "ontbrekend"
    assert model["kasbrugtoets"]["basis_j1"]["status"] == "ontbrekend"
    assert model["kasbrugtoets"]["gerealiseerd"] == {
        "waarde": None,
        "status": "niet van toepassing" if kasbrug_aanwezig else "ontbrekend",
        "eenheid": "ontbrekend",
        **({"redenen": [reden]} if kasbrug_aanwezig else {}),
    }
    assert model["kasbrugtoets"]["basis_j1"]["eenheid"] == "ontbrekend"
    assert model["beslissende_lacunes"] == "ontbrekend"
    assert model["kwaliteit"] == {
        "status": "niet van toepassing",
        "redenen": ["Geen afgesloten boekjaar in het snapshot."],
    }
    for veld in (
        "kasrendement_j1",
        "uitkeringsrendement",
        "omslaggewicht",
        "omslag_k_e",
        "eigenvermogenskosten",
    ):
        assert model[veld]["waarde"] is None and model[veld]["status"] == "ontbrekend"
    assert all(s["gewicht_reden"] == "ontbrekend" for s in model["scenarios"])
    assert invoer["F"] == {
        "boekjaar": "ontbrekend",
        **{
            veld: {
                "waarde": None,
                "status": "ontbrekend",
                "eenheid": "ontbrekend",
                "valuta": "ontbrekend",
            }
            for veld in ("vrije_kasstroom_onderneming", "betaald_dividend", "inkoop_eigen_aandelen")
        },
    }


@pytest.mark.parametrize("fout", ["provider", "revisie", "buiten"])
def test_mislukt_met_reden_en_zonder_advies(fout: str) -> None:
    env = Omgeving()
    if fout == "provider":
        env.schrijver.read_json.side_effect = lambda *a: HeadlessReading(reason="geen login")
    elif fout == "revisie":
        env.dossier.evidence.cite.return_value = replace(
            env.dossier.evidence.cite.return_value, extraction_run=uuid4()
        )
    else:
        # De bron van het advies staat niet (meer) in een snapshotpassage van de run.
        env.dossier.evidence.snapshot_passages.return_value = ()
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "mislukt"
    assert (
        env.opdracht.reden
        == {
            "provider": "geen login",
            "revisie": "Extractierevisie gewijzigd; stel opnieuw op",
            "buiten": "Bron komt niet uit de snapshotpassages van de run",
        }[fout]
    )
    env.dossier.equity_intelligence.recommend.assert_not_called()


@pytest.mark.parametrize("status", ["actueel", "verouderd"])
def test_aanbeveling_zoekt_niet_en_meldt_een_verouderd_dossier(
    status: Literal["actueel", "verouderd"],
) -> None:
    env = Omgeving()
    env.dossier.evidence.snapshot.return_value.analysis = AnalysisContext(
        env.run.effect_id,
        DocumentActualiteit(status, missing=() if status == "actueel" else ("2026-Q3",)),
        {},
    )
    env.dossier.evidence.document_actualiteit.side_effect = AssertionError("actuele dekking")
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert env.opdracht.reden == (
        None if status == "actueel" else "Documenten niet actueel: 2026-Q3"
    )
    env.dossier.evidence.start_report_search.assert_not_called()
    env.dossier.equity_intelligence.recommend.assert_called_once()


def test_meegegeven_passage_buiten_het_runsnapshot_wordt_geweigerd() -> None:
    """Meegegeven passages verruimen de bronregel niet: de bron moet ook een snapshotpassage
    van de run zijn."""
    env = Omgeving()
    gelezen = {(DOC, 1): SnapshotPassage(PASSAGE, REV, (CITAAT,))}
    aanbeveling_vastleggen(env.open, env.run.id, _advies(), passages=gelezen)
    env.dossier.equity_intelligence.recommend.assert_called_once()
    env.dossier.evidence.snapshot_passages.return_value = ()
    with pytest.raises(InvalidOnderbouwingError, match="snapshotpassages van de run"):
        aanbeveling_vastleggen(env.open, env.run.id, _advies(), passages=gelezen)
    env.dossier.equity_intelligence.recommend.assert_called_once()
