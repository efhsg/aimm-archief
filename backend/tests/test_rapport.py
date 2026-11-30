# ruff: noqa: RUF001, RUF003 — Nederlandse typografie (minteken, maalteken, kastlijn) in rapportteksten
"""Rapport (R2, Resultaat 1 en 3): schema 8 uit de opgeslagen run en tekenen zonder database.

Risico's: een getal dat niet uit de run komt, een afwijkend advies zonder reden, een
gevoeligheid die ten onrechte als zoneomslag telt, een gestapelde negatieve inkoop, een
verzwegen lacune en een rapport dat bij gelijke invoer anders uitvalt of tekst laat overlopen.
"""

import base64
import copy
import inspect
import itertools
import re
import zlib
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Any, Literal, cast
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
from rapport_fixture import KOERSDATUM, rapportinvoer, run_document

from aimm.analytics.contracts import Aandelentransactie
from aimm.application import rapport, rapport_schema
from aimm.application.rapport_schema import schema8
from aimm.equity_intelligence.api import check_onderbouwing
from aimm.equity_intelligence.contracts import InvalidOnderbouwingError, Onderbouwingsregel
from aimm.evidence.api import Evidence
from aimm.evidence.contracts import (
    ClosingPrice,
    PriceObservation,
    ReportingPeriod,
    SnapshotSource,
    SnapshotValue,
)
from aimm.report import ReportError, company, cover, price_quality, render
from aimm.report.canvas import SCENARIO_COLORS, Drawing


def _schema(**run: Any) -> dict[str, Any]:
    return schema8(rapportinvoer(run_document(**run)))


def _gevoeligheden(invoer: Any) -> list[dict[str, Any]]:
    """De gevoeligheden met hun aannametekst, zoals de volgtabel van p. 2 ze toont."""
    return rapport_schema._gevoeligheden(rapport_schema._context(invoer))


def test_vijf_paginas_en_gelijke_bytes_bij_gelijke_invoer() -> None:
    invoer = rapportinvoer()
    invoer = replace(invoer, security=replace(invoer.security, name="Financieel advies Groep NV"))
    eerste, tweede = render(schema8(invoer)), render(schema8(invoer))
    assert eerste == tweede
    assert eerste.count(b"/Type /Page\n") + eerste.count(b"/Type /Page ") == 5


def test_voorpagina_volgt_de_run_en_de_nieuwste_aanbeveling() -> None:
    data = _schema()
    cover = data["cover"]
    run: Any = run_document()
    assert (cover["price"], cover["price_label"]) == (100.0, "€100,00")
    assert cover["return"]["label"] == "10,0%"  # gewogen IRR op 0,1 procentpunt
    assert cover["zones"]["buy_label"] == "€100,00"  # K(q) op centen
    assert cover["advice"] == {"label": "ADVIES · O", "text": "Houden", "boundary": "buy"}
    # R2-duiding: HOUDEN (O) bij KOPEN (M).
    assert cover["interpretation"] == "Modelzone KOPEN (M) · these (O): Proefthese."
    assert cover["meta_left"] == "horizon 1 jaar · eis 10% · houdgrens 5%"
    assert re.fullmatch(r"slotkoers 21 nov 2026 \[\d+\] · advies 24 nov 2026", cover["meta_right"])
    uitkering = run["uitkeringsrendement"]
    assert cover["payout"]["total"] == float(uitkering["totaal"]["waarde"])
    assert (cover["payout"]["period"], cover["payout"]["basis"]) == ("2026", "aangekondigd")
    # Gelijk advies en modelzone: geen duiding, wel beide datums.
    gelijk = schema8(rapportinvoer(uitkomst="KOPEN"))["cover"]
    assert gelijk["interpretation"] is None
    assert gelijk["meta_right"].endswith(" · advies 24 nov 2026")
    assert gelijk["advice"]["text"] == "Kopen"


def test_gevoeligheid_telt_alleen_als_omslag_bij_een_ander_zonelabel() -> None:
    hoger, blokkade = _gevoeligheden(rapportinvoer())
    assert (hoger["zone"], hoger["flip"], hoger["assumption"]) == ("HOUDEN", True, "q 20,0%")
    assert (blokkade["zone"], blokkade["flip"]) == (None, False)
    assert blokkade["zone_label"] == "geblokkeerd: Financiering niet vastgesteld."


def test_gewijzigde_verkoopwaardering_staat_met_bedrag_en_p0_bij_de_gevoeligheid() -> None:
    run: Any = run_document()
    scenarios = copy.deepcopy(run["_opgelost"]["waarden"]["scenarios"])
    for scenario in scenarios:
        scenario["verkoopaanname"] = {"naam": "Lager", "bedrag_per_aandeel": "80.00"}
    run["gevoeligheden"][0]["wijzigingen"] = {"scenarios": scenarios}
    lager = _gevoeligheden(rapportinvoer(run))[0]
    assert lager["assumption"] == "verkoop €80,00 per aandeel, bij P0 €100,00"
    # Gelijk aan de centrale invoer: geen gewijzigde aanname, alleen de sleutel.
    run["gevoeligheden"][0]["wijzigingen"] = {"q": run["_opgelost"]["waarden"]["q"]}
    assert _gevoeligheden(rapportinvoer(run))[0]["assumption"] == "q"


def _aanname(run: Any, scenarios: list[Any]) -> str:
    run["gevoeligheden"][0]["wijzigingen"] = {"scenarios": scenarios}
    return str(_gevoeligheden(rapportinvoer(run))[0]["assumption"])


def test_gevoeligheid_noemt_multiple_keuze_en_gewicht_per_scenario() -> None:
    run: Any = run_document(verkoopmaatstaf="ev_ebitda")
    scenarios = copy.deepcopy(run["_opgelost"]["waarden"]["scenarios"])
    for scenario in scenarios:
        negatief = scenario["rol"] == "negatief"
        scenario["verkoopaanname"]["ev_ebitda"] = "4.986" if negatief else "5.724"
    assert _aanname(copy.deepcopy(run), scenarios) == (
        "EV/EBITDA Negatief 4,986\N{MULTIPLICATION SIGN}; Tegenvaller, Basis, Positief "
        "5,724\N{MULTIPLICATION SIGN}, bij P0 €100,00"
    )
    for scenario in scenarios:
        scenario["verkoopaanname"] = {"naam": "P/FCFE", "p_fcfe": "zonder herwaardering"}
    assert _aanname(copy.deepcopy(run), scenarios) == (
        "Negatief, Tegenvaller, Basis, Positief P/FCFE zonder herwaardering, bij P0 €100,00"
    )
    scenarios = copy.deepcopy(run["_opgelost"]["waarden"]["scenarios"])
    gewichten = {"negatief": "0.2", "basis": "0.4"}
    for scenario in scenarios:
        scenario["gewicht"] = gewichten.get(scenario["rol"], scenario["gewicht"])
    tekst = _aanname(copy.deepcopy(run), scenarios)
    assert tekst == "gewicht Negatief 0,2; Basis 0,4"
    assert not any(veldpad in tekst for veldpad in ("ev ebitda", "p fcfe", "%"))


def test_gevoeligheid_vergelijkt_scenarios_op_rol_niet_op_volgorde() -> None:
    run: Any = run_document()
    scenarios = copy.deepcopy(run["_opgelost"]["waarden"]["scenarios"])[::-1]
    assert scenarios[0]["rol"] == "positief"
    # Zelfde invoer in andere volgorde: niets gewijzigd, alleen de sleutel.
    assert _aanname(copy.deepcopy(run), scenarios) == "scenarios"
    # Ongewijzigde gewichten als decimale string (centraal Decimal('1')) tellen niet mee.
    for scenario, tekst in zip(scenarios, ("1", "1.0", "1", "1.00"), strict=True):
        scenario["gewicht"] = tekst
    assert _aanname(copy.deepcopy(run), scenarios) == "scenarios"
    next(s for s in scenarios if s["rol"] == "basis")["gewicht"] = "0.4"
    assert _aanname(copy.deepcopy(run), scenarios) == "gewicht Basis 0,4"


def test_duiding_past_in_twee_regels_en_weigert_daarboven() -> None:
    data = _schema()
    data["cover"]["interpretation"] = "Modelzone KOPEN (M) · these (O): " + ("Woordje " * 30)
    assert render(data).startswith(b"%PDF")
    data["cover"]["interpretation"] += "Woordje " * 40
    with pytest.raises(ReportError, match="Voorpagina: tekst te lang"):
        render(data)


def test_beperking_staat_alleen_aan_een_kant_zonder_argument(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    teksten: list[str] = []
    tekenen = Drawing.text

    def opnemen(self: Any, content: Any, *args: Any, **kwargs: Any) -> float:
        teksten.append(str(content))
        return tekenen(self, content, *args, **kwargs)

    monkeypatch.setattr(Drawing, "text", opnemen)
    data = _schema()
    bewijs = data["confidence_page"]["valuation_view"]["evidence"]
    assert (len(bewijs["lower"]), len(bewijs["higher"])) == (1, 0)
    render(data)
    beperking = "Beperking: geen onderbouwd argument aangeleverd."
    # Elke tekenpas van p. 3 telt één keer: één beperking per pas, voor de lege kant.
    passen = teksten.count("Spreekt voor een gelijke of hogere waardering")
    assert passen >= 1 and teksten.count(beperking) == passen
    teksten.clear()
    bewijs["higher"] = copy.deepcopy(bewijs["lower"])
    render(data)
    assert not any(t.startswith("Beperking") for t in teksten)


def test_negatieve_netto_inkoop_houdt_haar_teken_zonder_stapel() -> None:
    payout = _schema(uitgifte=600)["cover"]["payout"]
    assert payout["buyback"] == pytest.approx(-0.01)
    assert payout["total"] == pytest.approx(0.02)
    render(_schema(uitgifte=600))


def test_gelijke_normen_geven_een_grens_met_twee_zones() -> None:
    data = _schema(houdgrens=".10")
    assert data["cover"]["zones"]["equal"] is True
    assert data["cover"]["zones"]["buy"] == 100.0
    render(data)


def test_lacunes_worden_benoemd() -> None:
    data = _schema()
    assert data["company_page"]["headline"]["text"] == "[ontbreekt: kwaliteitsoordeel]"
    assert data["cover"]["price_range"] is None
    assert data["cover"]["quality"] == "[ontbreekt: kwaliteitsoordeel]"
    assert "[ontbreekt: deeloordelen]" in data["company_page"]["summary"]["text"]


def test_bronnen_koppelen_oordeel_aan_vindplaats_en_publicatiedatum() -> None:
    data = _schema()
    (risico,) = data["confidence_page"]["valuation_view"]["evidence"]["lower"]
    assert len(risico["source_refs"]) == 2
    getoond = [vindplaatsen_p5(data)[n] for n in risico["source_refs"]]
    assert any("passage 2" in t and "publicatiedatum onbekend" in t for t in getoond)
    assert any("passage 1" in t and "24 nov 2026" in t for t in getoond)


def test_tekstoverloop_en_ontbrekend_citaat_geven_een_weigering() -> None:
    with pytest.raises(ReportError, match="tekst te lang"):
        render(schema8(rapportinvoer(these="Een lange these. " * 120)))
    invoer = rapportinvoer()
    with pytest.raises(ValueError, match="citaat"):
        schema8(replace(invoer, citaten={}))
    run: Any = run_document()
    run["methode"] = {**run["methode"], "kasstroombasis": "fcff"}
    with pytest.raises(ValueError, match="kasstroombasis"):
        schema8(rapportinvoer(run))


def test_geblokkeerde_ev_ebitda_run_geeft_vijf_paginas_met_status_zonder_getallen() -> None:
    # EV/EBITDA-verkoop met EBITDA nul op elk pad, ook het stresspad: berekend door de rekenkern.
    run: Any = run_document(ebitda_nul=True)
    assert run["gewogen"]["irr"]["waarde"] is None
    data = schema8(rapportinvoer(run, uitkomst="ONVOLDOENDE BASIS"))
    cover = data["cover"]
    assert cover["advice"]["text"] == "Onvoldoende basis"
    assert cover["return"]["value"] is None and "EBITDA niet positief" in cover["return"]["status"]
    assert cover["price_tile"]["v0"] is None
    assert cover["zones"]["buy"] is None and "EBITDA niet positief" in cover["zones"]["note"]
    # Elke opgeslagen reden blijft staan, één keer per reden met de paden erbij.
    assert cover["interpretation"].startswith(
        "Modelzone geblokkeerd: EBITDA niet positief (alle scenario's)."
    )
    assert data["confidence_page"]["weighted_return"] is None
    pdf = render(data)
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 5


def test_zonder_onderbouwd_advies_volgt_het_rapport_de_modelzone() -> None:
    """Nieuwe analyse, Resultaat 2: advies volgens modelzone (M) en lacunes bij oordelen."""
    data = schema8(replace(rapportinvoer(), aanbeveling=None))
    cover = data["cover"]
    assert data["advice"] == "KOPEN"
    assert cover["advice"] == {"label": "ADVIES · M", "text": "Kopen", "boundary": "buy"}
    assert cover["interpretation"] is None
    assert re.fullmatch(r"slotkoers 21 nov 2026 \[\d+\]", cover["meta_right"])
    assert cover["quality"] == "[ontbreekt: kwaliteitsoordeel]"
    assert [j["text"] for j in cover["judgments"]] == [
        "[ontbreekt: kans]",
        "[ontbreekt: risico]",
        "geen boekjaarkalender\nslotkoers op of onder €100,00 (K(q)) → KOPEN (M)",
    ]
    begrippen = {b["term"]: b["definition"] for b in data["audit_page"]["prepared"]["glossary"]}
    assert "volgt het advies de modelzone (M)" in begrippen["Modelzone"]
    assert "oordeel (O)" not in begrippen["Modelzone"]
    pdf = render(data)
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 5

    # Zone zonder handelingslabel: geen advies, met opgeslagen status en reden.
    geblokkeerd = schema8(replace(rapportinvoer(run_document(ebitda_nul=True)), aanbeveling=None))
    cover = geblokkeerd["cover"]
    assert geblokkeerd["advice"] == "GEEN ADVIES"
    assert (cover["advice"]["label"], cover["advice"]["text"]) == ("ADVIES", "geen advies")
    assert cover["advice"]["status"].startswith("geblokkeerd: EBITDA niet positief")
    begrippen = {
        b["term"]: b["definition"] for b in geblokkeerd["audit_page"]["prepared"]["glossary"]
    }
    assert "geen advies" in begrippen["Modelzone"]
    pdf = render(geblokkeerd)
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 5


def test_basisverkoop_zonder_multiple_geeft_maatstaflacune_op_beide_paginas() -> None:
    data = _schema()
    assert data["business_page"]["price_quality_data"]["valuation"]["reason"] == (
        "[ontbreekt: maatstaf]"
    )
    curve = data["confidence_page"]["valuation_view"]["curve"]
    assert curve["points"] == [] and curve["limitations"] == ["[ontbreekt: maatstaf]"]


@pytest.mark.parametrize(
    ("soort", "naam", "grondslag_op_h", "nu", "band"),
    [
        ("p_fcfe", "koers/FCFE", ("5", "5"), 24, [12, 18]),
        ("ev_ebitda", "EV/EBITDA", ("10", "-26"), 6, [6, 7]),
    ],
)
def test_verkoopwaardering_volgt_de_maatstaf_van_het_basispad(  # noqa: PLR0913, PLR0917 — parameters plus monkeypatch
    soort: Literal["p_fcfe", "ev_ebitda"],
    naam: str,
    grondslag_op_h: tuple[str, str],
    nu: int,
    band: list[int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run: Any = run_document(verkoopmaatstaf=soort)
    run["historie"]["bij_p0"]["ev_ebitda"] = {"waarde": 6, "status": "bruikbaar"}
    run["historie"]["ev_band"] = {"laag": 6, "hoog": 7}
    run["p_fcfe_toets"]["multiple"] = 24
    grondslag = run["_opgelost"]["aanvullend"]["waarderingsbasis"]
    noemer, brug = grondslag_op_h
    grondslag.update(
        maatstaf_op_h=Decimal(noemer),
        netto_brug_op_h={"basis": Decimal(brug)},
        historische_band={"maatstaf": "P/FCFE", "laag": 12, "hoog": 18},
    )
    opgeslagen_curve = run["waardering"]["curve"]
    opgeslagen_curve.update(
        status="bruikbaar",
        historische_band={"status": "bruikbaar", "laag": 12, "hoog": 18},
        domein=[15, 22],
        ankers={"q": {"waarde": 21, "status": "bruikbaar"}},
        punten=[
            {"multiple": x, "irr": {"waarde": rendement, "status": "bruikbaar"}}
            for x, rendement in ((15, ".01"), (21, ".10"), (22, ".12"))
        ],
    )

    data = schema8(rapportinvoer(run))
    ladder = data["business_page"]["price_quality_data"]["valuation"]
    view = data["confidence_page"]["valuation_view"]
    curve = view["curve"]
    assert ladder["metric_label"] == curve["metric_label"] == naam
    assert ladder["current"] == curve["multiple"]["now"] == nu
    assert ladder["history"] == [curve["history"]["low"], curve["history"]["high"]] == band
    # P. 2 houdt de gewogen norm; p. 3 laat de gewogen omslagmultiple weg.
    assert ladder["norm"] == float(run["gewogen_omslagmultiple"]["waarde"])
    assert "norm" not in curve
    assert [m["value"] for m in ladder["scenarios"]] == [
        float(s["omslagmultiple"]["waarde"]) for s in run["scenarios"]
    ]
    assert curve["points"] and curve["domain"] == [min(15, nu, band[0]), max(22, nu)]
    assert view["subtitle"].startswith("Omslagpunten: modelzone KOPEN vanaf ")
    render(data)

    # De getypeerde invoerband is bruikbaar als de curve door een ontbrekende brug uitvalt.
    bruggen = grondslag.pop("netto_brug_op_h")
    grondslag["historische_band"] = {"maatstaf": naam, "laag": "12", "hoog": "18"}
    run["historie"]["ev_band"] = {}
    run["waardering"]["curve"] = {"status": "onbeschikbaar", "punten": []}
    data = schema8(rapportinvoer(run))
    ladder = data["business_page"]["price_quality_data"]["valuation"]
    curve = data["confidence_page"]["valuation_view"]["curve"]
    assert ladder["history"] == [12, 18]
    assert curve["history"] == {"low": 12, "high": 18, "label": "band"}
    assert curve["points"] == [] and "[ontbreekt: curve]" in curve["limitations"]
    assert "[ontbreekt: historie]" not in curve["limitations"]
    render(data)

    positief = next(s for s in run["scenarios"] if s["rol"] == "positief")
    positief["verkoopaanname"] = {"ev_ebitda" if soort == "p_fcfe" else "p_fcfe": 20}
    grondslag["netto_brug_op_h"] = bruggen
    grondslag["historische_band"]["maatstaf"] = "koers/winst"
    run["waardering"]["curve"] = opgeslagen_curve
    run["historie"].pop("bij_p0")
    run.pop("p_fcfe_toets")
    data = schema8(rapportinvoer(run))
    ladder = data["business_page"]["price_quality_data"]["valuation"]
    curve = data["confidence_page"]["valuation_view"]["curve"]
    assert ladder["current"] is None and ladder["norm"] is None and ladder["history"] == []
    for veld in ("Positief", "nu", "norm", "historie"):
        assert f"[ontbreekt: {veld}]" in ladder["note"]
    assert curve["points"] == [] and "[ontbreekt: curve]" in curve["limitations"]
    assert next(p for p in curve["paths"] if p["kind"] == "positief")["value"] is None
    render(data)


@pytest.mark.parametrize(
    ("laag", "hoog"),
    [("n.v.t.", 18), (12, "n.v.t."), (None, 18), (18, 12)],
)
def test_onbruikbare_invoerband_zonder_curve_geeft_historielacune(
    laag: str | int | None, hoog: str | int, monkeypatch: pytest.MonkeyPatch
) -> None:
    run: Any = run_document(verkoopmaatstaf="p_fcfe")
    grondslag = run["_opgelost"]["aanvullend"]["waarderingsbasis"]
    grondslag["historische_band"] = {"maatstaf": "P/FCFE", "laag": laag, "hoog": hoog}
    run["waardering"]["curve"] = {"status": "onbeschikbaar", "punten": []}

    data = schema8(rapportinvoer(run))
    ladder = data["business_page"]["price_quality_data"]["valuation"]
    curve = data["confidence_page"]["valuation_view"]["curve"]
    assert ladder["history"] == [] and curve["history"] is None
    assert "[ontbreekt: historie]" in ladder["limitations"]
    assert "[ontbreekt: historie]" in curve["limitations"]
    render(data)


def _met_waarden(*waarden: SnapshotValue, **run: Any) -> dict[str, Any]:
    invoer = rapportinvoer(run_document(**run))
    snapshot = replace(invoer.snapshot, values=invoer.snapshot.values + waarden)
    return schema8(replace(invoer, snapshot=snapshot))


def _waarde(
    concept: str, bron: SnapshotSource, *, op: date | None = None, jaar: int = 2025
) -> SnapshotValue:
    periode = ReportingPeriod("boekjaar", str(jaar), date(jaar, 1, 1), date(jaar, 12, 31))
    eenheid: Any = "bedrag" if op is None else "bedrag_per_aandeel"
    return SnapshotValue(
        concept,
        periode if op is None else None,
        op,
        bron.value,
        eenheid,
        "EUR",
        "bevestigd",
        (bron,),
        False,
    )


def test_feitenkaarten_gebruiken_hetzelfde_afgesloten_boekjaar() -> None:
    bron = SnapshotSource("esef", "filing 2025", "ifrs:DividendsPaid", Decimal(1))
    dividend = _waarde("betaald_dividend", bron)
    kwartaal = ReportingPeriod("kwartaal", "2025-Q4", date(2025, 10, 1), date(2025, 12, 31))
    kwartaaldividend = replace(dividend, period=kwartaal, value=Decimal(0))
    vorig_jaar = _waarde("operationele_kasstroom", bron, jaar=2024)
    data = _met_waarden(dividend, vorig_jaar, kwartaaldividend)
    kasstroom = data["company_page"]["vulnerability"]
    assert kasstroom["period"] == "2025"
    assert {item["name"]: item["value"] for item in kasstroom["items"]} == {
        "Betaald dividend": 1.0,
    }
    assert "[ontbreekt: Operationele kasstroom]" in kasstroom["note"]
    render(data)


def _bronnen(data: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {b["id"]: b for b in data["sources7"]}


_EBIT_PAD = "ifrs:ProfitLossFromOperatingActivities"


def test_waarden_uit_een_herkomst_delen_een_markering() -> None:
    ebit = SnapshotSource("esef", "filing 2025", _EBIT_PAD, Decimal(80))
    data = _met_waarden(_waarde("bedrijfsresultaat_ifrs", ebit))
    (rij,) = data["company_page"]["growth"]["source_rows"]
    assert rij["primary_refs"] == rij["secondary_refs"]
    assert _bronnen(data)[rij["primary_refs"][0]]["title"] == "ESEF · filing 2025"
    assert data["company_page"]["growth"]["history"][-1]["secondary"] == 80.0
    # Een andere filing is een andere herkomst, met een eigen markering.
    ebit = replace(ebit, origin="filing 2024")
    (rij,) = _met_waarden(_waarde("bedrijfsresultaat_ifrs", ebit))["company_page"]["growth"][
        "source_rows"
    ]
    assert rij["primary_refs"] != rij["secondary_refs"]


_LEVERING = "0b2f6c1e-5d3a-4e58-9c57-3f1a2b4c5d6e"


def vier_boekjaren() -> tuple[SnapshotValue, ...]:
    """Vier boekjaren waarin ESEF en EODHD elk omzet en EBIT bevestigen: zestien bronnen, met
    vindplaatsen zoals Evidence ze vastlegt (filing-ID met feit en periode, leveringspad)."""
    waarden = []
    for jaar in range(2022, 2026):
        filing = str(5520000 + jaar)
        periode = f"{jaar - 1}-12-30T00:00:00/{jaar}-12-29T00:00:00"
        for begrip, feit, veld, bedrag in (
            ("netto_omzet", "ifrs-full:Revenue", "totalRevenue", 1000 + jaar),
            (
                "bedrijfsresultaat_ifrs",
                _EBIT_PAD.replace("ifrs:", "ifrs-full:"),
                "operatingIncome",
                80,
            ),
        ):
            esef = SnapshotSource("esef", filing, f"{filing} {feit} {periode}", Decimal(bedrag))
            eodhd_pad = f"Financials.Income_Statement.yearly.{jaar}-12-31.{veld}"
            eodhd = SnapshotSource("eodhd", _LEVERING, eodhd_pad, Decimal(bedrag))
            waarde = _waarde(begrip, esef, jaar=jaar)
            waarden.append(replace(waarde, sources=(esef, eodhd)))
    return tuple(waarden)


def vindplaatsen_p5(data: dict[str, Any]) -> dict[int, str]:
    """Per bronmarkering haar regel op p. 5; bij het aannamebestand met herkomst en datum."""
    getoond = {}
    for rij in data["audit_page"]["prepared"]["sources_view"]:
        for item in rij.get("items", []):
            getoond[item["id"]] = item["title"]
        for groep in rij.get("groups", []):
            for deel in groep["parts"]:
                for item in deel["items"]:
                    getoond[item["id"]] = f"{groep['title']} · {item['own']} · {deel['date']}"
    return getoond


def test_vier_boekjaren_met_esef_en_eodhd_geven_vijf_paginas(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invoer = rapportinvoer()
    waarden = vier_boekjaren()
    data = schema8(replace(invoer, snapshot=replace(invoer.snapshot, values=waarden)))
    # Elke waarde draagt de markering van elk van haar herkomsten; p. 5 noemt elke herkomst
    # één keer, met haar datum of datumbereik en zonder XBRL-concept of EODHD-veldpad.
    getoond = vindplaatsen_p5(data)
    titels = {b["id"]: b["title"] for b in data["sources7"]}
    for rij in data["company_page"]["growth"]["source_rows"]:
        for nummers in (rij["primary_refs"], rij["secondary_refs"]):
            assert {titels[n] for n in nummers} == {
                f"ESEF · {5520000 + int(rij['period'])}",
                "EODHD · 0b2f6c1e",
            }
            assert set(nummers) <= set(getoond)
    snapshot = sorted(t for t in getoond.values() if t.startswith(("ESEF", "EODHD")))
    assert snapshot == [
        "EODHD · 0b2f6c1e · 31 dec 2022\N{EN DASH}31 dec 2025",
        *(f"ESEF · {5520000 + jaar} · 31 dec {jaar}" for jaar in range(2022, 2026)),
    ]
    assert not any("ifrs-full:" in t or "Financials." in t for t in getoond.values())
    # In de omzetgrafiek op p. 2 draagt elk boekjaar zijn eigen markeringen.
    omzet = data["business_page"]["price_quality_data"]["charts"][0]
    for punt in omzet["history"]:
        assert {titels[n] for n in punt["source_refs"]} == {
            f"ESEF · {5520000 + int(punt['label'])}",
            "EODHD · 0b2f6c1e",
        }
    # Elk getekend punt van de grafiek toont zijn eigen markeringen.
    getekend: list[str] = []
    tekst = price_quality.Pen.text

    def noteer(pen: Any, s: str, *args: Any, **kwargs: Any) -> float:
        getekend.append(s)
        return tekst(pen, s, *args, **kwargs)

    monkeypatch.setattr(price_quality.Pen, "text", noteer)
    pdf = render(data)
    for punt in omzet["history"][-3:]:
        refs = "".join(f" [{n}]" for n in punt["source_refs"])
        assert price_quality.fmt(punt["value"]) + refs in getekend
    monkeypatch.undo()
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 5
    # Past de lijst niet op p. 5, dan blijft het een weigering.
    rijen = data["audit_page"]["prepared"]["sources_view"]
    rijen.extend(copy.deepcopy(rijen) * 20)
    with pytest.raises(ReportError, match="Verantwoording"):
        render(data)


def test_documentbron_noemt_bestand_en_pagina() -> None:
    waarneming = "7c9e6679-7425-40de-944b-e07fc1f90ae7"
    bron = SnapshotSource("document", waarneming, "Verslag.pdf p. 4", Decimal(1))
    data = _met_waarden(_waarde("betaald_dividend", bron))
    assert "Document · 7c9e6679 · Verslag.pdf p. 4 · 31 dec 2025" in vindplaatsen_p5(data).values()
    # Het bedrag op p. 4 draagt de markering van zijn eigen herkomst.
    (dividend,) = data["company_page"]["vulnerability"]["items"]
    assert _bronnen(data)[dividend["source_refs"][0]]["title"] == "Document · 7c9e6679"


def test_p5_noemt_alleen_gebruikte_herkomsten_een_keer() -> None:
    # Omzet staat op p. 1 en p. 4; haar vindplaats bevat een komma.
    omzet = SnapshotSource("document", "7c9e6679-aaaa", "Ahold, jaarverslag.pdf p. 4", Decimal(9))
    # Een herkomst die alleen pensioenverplichtingen staaft, staat op p. 1-4 nergens.
    pensioen = SnapshotSource("document", "1f2e3d4c-bbbb", "Pensioen.pdf p. 7", Decimal(2))
    # Een vijfde, ouder omzetjaar met een eigen herkomst toont geen pagina: p. 4 toont 2022-2025
    # (2025 uit het proefsnapshot).
    oud = SnapshotSource("document", "5a6b7c8d-cccc", "Oud.pdf p. 3", Decimal(5))
    data = _met_waarden(
        _waarde("netto_omzet", oud, jaar=2020),
        *(_waarde("netto_omzet", omzet, jaar=jaar) for jaar in range(2022, 2025)),
        _waarde("pensioenverplichtingen", pensioen),
    )
    regels = vindplaatsen_p5(data).values()
    assert (
        "Document · 7c9e6679 · Ahold, jaarverslag.pdf p. 4 · 31 dec 2022\N{EN DASH}31 dec 2024"
        in regels
    )
    # P. 5 noemt alleen wat p. 1-4 gebruiken; een Ahold-snapshot heeft tientallen herkomsten.
    assert not any("1f2e3d4c" in regel or "5a6b7c8d" in regel for regel in regels)


def test_p0_volgt_de_vastgelegde_herkomst() -> None:
    later = date(2026, 11, 25)
    koers = SnapshotSource("eodhd", "levering 1", f"{KOERSDATUM}.close", Decimal(100), KOERSDATUM)
    slotkoers = _waarde("slotkoers", koers, op=later)
    # Handmatige P0 met hetzelfde bedrag als de slotkoers op de handelsdatum: de analist.
    data = _met_waarden(slotkoers)
    (nummer,) = data["cover"]["price_refs"]
    assert _bronnen(data)[nummer]["kind"] == "analist"
    # Een snapshotverwijzing in een snapshot met latere peildatum: die slotkoers.
    run: Any = run_document()
    run["_opgelost"]["herkomst"]["p0"] = {
        "verwijzing": {"snapshot": "slotkoers", "datum": later.isoformat()},
        "valuta": "EUR",
    }
    invoer = rapportinvoer(run)
    snapshot = replace(invoer.snapshot, values=(slotkoers,), reference_date=later)
    data = schema8(replace(invoer, snapshot=snapshot))
    (nummer,) = data["cover"]["price_refs"]
    assert _bronnen(data)[nummer]["kind"] == "snapshot"
    assert _bronnen(data)[nummer]["title"] == "EODHD · levering"
    # De koers op p. 2 draagt dezelfde markering.
    koerstegel = data["business_page"]["price_quality_data"]["tiles"][0]
    assert koerstegel["lines"][0].endswith(f" [{nummer}]")
    assert data["business_page"]["price_quality_data"]["dateline"].endswith(f" [{nummer}]")


def test_kasstroompaden_van_nul_blijven_zonder_snapshothistorie() -> None:
    run: Any = run_document()
    for scenario in run["scenarios"]:
        for jaar in scenario["jaren"]:
            jaar["cash_fcf"] = "0"
    data = schema8(rapportinvoer(run))
    kasstroom = data["business_page"]["price_quality_data"]["charts"][1]
    assert [e["value"] for e in kasstroom["ends"]] == [0.0, 0.0, 0.0, 0.0]
    assert kasstroom["history"] == []
    assert kasstroom["history_reason"] == "Historie: [ontbreekt: kerncijfers] in het snapshot."
    render(data)
    # Zonder scenariopad op H in de run: de lacune.
    for scenario in run["scenarios"]:
        scenario["jaren"] = []
    kasstroom = schema8(rapportinvoer(run))["business_page"]["price_quality_data"]["charts"][1]
    assert kasstroom["reason"].startswith("[ontbreekt: kerncijfers]")


def test_onvolledige_run_geeft_een_weigering_met_oorzaak(monkeypatch: pytest.MonkeyPatch) -> None:
    run: Any = run_document()
    # Een fractie onder de precisie van een float blijft een fractie.
    for dag in ("onbekend", "20.5", Decimal("20.0000000000000001")):
        run["_opgelost"]["waarden"]["peildatum"]["dag"] = dag
        with pytest.raises(ValueError, match="peildatum in de run is geen geldige datum"):
            schema8(rapportinvoer(copy.deepcopy(run)))
    run["_opgelost"]["waarden"]["peildatum"]["dag"] = KOERSDATUM.day
    assert schema8(rapportinvoer(copy.deepcopy(run)))["as_of"] == KOERSDATUM.isoformat()
    del run["_opgelost"]["waarden"]["peildatum"]["dag"]
    with pytest.raises(ValueError, match="peildatum"):
        schema8(rapportinvoer(run))
    # Elk ander ontbrekend veld wordt in de use-case een weigering (409) met de oorzaak.
    monkeypatch.setattr(rapport, "_lees", lambda *_: None)

    def ontbreekt(_: object) -> None:
        raise KeyError("houdgrens")

    monkeypatch.setattr(rapport, "schema8", ontbreekt)
    with pytest.raises(rapport.RapportGeweigerdError, match="'houdgrens' ontbreekt"):
        rapport.rapport_pdf(lambda: None, uuid4(), uuid4())  # type: ignore[arg-type, return-value]


# Rapport-kasblokken: p. 3 skilltegels en p. 4 kasbrug en kasbuffer uit opgeslagen runvelden.


def _getekend(monkeypatch: pytest.MonkeyPatch, data: dict[str, Any], pagina: str) -> str:
    """Alle getekende tekst van één pagina (Drawing-prefix) in de laatste tekenpas, als één
    regel; het rapport blijft vijf pagina's."""
    teksten: list[str] = []
    tekenen = Drawing.text

    def opnemen(self: Any, content: Any, *args: Any, **kwargs: Any) -> float:
        if self.prefix == pagina and not kwargs.get("measure"):
            teksten.append(str(content))
        return tekenen(self, content, *args, **kwargs)

    monkeypatch.setattr(Drawing, "text", opnemen)
    pdf = render(data)
    monkeypatch.undo()
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 5
    return " | ".join(teksten)


def _basis(run: Any) -> Any:
    return next(s for s in run["scenarios"] if s["rol"] == "basis")


def test_tegels_p3_tonen_runwaarden_status_en_bandlacune(monkeypatch: pytest.MonkeyPatch) -> None:
    run: Any = run_document()
    run["omslag_k_e"] = {"waarde": "0.1234", "status": "bruikbaar", "redenen": []}
    run["historie"]["bij_p0"]["ev_ebitda"] = {
        "waarde": "6.44",
        "status": "bruikbaar",
        "redenen": [],
    }
    data = schema8(rapportinvoer(copy.deepcopy(run)))
    tegels = {t["label"]: t for t in data["confidence_page"]["valuation_view"]["tiles"]}
    basis = _basis(run)
    assert float(run["waardering"]["gewogen_v0"]["waarde"]) == pytest.approx(90.909, abs=1e-3)
    assert float(basis["opwaarts_potentieel"]["waarde"]) == pytest.approx(-0.0909, abs=1e-4)
    assert tegels["Waarde bij k_e"]["value"] == "€90,91"
    assert tegels["Waarde bij k_e"]["sub"] == "gewogen V0 · k_e 10,0% · Basis €90,91, −9,1%"
    assert run["omgekeerde_toets"]["omzetgroei"]["waarde"] == Decimal("0.100")
    assert tegels["Ingeprijsde groei"]["value"] == "10,0% p.j."
    assert tegels["Ingeprijsde groei"]["sub"] == "zoekinterval 0,0% tot 20,0%"
    assert tegels["Omslag-k_e"]["value"] == "12,3%"
    assert tegels["Omslag-k_e"]["sub"] == "tegenover k_e 10,0%"
    # Bruikbare P0-maat naast de opgeslagen reden van de ontbrekende band als lacune.
    assert tegels["Tegenover historie"]["value"] == "6,4×"
    assert tegels["Tegenover historie"]["sub"] == (
        "EV/EBITDA bij P0 · band [ontbreekt: Geen boekjaar met een berekenbare multiple]"
    )
    p3 = _getekend(monkeypatch, data, "Pagina 3")
    for tegel in tegels.values():
        assert tegel["value"] in p3 and tegel["sub"] in p3

    # Onbruikbare maten tonen hun opgeslagen status en reden, zonder getal; de band staat
    # met jaren als die in de run zit.
    run["omslag_k_e"] = {"waarde": None, "status": "geen oplossing", "redenen": ["Geen omslag."]}
    run["omgekeerde_toets"]["omzetgroei"] = {
        "waarde": None,
        "status": "onbeschikbaar",
        "redenen": ["Geen tekenwissel.", "Tweede reden."],
    }
    run["historie"]["ev_band"] = {"jaren": ["2021", "2025"], "laag": "5.06", "hoog": "7.94"}
    data = schema8(rapportinvoer(run))
    tegels = {t["label"]: t for t in data["confidence_page"]["valuation_view"]["tiles"]}
    assert tegels["Omslag-k_e"]["value"] == "geen oplossing"
    assert tegels["Omslag-k_e"]["sub"] == "Geen omslag. · tegenover k_e 10,0%"
    assert tegels["Ingeprijsde groei"]["value"] == "onbeschikbaar"
    assert (
        tegels["Ingeprijsde groei"]["sub"] == "Geen tekenwissel. (+1) · zoekinterval 0,0% tot 20,0%"
    )
    assert tegels["Tegenover historie"]["sub"] == "EV/EBITDA bij P0 · band 5,1×–7,9× (2021–2025)"
    p3 = _getekend(monkeypatch, data, "Pagina 3")
    assert "geen oplossing" in p3 and "Geen tekenwissel. (+1)" in p3


@pytest.mark.parametrize(
    ("grondslag", "label", "voetnoot", "dividend", "eindkas"),
    [
        ("beleid", "Dividend volgens beleid", "dividendbeleid", "0,0", "20,0"),
        ("capaciteit", "Uitkeerbaar", "economische uitkeringscapaciteit", "5,0", "15,0"),
    ],
)
def test_kasbrug_j1_volgt_de_uitkeringsgrondslag(  # noqa: PLR0913, PLR0917 — één tabel per grondslag
    monkeypatch: pytest.MonkeyPatch,
    grondslag: Literal["beleid", "capaciteit"],
    label: str,
    voetnoot: str,
    dividend: str,
    eindkas: str,
) -> None:
    run: Any = run_document(
        jaar1={"cashcorrectie": Decimal(20)}, buffer="15", uitkeringsbasis=grondslag
    )
    j1 = _basis(run)["jaren"][0]
    # Beleidsrun: nul dividend en eindkas boven de buffer; capaciteit keert het overschot uit.
    assert (j1["dividend"] == 0) is (grondslag == "beleid")
    assert (j1["eind"]["cash"] > j1["buffer"]) is (grondslag == "beleid")
    data = schema8(rapportinvoer(run))
    brug = data["company_page"]["cash_bridge"]
    assert [(r["sign"], r["name"]) for r in brug["rows"]] == [
        ("", "Beginkas"),
        ("+", "Operationele kasstroom"),
        ("−", "Investeringen"),
        ("+", "Nieuwe schuld"),
        ("−", "Aflossing"),
        ("", "FCFE"),
        ("−", label),
        ("=", "Eindkas"),
        ("", "Buffer"),
    ]
    velden = ("begin", "cfo", "capex", "nieuwe_schuld", "aflossing", "cash_fcfe", "dividend")
    verwacht = [j1[v]["cash"] if v == "begin" else j1[v] for v in velden]
    verwacht += [j1["eind"]["cash"], j1["buffer"]]
    assert [r["value"] for r in brug["rows"]] == [float(w) for w in verwacht]
    p4 = _getekend(monkeypatch, data, "Het bedrijf")
    assert f"− {label} | {dividend}" in p4 and f"= Eindkas | {eindkas}" in p4
    assert f"Basispad van de run (M); grondslag dividend: {voetnoot}." in p4
    andere = "Uitkeerbaar" if grondslag == "beleid" else "Dividend volgens beleid"
    assert andere not in p4


def test_kasbrug_toont_emissie_en_inkoop_alleen_bij_een_bedrag() -> None:
    transactie = {
        "emissie": Aandelentransactie(bedrag=Decimal(10), prijs=Decimal(50)),
        "vrijwillige_inkoop": Aandelentransactie(bedrag=Decimal(4), prijs=Decimal(50)),
    }
    rijen = schema8(rapportinvoer(run_document(jaar1=transactie)))["company_page"]["cash_bridge"]
    namen = {r["name"]: r["value"] for r in rijen["rows"]}
    assert (namen["Emissieopbrengst"], namen["Inkoopcash"]) == (10.0, 4.0)
    rijen = _schema()["company_page"]["cash_bridge"]["rows"]
    assert not {"Emissieopbrengst", "Inkoopcash"} & {r["name"] for r in rijen}


@pytest.mark.parametrize(
    ("jaar1", "soort"),
    [
        # MVP A.12 voorbeeld 5: jaarcash −5 bij buffer 30, en jaarcash 25 bij buffer 30.
        ({"capexratio": Decimal(".15")}, "Financieringstekort"),
        ({"cashcorrectie": Decimal(25)}, "Buffertekort"),
    ],
)
def test_kasbuffer_toont_het_opgeslagen_tekort_met_zijn_soort(
    monkeypatch: pytest.MonkeyPatch, jaar1: dict[str, Any], soort: str
) -> None:
    run: Any = run_document(jaar1=jaar1, buffer="30")
    data = schema8(rapportinvoer(run))
    opening, j1 = data["company_page"]["cash_buffer"]["rows"]
    assert (opening["period"], opening["room"], opening["shortfall_label"]) == (
        "Opening",
        0.0,
        None,
    )
    assert (j1["period"], j1["buffer"], j1["room"]) == ("J1", 30.0, None)
    assert (j1["shortfall_label"], j1["shortfall"]) == (soort, 5.0)
    p4 = _getekend(monkeypatch, data, "Het bedrijf")
    assert f"{soort} 5,0" in p4
    # Zonder tekort staat de bufferruimte er, zonder tekortlabel.
    data = schema8(rapportinvoer(run_document(jaar1={"cashcorrectie": Decimal(20)}, buffer="15")))
    (_, j1) = data["company_page"]["cash_buffer"]["rows"]
    assert (j1["cash"], j1["buffer"], j1["room"], j1["shortfall_label"]) == (20.0, 15.0, 5.0, None)
    assert "tekort" not in _getekend(monkeypatch, data, "Het bedrijf")


def _kasbuffer_getekend(monkeypatch: pytest.MonkeyPatch, data: dict[str, Any]) -> tuple[int, str]:
    """Aantal pagina's en de getekende tekst van p. 4 en de kasbuffervervolgpagina's, in
    tekenvolgorde, als één regel."""
    teksten: list[str] = []
    tekenen = Drawing.text

    def opnemen(self: Any, content: Any, *args: Any, **kwargs: Any) -> float:
        if self.prefix in ("Het bedrijf", "Kasbuffer vervolg") and not kwargs.get("measure"):
            teksten.append(str(content))
        return tekenen(self, content, *args, **kwargs)

    monkeypatch.setattr(Drawing, "text", opnemen)
    pdf = render(data)
    monkeypatch.undo()
    return pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page "), " | ".join(teksten)


def _in_volgorde(tekst: str, delen: list[str]) -> bool:
    plek = 0
    for deel in delen:
        plek = tekst.find(deel, plek)
        if plek < 0:
            return False
        plek += len(deel)
    return True


@pytest.mark.parametrize(("n", "paginas"), [(12, 5), (14, 5), (15, 6), (100, 8)])
def test_kasbuffer_toont_elk_jaar_van_een_lange_modelperiode(
    monkeypatch: pytest.MonkeyPatch, n: int, paginas: int
) -> None:
    """R1-F1, R2-F1, R3-F1: een geldige run met H=1, N jaren en nul kas en buffer toont Opening
    t/m JN in volgorde. Past de tabel op p. 4, dan blijft het rapport vijf pagina's; anders loopt
    ze door op vervolgpagina's na p. 5, met de kolomkoppen en de eenheid herhaald."""
    data = schema8(rapportinvoer(run_document(n=n)))
    rijen = data["company_page"]["cash_buffer"]["rows"]
    jaren = ["Opening", *(f"J{j}" for j in range(1, n + 1))]
    assert [r["period"] for r in rijen] == jaren
    aantal, tekst = _kasbuffer_getekend(monkeypatch, data)
    assert aantal == paginas
    assert _in_volgorde(tekst, [f"{jaar} | 0,0 | 0,0 | 0,0 |" for jaar in jaren])
    vervolg = tekst.count("EUR · jaarultimo · vervolg van p. ")
    assert vervolg == paginas - 5
    assert tekst.count("Jaar | Kas | Buffer | Bufferruimte") == 1 + vervolg
    assert ("vervolg op p. 6" in tekst) is (paginas > 5)


def test_kasbuffer_vervolg_tekent_paginanummers_vanaf_100(monkeypatch: pytest.MonkeyPatch) -> None:
    """R4-F1: een vervolgpagina met nummer 100 of hoger tekent haar volledige paginanummer en
    verwijst naar de vorige en volgende pagina. De vervolgpagina's van N=100 krijgen hier de
    nummers 99-101, zoals bij N=4300 (101 pagina's) zonder 4300 jaren door te rekenen."""
    data = schema8(rapportinvoer(run_document(n=100)))
    tekenen = company.draw_buffer_pages
    monkeypatch.setattr(
        company, "draw_buffer_pages", lambda c, d, rest, first: tekenen(c, d, rest, first + 93)
    )
    aantal, tekst = _kasbuffer_getekend(monkeypatch, data)
    assert aantal == 8
    for deel in (
        "vervolg van p. 4",
        "Vervolg op p. 100.",
        "| 99 |",
        "vervolg van p. 99",
        "Vervolg op p. 101.",
        "| 100 |",
        "vervolg van p. 100",
        "J100 | 0,0 | 0,0 | 0,0 | 101",
    ):
        assert deel in tekst, deel
    assert tekst.endswith("| 101")


def test_kasbuffer_toont_een_breed_tekort_met_label_en_bedrag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R3-F2: H=1, N=2 met in J2 kas -900.000, buffer 900.000 en een financieringstekort van
    900.000 (ongeschaald) toont elke cel volledig op p. 4, binnen vijf pagina's. J2 is
    opgeslagen als financieringstekort met tekort = -kas (MVP A.12); de rest komt uit de
    rekenkern."""
    run: Any = run_document(n=2, buffer="900000")
    _basis(run)["liquiditeit"][2].update(
        cash=Decimal(-900000),
        ruimte=Decimal(-1800000),
        tekort=Decimal(900000),
        soort="financieringstekort",
    )
    data = schema8(rapportinvoer(run))
    assert data["company_page"]["cash_buffer"]["period"] == "EUR · jaarultimo"
    aantal, tekst = _kasbuffer_getekend(monkeypatch, data)
    assert aantal == 5
    assert "J2 | −900000,0 | 900000,0 | Financieringstekort | 900000,0" in tekst
    assert "J1 | 0,0 | 900000,0 | Buffertekort | 900000,0" in tekst


@pytest.mark.parametrize(
    ("beginkas", "eenheid", "getoond"),
    [
        # R1-F2: €2 mrd naast €100 omzet.
        (Decimal(2_000_000_000), "mrd EUR", "2,0"),
        # R2-F2: 999.999,99 haalt op 1 decimaal de mln-grens; net eronder blijft het EUR.
        (Decimal("999999.99"), "mln EUR", "1,0"),
        (Decimal("999999.94"), "EUR", "999999,9"),
    ],
)
def test_kasblokken_tonen_een_grote_beginkas_in_hun_eigen_eenheid(
    monkeypatch: pytest.MonkeyPatch, beginkas: Decimal, eenheid: str, getoond: str
) -> None:
    """Een grote beginkas naast €100 omzet staat kort onder de eenheid van de kasblokken, met
    de eenheid die het afgeronde bedrag vraagt, op vijf pagina's."""
    run: Any = run_document(opening={"cash": beginkas})
    assert _basis(run)["jaren"][0]["begin"]["cash"] == beginkas
    data = schema8(rapportinvoer(run))
    brug, buffer = data["company_page"]["cash_bridge"], data["company_page"]["cash_buffer"]
    assert brug["period"].startswith(f"{eenheid} · J1 vanaf ")
    assert buffer["period"] == f"{eenheid} · jaarultimo"
    tegel = data["cover"]["price_tile"]
    if tegel["v0"] > 10**9:
        # Spec 2 en 5 (#9): ‘V0 €1.818.181.909,09’ buiten de as past niet naast ‘P0 €100,00’;
        # dat is overloop op p. 1. Deze proef gaat over p. 4, dus V0 komt daarna op de as.
        with pytest.raises(ReportError, match=r"Voorpagina.*prijs"):
            render(data)
        tegel.update(v0=100.0, v0_label="V0 €100,00")
    p4 = _getekend(monkeypatch, data, "Het bedrijf")
    assert f"Beginkas | {getoond}" in p4 and f"= Eindkas | {getoond}" in p4
    assert f"Opening | {getoond} | 0,0 | {getoond}" in p4


# ----------------------------------------------------------------- rapport-lacunes


def _koers(dag: date, slot: str) -> PriceObservation:
    return PriceObservation(dag, None, None, None, Decimal(slot), None, None, "EUR")


class _Koersopslag:
    """Alleen de twee leesmethoden van de Evidence-opslag die het koersbereik gebruikt."""

    def __init__(self, *revisies: tuple[PriceObservation, ...]) -> None:
        self.revisies = revisies
        self.notering = uuid4()

    def revisions_with_close(
        self, delivery_id: UUID, anchor: SnapshotSource
    ) -> tuple[tuple[PriceObservation, ...], ...]:
        assert anchor.on_date == date(2026, 11, 20)
        return self.revisies

    def delivery_listing(self, delivery_id: UUID) -> UUID:
        return self.notering


_P0 = SnapshotValue(
    "slotkoers",
    None,
    KOERSDATUM,
    Decimal("34.58"),
    "bedrag_per_aandeel",
    "EUR",
    "bevestigd",
    (SnapshotSource("eodhd", _LEVERING, "2026-11-20.close", Decimal("34.58"), date(2026, 11, 20)),),
    False,
)
_VENSTER = (date(2025, 11, 21), date(2026, 11, 21))


def test_koersbereik_geeft_de_uitersten_van_het_venster_met_de_recentste_gelijke_dag() -> None:
    koersen = (
        _koers(date(2026, 11, 20), "34.58"),
        _koers(date(2026, 9, 1), "36.985"),
        _koers(date(2026, 4, 7), "30.115"),
        _koers(date(2026, 3, 2), "36.985"),  # gelijk hoogste, ouder
        _koers(date(2025, 12, 1), "30.115"),  # gelijk laagste, ouder
        _koers(date(2025, 11, 21), "20"),  # begindag van het venster: erbuiten
        _koers(date(2026, 11, 22), "50"),  # na de koersdatum
    )
    opslag = _Koersopslag(koersen)
    bereik = Evidence(cast(Any, opslag), cast(Any, None)).close_range(_P0, *_VENSTER)
    assert bereik is not None
    assert (bereik.low, bereik.high) == (
        ClosingPrice(date(2026, 4, 7), Decimal("30.115")),
        ClosingPrice(date(2026, 9, 1), Decimal("36.985")),
    )
    assert (str(bereik.delivery_id), bereik.listing_id) == (_LEVERING, opslag.notering)
    invoer = replace(rapportinvoer(), koersbereik=bereik)
    data = schema8(invoer)
    r = data["cover"]["price_range"]
    assert (r["low"], r["high"]) == (30.115, 36.985)
    # Op centen vanuit de Decimal: 30,115 wordt €30,12 (een float gaf €30,11).
    assert (r["low_label"], r["high_label"]) == (
        "laag 7 apr 2026 · €30,12",
        "hoog 1 sep 2026 · €36,99",
    )
    nummer = int(r["label"].rsplit("[", 1)[1].rstrip("]"))
    assert r["label"] == f"slotbereik 12 maanden (F) [{nummer}]"
    assert r["window"] == "22 nov 2025–21 nov 2026"
    assert vindplaatsen_p5(data)[nummer] == "EODHD · 0b2f6c1e · 7 apr 2026–1 sep 2026"
    # De fixture zet P0 €100 op K(q) met een Houden-vlak van 50 eenheden: te smal naast de
    # streep (R6-F1). Met de Ahold-koers en -grenzen past de ladder bij dit slotbereik.
    _ahold_koersladder(data["cover"])
    render(data)


def test_koersbereik_is_een_lacune_zonder_koersen_of_eenduidige_p0_bron() -> None:
    koersen = (_koers(date(2026, 11, 20), "34.58"), _koers(date(2026, 6, 1), "30"))
    anders = (_koers(date(2026, 11, 20), "34.58"), _koers(date(2026, 6, 1), "29"))
    evidence = Evidence(cast(Any, _Koersopslag(koersen, anders)), cast(Any, None))
    # Twee revisies van één levering met dezelfde P0 en verschillende uitersten.
    assert evidence.close_range(_P0, *_VENSTER) is None
    # R1-F1: ook bij dezelfde gedateerde uitersten (30 en 36) is de revisie onherleidbaar
    # als alleen een tussentijdse slotkoers verschilt (32 tegen 33).
    rand = (_koers(date(2026, 6, 1), "30"), _koers(date(2026, 8, 3), "36"))
    gelijk = Evidence(
        cast(
            Any,
            _Koersopslag(
                (koersen[0], *rand, _koers(date(2026, 7, 1), "32")),
                (koersen[0], *rand, _koers(date(2026, 7, 1), "33")),
            ),
        ),
        cast(Any, None),
    )
    assert gelijk.close_range(_P0, *_VENSTER) is None
    evidence = Evidence(cast(Any, _Koersopslag(koersen)), cast(Any, None))
    assert evidence.close_range(_P0, date(2024, 1, 1), date(2024, 12, 31)) is None
    analist = replace(_P0, sources=(replace(_P0.sources[0], source="document"),))
    assert evidence.close_range(analist, *_VENSTER) is None
    assert evidence.close_range(replace(_P0, sources=_P0.sources * 2), *_VENSTER) is None
    assert Evidence(cast(Any, _Koersopslag()), cast(Any, None)).close_range(_P0, *_VENSTER) is None
    data = _schema()
    assert data["cover"]["price_range"] is None
    teksten: list[str] = []
    tekenen = cover.Pen.text

    def opnemen(pen: Any, s: Any, *args: Any, **kwargs: Any) -> float:
        teksten.append(str(s))
        return tekenen(pen, s, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(cover.Pen, "text", opnemen)
        render(data)
    assert "[ontbreekt: koersbereik laatste 12 maanden]" in teksten


def test_controlepunten_tonen_beide_modeldrempels_en_de_zoneomslag() -> None:
    data = _schema()
    pq = data["business_page"]["price_quality_data"]
    omslag = next(g for g in _gevoeligheden(rapportinvoer()) if g["flip"])
    assert pq["watch"] == [
        {
            "when": "elke slotkoers",
            "measure": "slotkoers tegen K(q) (M)",
            "threshold": "op of onder €100,00",
            "chip": "KOPEN",
            "effect": "(M)",
        },
        {
            "when": "elke slotkoers",
            "measure": "slotkoers tegen K(houdgrens) (M)",
            "threshold": "boven €104,76",
            "chip": "VERKOPEN",
            "effect": "(M)",
        },
        {
            "when": "bij een nieuwe analyse",
            "measure": omslag["name"],
            "threshold": omslag["assumption"],
            "chip": omslag["zone"],
            "effect": "(M)",
        },
    ]
    assert pq["watch_reason"] is None
    # Een gevoeligheid zonder zonelabel (financieringsblokkade) is geen controlepunt.
    assert not any(r["measure"] == "Financiering" for r in pq["watch"])
    render(data)
    # Te veel zoneomslagen: de volgtabel past niet en het rapport weigert met de paginanaam.
    pq["watch"] += [pq["watch"][2]] * 8
    with pytest.raises(ReportError, match="Prijs en kwaliteit"):
        render(data)


def test_onbruikbare_grens_en_zone_zonder_label_geven_statusregels_met_lacune(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # R1-F2: een geblokkeerde run met niet-positieve EBITDA én een financieringstekort toont
    # per grens de opgeslagen status met alle opgeslagen redenen.
    data = _schema(ebitda_nul=True)
    pq = data["business_page"]["price_quality_data"]
    redenen = (
        "geblokkeerd: EBITDA niet positief (alle scenario's). "
        "Jaar 1: financieringstekort van 10.0 (alle scenario's)."
    )
    assert [(r["threshold"], r["effect"], "chip" in r) for r in pq["watch"]] == [
        (f"K(q) {redenen}", "geen modeldrempel", False),
        (f"K(houdgrens) {redenen}", "geen modeldrempel", False),
    ]
    assert pq["watch_reason"] == "[ontbreekt: controlepunten]"
    teksten: list[str] = []
    tekenen = price_quality.Pen.text

    def opnemen(pen: Any, s: Any, *args: Any, **kwargs: Any) -> float:
        teksten.append(str(s))
        return tekenen(pen, s, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(price_quality.Pen, "text", opnemen)
        render(data)
    for naam in ("K(q)", "K(houdgrens)"):
        assert f"{naam} {redenen}" in teksten
    assert "[ontbreekt: controlepunten]" in teksten
    # Bruikbare grenzen, maar een modelzone zonder label: de opgeslagen zonestatus en reden.
    run: Any = run_document()
    run["modelzone"] = {"waarde": None, "status": "conditioneel", "redenen": ["Proefreden."]}
    pq = schema8(rapportinvoer(run))["business_page"]["price_quality_data"]
    assert [(r["threshold"], r["effect"], "chip" in r) for r in pq["watch"]] == [
        ("op of onder €100,00", "modelzone conditioneel: Proefreden.", False),
        ("boven €104,76", "modelzone conditioneel: Proefreden.", False),
    ]
    assert pq["watch_reason"] == "[ontbreekt: controlepunten]"


def test_omzetblootstelling_en_deeloordelen_staan_op_p4_met_hun_vindplaats() -> None:
    invoer = rapportinvoer()
    assert invoer.aanbeveling is not None
    regel = invoer.aanbeveling.onderbouwing[0]
    velden = (
        replace(
            regel, veld="omzetblootstelling", tekst="Zestig procent van de omzet komt uit de VS."
        ),
        replace(
            regel,
            veld="deeloordelen",
            tekst="Europa stabiel, de VS herstellen traag.",
            bronnen=regel.bronnen[:1],
        ),
    )
    aanbeveling = replace(invoer.aanbeveling, onderbouwing=(regel, *velden))
    data = schema8(replace(invoer, aanbeveling=aanbeveling))
    samenvatting = data["company_page"]["summary"]["text"]
    vindplaatsen = vindplaatsen_p5(data)
    for veld, naam in zip(velden, ("Omzetblootstelling", "Deeloordelen"), strict=True):
        gevonden = re.search(
            re.escape(f"{naam} (O): {veld.tekst} ") + r"((?:\[\d+\] ?)+)", samenvatting
        )
        assert gevonden, naam
        nummers = [int(n) for n in re.findall(r"\d+", gevonden[1])]
        assert len(nummers) == len(veld.bronnen)
        posities = {invoer.citaten[b.citaat_id].location for b in veld.bronnen}
        assert {vindplaatsen[n].split(" · ")[1] for n in nummers} == posities
    assert "[ontbreekt" not in samenvatting
    render(data)
    # Zonder de velden blijven beide lacunes staan.
    samenvatting = _schema()["company_page"]["summary"]["text"]
    assert "Omzetblootstelling: [ontbreekt: omzetblootstelling]." in samenvatting
    assert "Deeloordelen: [ontbreekt: deeloordelen]." in samenvatting


def test_onderbouwing_aanvaardt_beide_nieuwe_velden_en_weigert_leeg_of_zonder_bron() -> None:
    bron = [{"document_id": str(uuid4()), "positie": 1}]
    delen = check_onderbouwing(
        {
            "omzetblootstelling": {"tekst": "x" * 300, "bronnen": bron},
            "deeloordelen": {"tekst": "Europa stabiel.", "bronnen": bron},
        }
    )
    assert [(d.veld, len(d.tekst), len(d.bronnen)) for d in delen] == [
        ("omzetblootstelling", 300, 1),
        ("deeloordelen", 15, 1),
    ]
    for veld in ("omzetblootstelling", "deeloordelen"):
        for fout in (
            {"tekst": "   ", "bronnen": bron},
            {"tekst": "", "bronnen": bron},
            {"tekst": "x" * 301, "bronnen": bron},
            {"tekst": "Tekst.", "bronnen": []},
        ):
            with pytest.raises(InvalidOnderbouwingError, match=veld):
                check_onderbouwing({veld: fout})


# ----------------------------------------------------------------- rapport-voorpagina


def _met_onderbouwing(uitkomst: str = "HOUDEN", **teksten: str) -> Any:
    """De proefaanbeveling met de gegeven onderbouwingsvelden, elk met de bestaande bronnen."""
    invoer = rapportinvoer(uitkomst=uitkomst)
    assert invoer.aanbeveling is not None
    bronnen = invoer.aanbeveling.onderbouwing[0].bronnen
    regels = tuple(Onderbouwingsregel(cast(Any, veld), t, bronnen) for veld, t in teksten.items())
    return replace(invoer, aanbeveling=replace(invoer.aanbeveling, onderbouwing=regels))


def _p1_teksten(monkeypatch: pytest.MonkeyPatch, data: dict[str, Any]) -> list[tuple[str, float]]:
    """Elke getekende tekst van p. 1 met haar lettergrootte (pagina-eenheden)."""
    teksten: list[tuple[str, float]] = []
    tekenen = cover.Pen.text

    def opnemen(pen: Any, s: Any, *a: Any, **k: Any) -> float:
        if not k.get("measure"):
            teksten.append((str(s), k.get("size", a[3] if len(a) > 3 else 12)))
        return tekenen(pen, s, *a, **k)

    with monkeypatch.context() as patch:
        patch.setattr(cover.Pen, "text", opnemen)
        render(data)
    return teksten


def test_advieslabel_en_onderbouwingskoppen(monkeypatch: pytest.MonkeyPatch) -> None:
    invoer = _met_onderbouwing(
        "AFBOUWEN",
        kwaliteitsoordeel="Sterke winkelmarge: de marge houdt stand. Tweede: deel.",
        kans="Geen kop in deze tekst.",
        risico=("K" * 41) + ": te lange kop.",
        volgmoment="Jaarcijfers 2026: volg de marge.",
    )
    c = schema8(invoer)["cover"]
    assert (c["advice"]["label"], c["advice"]["text"]) == ("ADVIES · O", "Afbouwen")
    assert c["quality"] == "Sterke winkelmarge"
    assert [j["text"] for j in c["judgments"]] == [
        "[ontbreekt: kop]",
        "[ontbreekt: kop]",
        "geen boekjaarkalender\nslotkoers op of onder €100,00 (K(q)) → KOPEN (M)",
    ]
    # Een kop van precies 40 tekens telt nog.
    veertig = _met_onderbouwing(kans=("K" * 40) + ": tekst.")
    assert schema8(veertig)["cover"]["judgments"][0]["text"] == "K" * 40
    getekend = {t for t, _ in _p1_teksten(monkeypatch, schema8(invoer))}
    assert {
        "Afbouwen",
        "Sterke winkelmarge",
        "geen boekjaarkalender",
        "VOLGMOMENT · M",
        "KANS · O",
    } <= getekend
    # ONVOLDOENDE BASIS is een geldig O-label met twee woorden.
    basis = schema8(_met_onderbouwing("ONVOLDOENDE BASIS"))
    assert basis["cover"]["advice"]["text"] == "Onvoldoende basis"
    assert "Onvoldoende basis" in {t for t, _ in _p1_teksten(monkeypatch, basis)}


def test_zonelacune_bij_o_advies_en_zonder_advies() -> None:
    run: Any = run_document()
    run["modelzone"] = {"waarde": None, "status": "conditioneel", "redenen": ["Proefreden."]}
    o = schema8(rapportinvoer(copy.deepcopy(run)))["cover"]
    assert o["interpretation"] == (
        "Modelzone conditioneel: Proefreden. (M) · these (O): Proefthese."
    )
    m = schema8(replace(rapportinvoer(run), aanbeveling=None))
    a = m["cover"]["advice"]
    assert (a["label"], a["text"], a["status"]) == (
        "ADVIES",
        "geen advies",
        "conditioneel: Proefreden.",
    )
    assert m["cover"]["interpretation"] is None
    render(m)


@pytest.mark.parametrize(
    ("koop", "houd", "label"),
    [
        ("0.0004", "-0.12", "buy"),  # 0,04% boven de koopgrens
        ("0.12", "-0.01", "sell"),  # exact 1% onder de houdprijs
        ("0.008", "-0.004", "both"),  # samenvallende grenzen binnen 1%
        ("0.12", "-0.12", None),  # ±12%: geen grenslabel
    ],
)
def test_grenslabel_volgt_de_ongeronde_opgeslagen_afstand(
    monkeypatch: pytest.MonkeyPatch, koop: str, houd: str, label: str | None
) -> None:
    run: Any = run_document()
    for veld, waarde in (("koopgrens", koop), ("houdprijs", houd)):
        run["grensafstanden"][veld] = {
            "waarde": Decimal(waarde),
            "status": "bruikbaar",
            "redenen": [],
        }
    data = schema8(rapportinvoer(run))
    assert data["cover"]["advice"]["boundary"] == label
    tekst = {
        "buy": "op de grens met Kopen",
        "sell": "op de grens met Verkopen",
        "both": "Op beide modelgrenzen",
    }
    getekend = {t for t, _ in _p1_teksten(monkeypatch, data)}
    assert {t for t in tekst.values() if t in getekend} == ({tekst[label]} if label else set())
    # Een onbruikbare afstand telt niet, ook niet bij een waarde binnen 1%.
    run["grensafstanden"]["koopgrens"]["status"] = "conditioneel"
    run["grensafstanden"]["houdprijs"]["status"] = "conditioneel"
    assert schema8(rapportinvoer(run))["cover"]["advice"]["boundary"] is None


@pytest.mark.parametrize(
    ("verlies", "tekst", "soort"),
    [
        ({"waarde": Decimal("0.1234"), "status": "bruikbaar"}, "verlies 12,3%", "loss"),
        ({"waarde": Decimal(0), "status": "bruikbaar"}, "0%", "zero"),
        ({"waarde": Decimal("-0.04"), "status": "bruikbaar"}, "winst 4,0%", "gain"),
        ({"waarde": None, "status": "geblokkeerd", "redenen": ["Proef."]}, "geblokkeerd", "status"),
    ],
)
def test_stresspad_toont_verlies_nul_winst_of_status(
    monkeypatch: pytest.MonkeyPatch, verlies: dict[str, Any], tekst: str, soort: str
) -> None:
    run: Any = run_document()
    run["stress"]["verlies_p0"] = {"redenen": [], **verlies}
    data = schema8(rapportinvoer(run))
    stress = data["cover"]["stress"]
    assert (stress["text"], stress["kind"]) == ("Stresspad Negatief: " + tekst, soort)
    assert stress["text"] in {t for t, _ in _p1_teksten(monkeypatch, data)}


def test_rekenvelden_van_rekenversie_6_op_p1(monkeypatch: pytest.MonkeyPatch) -> None:
    jaren = [
        {
            "jaar": str(j),
            "begin": f"{j}-01-01",
            "einde": f"{j}-12-31",
            "koers": None,
            "waarden": {
                "netto_omzet": Decimal(o),
                "underlying_bedrijfsresultaat": Decimal(u),
                "bedrijfsresultaat_ifrs": Decimal(e),
                "afschrijvingen_amortisatie": Decimal(20),
                "bruto_schuld_zonder_leases": Decimal(100),
                "leaseverplichtingen": Decimal(50),
                "liquide_middelen": Decimal(30),
            },
        }
        for j, o, u, e in ((2023, 900, 36, 30), (2024, 950, 38, 32), (2025, 1000, 40, 30))
    ]
    data = schema8(rapportinvoer(run_document(historie=jaren)))
    c = data["cover"]
    marges = c["margins"]["rows"]
    assert [r["year"] for r in marges] == ["2023", "2024", "2025"]
    assert marges[-1]["underlying"] == pytest.approx(0.04)
    assert marges[-1]["reported"] == pytest.approx(0.03)
    # De laatste drie afgesloten boekjaren; het runsnapshot kent alleen netto-omzet 2025, dus
    # 2023 en 2024 zijn een lacune. De groei komt uit de run.
    omzet = c["revenue"]["rows"]
    assert [(r["year"], r["label"], r["growth_label"]) for r in omzet] == [
        ("2023", "[ontbreekt: omzet]", "—"),
        ("2024", "[ontbreekt: omzet]", "+5,6%"),
        ("2025", "1000,0", "+5,3%"),
    ]
    assert omzet[0]["refs"] == omzet[1]["refs"] == [] and omzet[2]["refs"]
    kas, schuld = c["key_figures"]
    assert kas["value"] == "0,0%" and kas["label"].startswith("kasrendement J1")
    assert schuld["value"] == "2,4×"  # (100 + 50 − 30) / (30 + 20)
    assert schuld["label"] == "nettoschuld incl. leases / EBITDA 2025 (M)"
    getekend = " | ".join(t for t, _ in _p1_teksten(monkeypatch, data))
    for tekst in ("4,0", "3,0", "+5,3%", "2,4×", "2025", "[ontbreekt: omzet]"):
        assert tekst in getekend
    assert data["business_page"]["price_quality_data"]["footnote"].startswith(
        "F = snapshot van de run, M = run (rekenversie 6)"
    )


def test_v5_run_blijft_rapporteerbaar_met_niet_in_deze_versie(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run: Any = run_document(
        historie=[
            {
                "jaar": "2025",
                "begin": "2025-01-01",
                "einde": "2025-12-31",
                "koers": None,
                "waarden": {"netto_omzet": Decimal(1000), "bedrijfsresultaat_ifrs": Decimal(30)},
            }
        ]
    )
    # Een v5-run kent de vier rekenvelden niet.
    run.pop("kasrendement_j1")
    for jaar in run["historie"]["boekjaren"]:
        for veld in ("underlying_marge", "omzetgroei", "nettoschuld_ebitda"):
            jaar["maatstaven"].pop(veld)
    invoer = rapportinvoer(run)
    invoer = replace(invoer, run=replace(invoer.run, calculation_version=5))
    data = schema8(invoer)
    c = data["cover"]
    assert [k["status"] for k in c["key_figures"]] == ["niet in deze versie"] * 2
    assert c["margins"]["notes"] == [["underlying 2025: niet in deze versie"] * 2]
    assert c["revenue"]["notes"] == [["groei 2025: niet in deze versie"] * 2]
    getekend = " | ".join(t for t, _ in _p1_teksten(monkeypatch, data))
    assert getekend.count("niet in deze versie") == 4
    assert "rekenversie 5" in data["business_page"]["price_quality_data"]["footnote"]
    assert "rekenversie 5" in data["confidence_page"]["valuation_view"]["footnote"]

    # Zonder afgesloten boekjaar tonen ook de drie boekjaarvelden ‘niet in deze versie’.
    run = run_document()
    run.pop("kasrendement_j1")
    invoer = rapportinvoer(run)
    data = schema8(replace(invoer, run=replace(invoer.run, calculation_version=5)))
    c = data["cover"]
    assert [k["status"] for k in c["key_figures"]] == ["niet in deze versie"] * 2
    assert "underlying: niet in deze versie" in c["margins"]["reason"]
    assert "groei: niet in deze versie" in c["revenue"]["reason"]
    getekend = " | ".join(t for t, _ in _p1_teksten(monkeypatch, data))
    assert getekend.count("niet in deze versie") == 4


def test_naam_van_200_tekens_weigert_met_voorpagina() -> None:
    invoer = rapportinvoer()
    lang = "Koninklijke Proefmaatschappij voor Voedingsmiddelen en Supermarkten Nederland NV"
    render(schema8(replace(invoer, security=replace(invoer.security, name=lang))))
    naam = ("Proefmaatschappij " * 12)[:200]
    with pytest.raises(ReportError, match="Voorpagina"):
        render(schema8(replace(invoer, security=replace(invoer.security, name=naam))))


def test_elke_tekst_op_p1_is_minstens_11_5_eenheden(monkeypatch: pytest.MonkeyPatch) -> None:
    teksten = _p1_teksten(monkeypatch, _schema())
    assert teksten and min(size for _, size in teksten) >= 11.5  # 7,6 pt na schaling
    assert 11.5 * 595.27 / 900 >= 7.5
    with pytest.raises(ValueError, match="kleiner dan 11,5"):
        cover.Pen().text("klein", 40, 40, 100, 11, measure=True)


def _curveproef(*, passend: bool, q_status: str = "bruikbaar") -> dict[str, Any]:
    """De rapportproef met curvepunten (koers/FCFE); zonder passende grondslag wijkt de
    noemer op H af van de basisverkoop."""
    run: Any = run_document(verkoopmaatstaf="p_fcfe", q=".08")
    run["p_fcfe_toets"]["multiple"] = 17
    # De modelmultiple ligt op de curve: de gewogen IRR is die van het curvepunt 22×.
    run["gewogen"]["irr"] = {"waarde": Decimal(".10"), "status": "bruikbaar", "redenen": []}
    grondslag = run["_opgelost"]["aanvullend"]["waarderingsbasis"]
    grondslag.update(
        maatstaf_op_h=Decimal("5" if passend else "7"),
        netto_brug_op_h={"basis": Decimal(5)},
        historische_band={"maatstaf": "P/FCFE", "laag": 12, "hoog": 18},
    )
    run["waardering"]["curve"].update(
        status="bruikbaar",
        historische_band={"status": "bruikbaar", "laag": 12, "hoog": 18},
        domein=[12, 24],
        ankers={
            naam: {
                "waarde": w,
                "status": status,
                "redenen": [] if status == "bruikbaar" else ["Buffertekort in Negatief."],
            }
            for naam, w, status in (
                ("model", 22, "bruikbaar"),
                ("q", 19, q_status),
                ("houdgrens", 15, "bruikbaar"),
            )
        },
        punten=[
            {"multiple": x, "irr": {"waarde": rendement, "status": "bruikbaar"}}
            for x, rendement in ((12, ".02"), (15, ".05"), (19, ".08"), (22, ".10"), (24, ".11"))
        ],
    )
    return schema8(rapportinvoer(run))


def test_omslagmultiples_op_p1_en_p3_volgen_de_curvegrondslag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = _curveproef(passend=True)
    omslag = data["cover"]["omslag"]
    curve = data["confidence_page"]["valuation_view"]["curve"]
    assert omslag["metric"] == curve["metric_label"] == "koers/FCFE"
    assert (
        (omslag["model"], omslag["required"], omslag["hold"], omslag["now"])
        == (
            curve["multiple"]["model"],
            curve["multiple"]["required"],
            curve["multiple"]["hold"],
            curve["multiple"]["now"],
        )
        == (22, 19, 15, 17)
    )
    p1 = " | ".join(t for t, _ in _p1_teksten(monkeypatch, data))
    for tekst in (
        "koers/FCFE over 1 jaar",
        "model 22,0×",
        "Kopen vanaf 19,0×",
        "Verkopen onder 15,0×",
    ):
        assert tekst in p1
    p3 = _getekend(monkeypatch, data, "Pagina 3")
    assert "nu koers/FCFE 17" in p3 and "Gewogen norm" not in p3
    assert "modelzone KOPEN ≥ koers/FCFE 19" in p3 and "historie koers/FCFE 12" in p3

    afwijkend = _curveproef(passend=False)
    omslag = afwijkend["cover"]["omslag"]
    curve = afwijkend["confidence_page"]["valuation_view"]["curve"]
    assert curve["points"] == [] and curve["multiple"]["model"] is None
    assert "model" not in omslag and omslag["reason"] == " ".join(curve["limitations"])
    assert "[ontbreekt: curve]" in omslag["reason"]
    p1 = " | ".join(t for t, _ in _p1_teksten(monkeypatch, afwijkend))
    assert omslag["reason"] in p1 and "Kopen vanaf" not in p1
    p3 = _getekend(monkeypatch, afwijkend, "Pagina 3")
    assert "[ontbreekt: curve]" in p3 and "modelzone KOPEN ≥" not in p3, p3
    # R8-F1: beide volledige PDF's met actieve koersladder; P0 €100, K(q) €50,93: KOPEN en
    # HOUDEN passen niet in hun vlak en staan boven of onder de zonebalk.
    for proef in (data, afwijkend):
        assert (proef["cover"]["zones"]["buy_label"], proef["cover"]["zones"]["sell_label"]) == (
            "€50,93",
            "€52,38",
        )
        verbindingen: list[tuple[float, float, float, float]] = []
        teksten, _, _ = _p1_opname(monkeypatch, proef, verbindingen)
        plek = _zonelabels(proef, teksten, verbindingen)
        assert {label for label, (*_, y) in plek.items() if y != 348} == {"KOPEN", "HOUDEN"}


def test_onbruikbaar_curveanker_toont_status_zonder_tick_op_p1(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = _curveproef(passend=True, q_status="conditioneel")
    omslag = data["cover"]["omslag"]
    assert (omslag["model"], omslag["required"], omslag["hold"]) == (22, None, 15)
    assert omslag["anchor_status"] == ["Kopen vanaf: conditioneel: Buffertekort in Negatief."]
    p1 = " | ".join(t for t, _ in _p1_teksten(monkeypatch, data))
    assert "Kopen vanaf: conditioneel: Buffertekort in Negatief." in p1
    assert "Kopen vanaf 19,0×" not in p1 and "Verkopen onder 15,0×" in p1
    ticks: list[float] = []
    teken = cover.tick

    def tellen(p: Any, x: float, y: float, kleur: str) -> None:
        ticks.append(x)
        teken(p, x, y, kleur)

    monkeypatch.setattr(cover, "tick", tellen)
    render(data)
    # #19b ligt rechts van x 474: alleen de houdgrens-tick; de q-tick vervalt.
    assert len([x for x in ticks if x >= 474]) == 1


def test_margelabels_overlappen_niet_en_weigeren_bij_overloop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    jaren = [
        {
            "jaar": str(j),
            "begin": f"{j}-01-01",
            "einde": f"{j}-12-31",
            "koers": None,
            "waarden": {
                "netto_omzet": Decimal(1000),
                "underlying_bedrijfsresultaat": Decimal(120),
                "bedrijfsresultaat_ifrs": Decimal(120),
            },
        }
        for j in (2023, 2024, 2025)
    ]
    data = schema8(rapportinvoer(run_document(historie=jaren)))
    assert all(
        r["underlying"] == r["reported"] == pytest.approx(0.12)
        for r in data["cover"]["margins"]["rows"]
    )
    vakken: list[tuple[float, float, float]] = []
    tekenen = cover.Pen.text

    def opnemen(pen: Any, s: Any, x: float, y: float, w: float, *a: Any, **k: Any) -> float:
        if s == "12,0" and not k.get("measure"):
            vakken.append((x, y, w))
        return tekenen(pen, s, x, y, w, *a, **k)

    monkeypatch.setattr(cover.Pen, "text", opnemen)
    render(data)
    assert len(vakken) == 6
    for i, (x, y, w) in enumerate(vakken):
        for xx, yy, ww in vakken[i + 1 :]:
            assert not (x < xx + ww and xx < x + w and abs(y - yy) < 14), (x, y, xx, yy)
    # Labels die ook na verschuiven niet passen: de weigering met ‘Voorpagina’.
    breed: list[list[tuple[float | None, str, str]]] = [[(0.12, "−12,0 [10] [11]", "#000")] * 2] * 3
    with pytest.raises(ValueError, match="Voorpagina"):
        cover._bars(cover.Pen(), 474, 176, 534, 566, breed, 16, ceiling=516)


def test_omslag_zonder_aswaarden_toont_ankerstatussen_zonder_as(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Passende EV/EBITDA-curve, drie conditionele ankers, geen huidige of historische multiple.
    run: Any = run_document(verkoopmaatstaf="ev_ebitda")
    run["_opgelost"]["aanvullend"]["waarderingsbasis"]["netto_brug_op_h"]["basis"] = Decimal(-26)
    for naam, waarde in (("model", 7), ("q", 5), ("houdgrens", 4)):
        run["waardering"]["curve"]["ankers"][naam] = {
            "waarde": Decimal(waarde),
            "status": "conditioneel",
            "redenen": ["Buffertekort in Negatief."],
        }
    data = schema8(rapportinvoer(run))
    omslag = data["cover"]["omslag"]
    assert omslag["metric"] == "EV/EBITDA" and omslag["now"] is None and omslag["band"] == []
    assert (omslag["model"], omslag["required"], omslag["hold"]) == (None, None, None)
    sporen: list[float] = []
    teken = cover.track

    def tellen(p: Any, x: float, y: float, w: float) -> None:
        sporen.append(y)
        teken(p, x, y, w)

    monkeypatch.setattr(cover, "track", tellen)
    monkeypatch.setattr(cover, "tick", lambda _p, _x, y, _k: sporen.append(y))
    p1 = " | ".join(t for t, _ in _p1_teksten(monkeypatch, data))
    for tekst in ("model", "Kopen vanaf", "Verkopen onder"):
        assert f"{tekst}: conditioneel: Buffertekort in Negatief." in p1
    # #19b (spoor op y 876) heeft geen spoor en geen tick; de PDF ontstaat.
    assert sporen and 876 not in sporen
    assert render(data).startswith(b"%PDF")


def _ahold_koersladder(d: dict[str, Any]) -> None:
    """Koers, zonegrenzen en V0 van de gemelde Ahold-run (acceptatielog run 231) op p. 1."""
    d.update(price=34.58, price_label="€34,58", required_return=0.036)
    d["zones"].update(
        buy=34.75256411088229,
        sell=36.48566077014604,
        equal=False,
        buy_label="€34,75",
        sell_label="€36,49",
    )
    d["price_tile"]["v0"] = 50.33774661921639


def _ahold_p1(laag: float) -> dict[str, Any]:
    """P. 1 met de gemelde Ahold-waarden (acceptatielog run 231): koers/FCFE zonder historie."""
    run: Any = run_document(verkoopmaatstaf="ev_ebitda")
    run["_opgelost"]["aanvullend"]["waarderingsbasis"]["netto_brug_op_h"]["basis"] = Decimal(-26)
    data = schema8(rapportinvoer(run))
    d = data["cover"]
    _ahold_koersladder(d)
    d["price_range"] = {
        "low": laag,
        "high": 37.9,
        "low_label": f"laag €{laag:.2f}".replace(".", ","),
        "high_label": "hoog 37,90",
        "label": "slotbereik 12 maanden (F) [1]",
    }
    for r, irr in zip(d["scenarios"], (-0.245027, -0.0026007, 0.071239, 0.1277033), strict=True):
        r["irr"] = irr
    d["weighted"] = {"irr": 0.037861235551333, "label": "gewogen 3,8%"}
    return data


def _p1_opname(
    monkeypatch: pytest.MonkeyPatch,
    data: dict[str, Any],
    verbindingen: list[tuple[float, float, float, float]] | None = None,
) -> tuple[list[tuple[str, float, float, float]], list[tuple[float, float, float, float]], float]:
    """Render p. 1 en geef teksten (tekst, x, y, b), verticale lijnen (x, y0, y1, dikte) en de x
    van de ruit (#18b); `verbindingen` krijgt elke lijn (x, y, xx, yy) in de koersladder."""
    teksten: list[tuple[str, float, float, float]] = []
    lijnen: list[tuple[float, float, float, float]] = []
    ruit: list[float] = []
    tekst, lijn, diamond = cover.Pen.text, cover.Pen.line, cover.Pen.diamond

    def opnemen(pen: Any, s: Any, x: float, y: float, w: float, *a: Any, **k: Any) -> float:
        if not k.get("measure"):
            teksten.append((str(s), x, y, w))
        return tekst(pen, s, x, y, w, *a, **k)

    def lijn_opnemen(pen: Any, x: float, y: float, xx: float, yy: float, *a: Any, **k: Any) -> None:
        if verbindingen is not None and min(y, yy) >= 318 and max(y, yy) <= 394:
            verbindingen.append((x, y, xx, yy))
        elif x == xx:  # dikte: vijfde positionele argument of `lw`, standaard 1
            lijnen.append((x, y, yy, a[1] if len(a) > 1 else k.get("lw", 1)))
        lijn(pen, x, y, xx, yy, *a, **k)

    def ruit_opnemen(pen: Any, x: float, y: float, size: float, color: str) -> None:
        ruit.append(x)
        diamond(pen, x, y, size, color)

    monkeypatch.setattr(cover.Pen, "text", opnemen)
    monkeypatch.setattr(cover.Pen, "line", lijn_opnemen)
    monkeypatch.setattr(cover.Pen, "diamond", ruit_opnemen)
    assert render(data).startswith(b"%PDF")
    return teksten, lijnen, ruit[0]


def _gewogen_label_vrij(
    teksten: list[tuple[str, float, float, float]],
    lijnen: list[tuple[float, float, float, float]],
    ruit: float,
    label: str,
) -> tuple[float, float]:
    """#18b: het hele label staat op één regel in de kaart na de titel, vrij van ruit, nullijn
    en eislijn; gemeten met de werkelijke tekstbreedte."""
    _, gx, gy, gw = next(t for t in teksten if t[0] == label)
    _, tx, _, _ = next(t for t in teksten if t[0] == "Gewogen" and t[2] == gy)
    assert gw == pytest.approx(cover.ink(label, 12, True)), gw
    assert cover.Pen().text(label, gx, gy, gw, 12, True, maxh=99, measure=True) == 12 * 1.2
    assert tx + cover.ink("Gewogen", 12, True) <= gx and gx + gw <= 426, (gx, gx + gw)
    assert gx >= ruit + 6 or gx + gw <= ruit - 6, (ruit, gx, gx + gw)
    for x, y0, y1, dikte in lijnen:
        if y0 <= gy <= y1:
            assert gx >= x + dikte / 2 or gx + gw <= x - dikte / 2, (x, gx, gx + gw)
    return gx, gx + gw


def _zonelabels(
    data: dict[str, Any],
    teksten: list[tuple[str, float, float, float]],
    verbindingen: list[tuple[float, float, float, float]] | None = None,
) -> dict[str, tuple[float, float, float]]:
    """#13/#14 (spec 2): elk zichtbaar zonevlak draagt zijn label één keer, op één regel. Past
    het leesbaar in het eigen vlak naast de volledige koersstreep (4 breed), dan staat het daar
    op y 348. Anders staat het direct boven (y 318) of onder (y 380) de zonebalk, vrij van de
    andere labels in die rij, met een korte verbindingslijn naar zijn vlak. Geeft per label
    (x, x + b, y)."""
    d = data["cover"]
    lo, hi = cover._axis(d)

    def xx(v: float) -> float:
        return 40 + 820 * (min(max(v, lo), hi) - lo) / (hi - lo)

    a, streep = xx(d["zones"]["buy"]), xx(d["price"])
    b = a if d["zones"]["equal"] else xx(d["zones"]["sell"])
    vlakken = {"KOPEN": (40, a), "HOUDEN": (a, b), "VERKOPEN": (b, 860)}
    plek = {}
    for label, (va, vb) in vlakken.items():
        gevonden = [t for t in teksten if t[0] == label]
        if vb <= va:
            assert not gevonden, label
            continue
        ((_, x, y, w),) = gevonden
        assert cover.Pen().text(label, x, y, w, cover.MIN_SIZE, True, maxh=99, measure=True) < 16
        lw = cover.ink(label, cover.MIN_SIZE, True)
        vrij = max(streep - 2 - va, vb - streep - 2) if va < streep < vb else vb - va
        if y == 348:
            assert w == pytest.approx(lw), (label, w)
            assert va <= x and x + w <= vb, (label, va, x, x + w, vb)
            assert x + w <= streep - 2 or x >= streep + 2, (label, x, x + w, streep)
        else:
            assert y in {318, 380} and lw > vrij - 4, (label, y, lw, vrij)  # past niet in het vlak
            rij = sorted((tx, tx + tw) for _, tx, ty, tw in teksten if ty == y)
            assert all(r[1] <= s[0] for r, s in itertools.pairwise(rij)), (label, rij)
            if verbindingen is not None:
                rand, kant = (338, 332) if y == 318 else (372, 380)
                lijn = [
                    v
                    for v in verbindingen
                    if {v[1], v[3]} == {rand, kant}
                    and va <= (v[0] if v[1] == rand else v[2]) <= vb
                    and x <= (v[0] if v[1] == kant else v[2]) <= x + w
                ]
                assert len(lijn) == 1, (label, verbindingen)
        plek[label] = (x, x + w, y)
    return plek


def test_ahold_p1_houden_gewogen_label_en_historie_een_keer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ahold met slotbereik vanaf €30,60: Houden-vlak x 245,1 tot 306,9; streep in KOPEN."""
    data = _ahold_p1(30.6)
    teksten, lijnen, ruit = _p1_opname(monkeypatch, data)
    plek = _zonelabels(data, teksten)
    lo, hi = cover._axis(data["cover"])
    a, b = (40 + 820 * (v - lo) / (hi - lo) for v in (34.75256411088229, 36.48566077014604))
    hx, hx2, _ = plek["HOUDEN"]
    assert abs((hx + hx2) / 2 - (a + b) / 2) < 0.01, (hx, hx2, a, b)  # gecentreerd
    rij = sorted((x, x + w) for s, x, y, w in teksten if y == 318)
    assert all(r[1] <= s[0] for r, s in itertools.pairwise(rij)), rij
    _gewogen_label_vrij(teksten, lijnen, ruit, "gewogen 3,8%")
    # P1-F3: de historielacune één keer; de overige curvelacune blijft.
    onderschrift = [t[0] for t in teksten if t[1] == 474 and t[2] >= 858]
    assert onderschrift == ["eigen historie [ontbreekt: historie] · [ontbreekt: nu]"]


def test_ahold_slotbereik_vanaf_24_op_de_koersas_van_11(monkeypatch: pytest.MonkeyPatch) -> None:
    """R7-F1: V0 (€50,34) verlengt de as niet. As €23 tot €39; Houden-vlak 88,8 breed, PDF."""
    data = _ahold_p1(24.0)
    assert cover._axis(data["cover"]) == (23.0, 39.0)
    teksten, _, _ = _p1_opname(monkeypatch, data)
    assert set(_zonelabels(data, teksten)) == {"KOPEN", "HOUDEN", "VERKOPEN"}


def test_gewogen_nul_op_de_nullijn_krijgt_een_vrije_plek(monkeypatch: pytest.MonkeyPatch) -> None:
    """R4-F2: P0 €100, eis 2%, houdgrens 1% en gewogen IRR 0%: ruit op de nullijn."""
    data = schema8(rapportinvoer(run_document(q=".02", houdgrens=".01", verkoop="100")))
    assert data["cover"]["weighted"]["irr"] == 0
    teksten, lijnen, ruit = _p1_opname(monkeypatch, data)
    _gewogen_label_vrij(teksten, lijnen, ruit, "gewogen 0,0%")
    _zonelabels(data, teksten)


def test_gewogen_label_zonder_vrije_plek_weigert_met_voorpagina() -> None:
    assert cover._free_left(150, 250, [(200, 12), (190, 1), (210, 2)], 164, 426) is None
    data = _gewogen_krap((-0.013, 0.055, 0.10, 0.21), "gewogen 8,8%")
    data["cover"]["weighted"]["label"] = "gewogen 8,8% " * 4
    with pytest.raises(ReportError, match=r"Voorpagina.*gewogen rendement"):
        render(data)


def _gewogen_krap(irrs: tuple[float, ...], label: str) -> dict[str, Any]:
    """P0 €100, eis 16,5% en vier gelijkgewogen scenario-IRRs; gewogen = hun gemiddelde."""
    data = schema8(rapportinvoer(run_document(q=".165")))
    for r, irr in zip(data["cover"]["scenarios"], irrs, strict=True):
        assert r["label"].endswith("· 25%"), r["label"]  # gelijk gewogen
        r["irr"] = irr
    data["cover"]["weighted"] = {"irr": sum(irrs) / 4, "label": label}
    return data


@pytest.mark.parametrize(
    ("irrs", "label"),
    [
        ((-0.010, 0.042, 0.10, 0.21), "gewogen 8,6%"),  # R6-F2
        ((-0.013, 0.055, 0.10, 0.21), "gewogen 8,8%"),  # R5-F2
    ],
)
def test_gewogen_label_past_krap_tussen_titel_en_nullijn(
    monkeypatch: pytest.MonkeyPatch, irrs: tuple[float, ...], label: str
) -> None:
    """R5-F2, R6-F2: met speling past het label nergens; op de werkelijke tekstbreedte en de
    werkelijke grenzen van titel, lijnen en ruit wel, direct links van de nullijn."""
    teksten, lijnen, ruit = _p1_opname(monkeypatch, _gewogen_krap(irrs, label))
    gx, eind = _gewogen_label_vrij(teksten, lijnen, ruit, label)
    nullijn = min(x for x, *_ in lijnen)
    assert eind <= nullijn - 0.5 < ruit, (gx, eind, nullijn, ruit)


@pytest.mark.parametrize(
    ("q", "houdgrens", "laag", "hoog", "koersas"),
    [
        (".07", ".05", None, None, None),  # R5-F1
        (".063", ".053", None, None, (97.0, 103.0)),  # R6-F1: V0 €90,91 verlengt de as niet
        (".05", ".0412", 92.5, 100.0, (90.0, 104.0)),  # R7-F1
    ],
)
def test_zonelabel_in_eigen_vlak_naast_de_koersstreep(  # noqa: PLR0913, PLR0917 — tabel
    monkeypatch: pytest.MonkeyPatch,
    q: str,
    houdgrens: str,
    laag: float | None,
    hoog: float | None,
    koersas: tuple[float, float] | None,
) -> None:
    """P0 €100, verkoopprijs €106: elk zonelabel staat naast de streep in zijn vlak, op de
    koersas van #11; prijstegel #9 gebruikt dezelfde as."""
    data = schema8(rapportinvoer(run_document(q=q, houdgrens=houdgrens, verkoop="106")))
    d = data["cover"]
    if laag is not None:
        d["price_range"] = {
            "low": laag,
            "high": hoog,
            "low_label": "laag €92,50",
            "high_label": "hoog €100,00",
            "label": "slotbereik 12 maanden (F) [1]",
        }
    if koersas is not None:
        assert cover._axis(d) == koersas
    stippen: list[float] = []
    dot = cover.Pen.dot

    def stip(pen: Any, x: float, y: float, r: float, color: str) -> None:
        if y == 197:  # #9
            stippen.append(x)
        dot(pen, x, y, r, color)

    monkeypatch.setattr(cover.Pen, "dot", stip)
    teksten, _, _ = _p1_opname(monkeypatch, data)
    assert set(_zonelabels(data, teksten)) == {"KOPEN", "HOUDEN", "VERKOPEN"}
    lo, hi = cover._axis(d)
    v0 = d["price_tile"]["v0"]
    a0 = 688 + 14 * (v0 < lo)  # buiten de as: V0 op de spoorrand, de as wijkt 14 in
    p0 = a0 + (156 - 14 * (v0 < lo)) * (100 - lo) / (hi - lo)
    v0x = 688 if v0 < lo else a0 + 156 * (v0 - lo) / (hi - lo)
    assert sorted(stippen) == pytest.approx(sorted([v0x, p0]))


def _met_slotbereik(d: dict[str, Any], laag: float, hoog: float) -> None:
    d["price_range"] = {
        "low": laag,
        "high": hoog,
        "low_label": f"laag €{laag:.2f}",
        "high_label": f"hoog €{hoog:.2f}",
        "label": "slotbereik 12 maanden (F) [1]",
    }


def _ladderproef(q: str, houdgrens: str, verkoop: str = "106") -> dict[str, Any]:
    return schema8(rapportinvoer(run_document(q=q, houdgrens=houdgrens, verkoop=verkoop)))


@pytest.mark.parametrize(
    ("zones", "bereik", "buiten"),
    [
        # As €97–€103: Houden-vlak 68,3 breed, naast de streep 25,3 en 39,0 vrij.
        ((99.8, 100.3), None, {"HOUDEN"}),
        # As €98–€164: KOPEN-vlak 62,1 breed, naast de streep 22,8 en 35,3 vrij.
        ((103.0, 150.0), (100.0, 160.0), {"KOPEN"}),
        ((50.0, 106.0), (60.0, 120.0), {"KOPEN"}),  # KOPEN-eindvlak 11,1 breed
        ((60.0, 108.0), (50.0, 100.0), {"VERKOPEN"}),  # VERKOPEN-eindvlak 39,7 breed
        # R8-F1: curveproef zonder slotbereik, P0 €100, K(q) €50,93, houdprijs €52,38.
        ((50.93, 52.38), None, {"KOPEN", "HOUDEN"}),
        # R8-F3: terugvalproef, verhouding P0 €50, K(q) €75,13, houdprijs €86,38 (× 2).
        ((150.26, 172.76), None, {"VERKOPEN"}),
    ],
)
def test_zonelabel_zonder_plek_in_vlak_staat_boven_of_onder_de_balk(
    monkeypatch: pytest.MonkeyPatch,
    zones: tuple[float, float],
    bereik: tuple[float, float] | None,
    buiten: set[str],
) -> None:
    """Spec 2, #13: past een zonelabel niet leesbaar in zijn vlak naast de koersstreep, dan
    staat het direct boven of onder de zonebalk, met een korte verbindingslijn; PDF."""
    data = _ladderproef(".063", ".053")
    d = data["cover"]
    if bereik is not None:
        _met_slotbereik(d, *bereik)
    d["zones"].update(
        buy=zones[0], buy_label=f"€{zones[0]:.2f}", sell=zones[1], sell_label=f"€{zones[1]:.2f}"
    )
    verbindingen: list[tuple[float, float, float, float]] = []
    teksten, _, _ = _p1_opname(monkeypatch, data, verbindingen)
    plek = _zonelabels(data, teksten, verbindingen)
    assert {label for label, (_, _, y) in plek.items() if y != 348} == buiten, plek
    assert len(verbindingen) == len(buiten), verbindingen


def test_zonelabels_kiezen_elk_hun_eigen_rij(monkeypatch: pytest.MonkeyPatch) -> None:
    """R9-F1, spec 2 (#13): P0 €100, verkoopprijs €104, eis 8,4%, houdgrens 8,3%, slotbereik
    €100 tot €130. Boven en onder samen past niet voor KOPEN en HOUDEN; KOPEN staat boven en HOUDEN
    direct onder zijn zone, gecentreerd, in plaats van 73,7 eenheden verschoven boven de balk."""
    data = _ladderproef(".084", ".083", "104")
    _met_slotbereik(data["cover"], 100.0, 130.0)
    verbindingen: list[tuple[float, float, float, float]] = []
    teksten, _, _ = _p1_opname(monkeypatch, data, verbindingen)
    plek = _zonelabels(data, teksten, verbindingen)
    lo, hi = cover._axis(data["cover"])
    a, b = (
        40 + 820 * (v - lo) / (hi - lo)
        for v in (data["cover"]["zones"][k] for k in ("buy", "sell"))
    )
    hx, hx2, hy = plek["HOUDEN"]
    assert hy == 380 and (hx + hx2) / 2 == pytest.approx((a + b) / 2), plek
    assert plek["KOPEN"][2] == 318 and len(verbindingen) == 2, plek


def test_zonelabel_zonder_leesbare_plek_weigert_met_voorpagina() -> None:
    """Spec 5: past een zonelabel niet in zijn vlak en ook niet boven of onder de balk, dan
    HTTP 409 met "Voorpagina" (ReportError), zonder PDF."""
    data = _ladderproef(".063", ".053")
    d = data["cover"]
    # As €98–€164: KOPEN-vlak 31,1 breed met de streep erin; ‘nu €100,00’ begint op x 40, dus
    # onder de balk is links geen ruimte. Boven vullen twee lange grenslabels de rij.
    _met_slotbereik(d, 100.0, 160.0)
    lang = "K" * 48
    d["zones"].update(buy=100.5, buy_label=lang, sell=150.0, sell_label=lang)
    assert 2 * cover.width(lang, cover.MIN_SIZE, True) + 6 <= 820  # zonder KOPEN past de rij
    with pytest.raises(ReportError, match=r"Voorpagina.*zone KOPEN"):
        render(data)
    d["zones"].update(sell_label="€150,00")  # boven de balk is weer plek: PDF
    assert render(data).startswith(b"%PDF")


def test_v0_buiten_de_koersas_staat_op_de_spoorrand_met_pijl(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R8-F2, spec 2 (#9, #11): P0 €100, V0 €90,91, slotbereik €100 tot €130; as €98 tot €133.
    V0 staat als stip op de linker spoorrand met een pijl naar buiten en "V0 €90,91"; P0 houdt zijn
    plaats op de as. Stippen en labels raken elkaar niet."""
    data = _ladderproef(".063", ".053")
    d = data["cover"]
    _met_slotbereik(d, 100.0, 130.0)
    d["zones"].update(buy=101.0, buy_label="€101,00", sell=120.0, sell_label="€120,00")
    assert d["price_tile"]["v0"] < 98 and cover._axis(d) == (98.0, 133.0)
    stippen: list[tuple[float, str]] = []
    pijlen: list[tuple[float, int]] = []
    dot, arrow = cover.Pen.dot, cover.Pen.arrow

    def stip(pen: Any, x: float, y: float, r: float, color: str) -> None:
        if y == 197:
            stippen.append((x, color))
        dot(pen, x, y, r, color)

    def pijl(pen: Any, x: float, y: float, richting: int, color: str) -> None:
        pijlen.append((x, richting))
        arrow(pen, x, y, richting, color)

    monkeypatch.setattr(cover.Pen, "dot", stip)
    monkeypatch.setattr(cover.Pen, "arrow", pijl)
    teksten, _, _ = _p1_opname(monkeypatch, data)
    (v0x, _), (p0x, _) = sorted(stippen)
    assert v0x == 688 and p0x == pytest.approx(702 + 142 * 2 / 35)
    assert p0x - v0x >= 12 + 1, (v0x, p0x)  # diameter 12: de stippen raken elkaar niet
    assert pijlen == [(680, -1)]  # basis links van de stip, punt op 674, binnen de kaart (672)
    rij = sorted((x, x + w, t) for t, x, y, w in teksten if y == 206)
    assert [t for *_, t in rij] == ["V0 €90,91", "P0 €100,00"]
    assert rij[0][1] + 6 <= rij[1][0] and rij[0][0] >= 680 and rij[1][1] <= 852, rij
    # Rechts: V0 boven de as krijgt een pijl naar rechts op de rechter spoorrand.
    d["price_tile"]["v0"] = 200.0
    stippen.clear()
    pijlen.clear()
    _p1_opname(monkeypatch, data)
    assert max(x for x, _ in stippen) == 844 and pijlen == [(852, 1)]


def _compacte_prijsproef(v0: float, v0_label: str) -> dict[str, Any]:
    """P0 €12.345,67 met zones en slotbereik rond P0 (as €10.780 tot €14.280); V0 boven de as."""
    data = _ladderproef(".063", ".053")
    d = data["cover"]
    d["price"], d["price_label"] = 12345.67, "€12.345,67"
    d["zones"].update(buy=12000.0, buy_label="€12.000,00", sell=13000.0, sell_label="€13.000,00")
    _met_slotbereik(d, 11000.0, 14000.0)
    d["price_tile"].update(v0=v0, v0_label=v0_label, p0_label="P0 €12.345,67")
    assert v0 > cover._axis(d)[1]
    return data


def test_v0_buiten_de_as_houdt_het_werkelijke_bedrag_in_de_compacte_weergave(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Spec 2 (#9): V0 €123.456.789,01 ligt boven de as. De volle labels (104,6 + 75,8) passen
    ook met de kleinste tussenruimte (4) niet in 172; de compacte weergave verkort alleen P0 en
    toont V0 met het werkelijke bedrag, de pijl naar buiten en beide labels leesbaar naast
    elkaar. Te lang ook zo: HTTP 409."""
    data = _compacte_prijsproef(123456789.01, "V0 €123.456.789,01")
    pijlen: list[tuple[float, int]] = []
    arrow = cover.Pen.arrow

    def pijl(pen: Any, x: float, y: float, richting: int, color: str) -> None:
        pijlen.append((x, richting))
        arrow(pen, x, y, richting, color)

    monkeypatch.setattr(cover.Pen, "arrow", pijl)
    teksten, _, _ = _p1_opname(monkeypatch, data)
    vol = sum(cover.width(t, cover.MIN_SIZE) for t in ("V0 €123.456.789,01", "P0 €12.345,67"))
    assert vol + cover.MIN_GAP > 852 - 680  # volle labels passen niet: compacte weergave gedwongen
    rij = sorted((x, x + w, t) for t, x, y, w in teksten if y == 206 and 672 <= x < 860)
    assert [t for *_, t in rij] == ["P0 €12,3k", "V0 €123.456.789,01"], rij
    assert rij[0][1] + 6 <= rij[1][0] and rij[0][0] >= 680 and rij[1][1] <= 852, rij
    assert pijlen == [(852, 1)]
    # Ook compact past het werkelijke bedrag niet: weigering met "Voorpagina", zonder PDF.
    te_lang = _compacte_prijsproef(123456789012.34, "V0 €123.456.789.012,34")
    with pytest.raises(ReportError, match=r"Voorpagina.*prijs"):
        render(te_lang)


def test_v0_buiten_de_as_met_volle_labels_bij_de_kleinste_tussenruimte(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R12-F1, spec 2 (#9) en 5: P0 €99,00 en V0 €1.818.181.909,09 boven de as. Met tussenruimte
    6 passen de volle labels niet (53,4 + 114,2 + 6 > 172), met de kleinste leesbare (4) wel;
    dan volgt een PDF met beide volle labels, niet HTTP 409. Een grens erboven (P0 €100,00:
    59,8 + 114,2 + 4 > 172, ook compact) blijft overloop."""
    data = _ladderproef(".063", ".053")
    d = data["cover"]
    d["price"], d["price_label"] = 99.0, "€99,00"
    d["zones"].update(buy=101.0, buy_label="€101,00", sell=120.0, sell_label="€120,00")
    _met_slotbereik(d, 95.0, 130.0)
    d["price_tile"].update(v0=1818181909.09, v0_label="V0 €1.818.181.909,09", p0_label="P0 €99,00")
    assert d["price_tile"]["v0"] > cover._axis(d)[1]
    labels = ("P0 €99,00", "V0 €1.818.181.909,09")
    vol = sum(cover.width(t, cover.MIN_SIZE) for t in labels)
    assert vol + 6 > 852 - 680 >= vol + cover.MIN_GAP
    teksten, _, _ = _p1_opname(monkeypatch, data)
    rij = sorted((x, x + w, t) for t, x, y, w in teksten if y == 206 and 672 <= x < 860)
    assert [t for *_, t in rij] == list(labels), rij
    assert rij[0][1] + cover.MIN_GAP <= rij[1][0] + 1e-6, rij
    assert rij[0][0] >= 680 and rij[1][1] <= 852, rij
    pdf = render(data)
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 5
    d["price"], d["price_label"] = 100.0, "€100,00"
    d["price_tile"]["p0_label"] = "P0 €100,00"
    with pytest.raises(ReportError, match=r"Voorpagina.*prijs"):
        render(data)


def test_modellijn_kruist_geen_margelabel(monkeypatch: pytest.MonkeyPatch) -> None:
    jaren = [
        {
            "jaar": str(j),
            "begin": f"{j}-01-01",
            "einde": f"{j}-12-31",
            "koers": None,
            "waarden": {
                "netto_omzet": Decimal(1000),
                "underlying_bedrijfsresultaat": Decimal(u),
                "bedrijfsresultaat_ifrs": Decimal(u),
            },
        }
        for j, u in ((2023, 120), (2024, 40), (2025, 40))
    ]
    data = schema8(rapportinvoer(run_document(historie=jaren)))
    marges = data["cover"]["margins"]
    marges["model"], marges["model_label"] = 0.10, "model 10,0%"  # Basis J1
    labels: list[tuple[float, float, float, float]] = []
    lijnen: list[float] = []
    staven: dict[float, float] = {}
    tekst, lijn, vlak = cover.Pen.text, cover.Pen.line, cover.Pen.box

    def opnemen(pen: Any, s: Any, x: float, y: float, w: float, *a: Any, **k: Any) -> float:
        if s in ("12,0", "4,0") and not k.get("measure"):
            labels.append((x, y, w, a[0]))
        return tekst(pen, s, x, y, w, *a, **k)

    def stippel(pen: Any, x: float, y: float, xx: float, yy: float, *a: Any, **k: Any) -> None:
        if k.get("dash", a[2] if len(a) > 2 else None) and x == 474 and y > 500:
            lijnen.append(y)
        lijn(pen, x, y, xx, yy, *a, **k)

    def staaf(pen: Any, x: float, y: float, w: float, h: float, *a: Any, **k: Any) -> None:
        if w == 16 and 474 <= x < 650 and y > 500:
            staven[x] = h
        vlak(pen, x, y, w, h, *a, **k)

    monkeypatch.setattr(cover.Pen, "text", opnemen)
    monkeypatch.setattr(cover.Pen, "line", stippel)
    monkeypatch.setattr(cover.Pen, "box", staaf)
    render(data)
    assert len(labels) == 6 and len(lijnen) == 1 and len(staven) == 6
    model = lijnen[0]
    for i, (x, y, w, size) in enumerate(labels):
        assert size >= cover.MIN_SIZE  # 7,6 pt
        assert not (y < model + 2 and model - 2 < y + 14), ("modellijn door label", y, model)
        for xx, yy, ww, _ in labels[i + 1 :]:
            assert not (x < xx + ww and xx < x + w and abs(y - yy) < 14), (x, y, xx, yy)
    # Vergelijkbare staven: 12,0% is drie keer 4,0% op dezelfde schaal.
    hoogte = sorted(staven.values())
    assert hoogte[0] == hoogte[3] and hoogte[4] == hoogte[5] == pytest.approx(3 * hoogte[0])
    # Past een label door de modellijn nergens meer, dan volgt de weigering met ‘Voorpagina’.
    smal: list[list[tuple[float | None, str, str]]] = [[(0.04, "4,0", "#000")]] * 3
    pen = cover.Pen(MagicMock())
    cover._bars(pen, 474, 176, 534, 566, smal, 16, ceiling=530)  # zonder lijn past het
    with pytest.raises(ValueError, match="Voorpagina"):
        cover._bars(cover.Pen(), 474, 176, 534, 566, smal, 16, [0.05], ceiling=530)


def _kleuren(pdf: bytes) -> set[str]:
    """Alle vulkleuren (rg) in de paginastromen, als hexcode."""
    kleuren = set()
    # Paginastromen staan als ASCII85 met Flate (reportlab); lettertypen alleen als Flate.
    for stroom in re.findall(rb"stream\r?\n(Gb.*?)~>\s*endstream", pdf, re.DOTALL):
        tekst = zlib.decompress(base64.a85decode(stroom)).decode("latin-1")
        for r, g, b in re.findall(r"([\d.]+) ([\d.]+) ([\d.]+) rg", tekst):
            kleuren.add("#" + "".join(f"{round(float(v) * 255):02x}" for v in (r, g, b)))
    return kleuren


def _tekenlog(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Elke teken-aanroep van p. 1, p. 2 en p. 4 met haar argumenten en de lopende context
    (pagina en, op p. 2, de grafiek)."""
    log: list[dict[str, Any]] = []
    context: dict[str, Any] = {}

    def opnemen(cls: Any, naam: str) -> None:
        origineel = getattr(cls, naam)
        handtekening = inspect.signature(origineel)

        def tekenen(*a: Any, **k: Any) -> Any:
            args = handtekening.bind(*a, **k)
            args.apply_defaults()
            if not args.arguments.get("measure"):
                kleur = str(args.arguments.get("color") or "")
                log.append(
                    {
                        **context,
                        **args.arguments,
                        "soort": naam,
                        "kleur": kleur.lower(),
                        "inhoud": str(a[1]),
                    }
                )
            return origineel(*a, **k)

        monkeypatch.setattr(cls, naam, tekenen)

    def binnen(module: Any, naam: str, **waarden: Any) -> None:
        origineel = getattr(module, naam)

        def omhullen(*a: Any, **k: Any) -> Any:
            vorig = dict(context)
            context.update(waarden, onderdeel=a[1] if naam == "fan" else None)
            try:
                return origineel(*a, **k)
            finally:
                context.clear()
                context.update(vorig)

        monkeypatch.setattr(module, naam, omhullen)

    for cls, namen in (
        (cover.Pen, ("text", "box")),
        (price_quality.Pen, ("text", "dot")),
        (Drawing, ("text", "box", "line")),
    ):
        for naam in namen:
            opnemen(cls, naam)
    binnen(cover, "draw", pagina=1)
    binnen(price_quality, "draw", pagina=2)
    binnen(price_quality, "fan", grafiek="fan")
    binnen(price_quality, "ladder", grafiek="ladder")
    binnen(company, "draw", pagina=4)
    binnen(company, "draw_buffer_pages", pagina=4)
    return log


def test_elke_negatief_markering_afzonderlijk(monkeypatch: pytest.MonkeyPatch) -> None:
    negatief = SCENARIO_COLORS["negatief"]
    assert negatief == "#5c2f0e"
    # De EV/EBITDA-run heeft IRR-staven op p. 1, waaiergrafieken en een verkoopladder op p. 2.
    data = _schema(verkoopmaatstaf="ev_ebitda")
    pq = data["business_page"]["price_quality_data"]
    ladderdata = pq["valuation"]
    # Onderscheidende waarden per pad, zodat elk label bij precies één pad hoort.
    for grafiek in pq["charts"]:
        for i, rij in enumerate(grafiek["ends"]):
            rij["value"] = 80.0 + 10 * i
    for i, rij in enumerate(ladderdata["scenarios"]):
        rij["value"] = 10.0 + 2 * i
    log = _tekenlog(monkeypatch)
    render(data)

    # P. 1 (#18a): het label en de staaf van de Negatief-rij.
    p1 = [r for r in log if r.get("pagina") == 1]
    rijen = data["cover"]["scenarios"]
    (i,) = [i for i, r in enumerate(rijen) if r["kind"] == "negatief"]
    y = 800 + 26 * i
    label = [r for r in p1 if r["soort"] == "text" and r["inhoud"] == rijen[i]["label"]]
    staaf = [r for r in p1 if r["soort"] == "box" and r["y"] == y and r["x"] >= 164]
    assert [r["kleur"] for r in label + staaf] == [negatief, negatief], (label, staaf)

    # P. 2: legenda, per waaiergrafiek de eindstip en het waardelabel, en op de ladder de
    # stip en het label van Negatief.
    p2 = [r for r in log if r.get("pagina") == 2]
    legenda = [
        r
        for r in p2
        if "grafiek" not in r and r["soort"] == "text" and r["inhoud"].startswith("Neg ")
    ]
    assert [r["kleur"] for r in legenda] == [negatief]
    gecontroleerd = 0
    for grafiek in pq["charts"]:
        stippen = [
            r for r in p2 if r.get("onderdeel") is grafiek and r["soort"] == "dot" and not r["open"]
        ]
        ends = grafiek["ends"]
        stippen = stippen[-len(ends) :]  # na de historiestippen: één eindstip per pad
        for stip, rij in zip(stippen, ends, strict=True):
            waarde = [
                r
                for r in p2
                if r.get("onderdeel") is grafiek
                and r["soort"] == "text"
                and r["inhoud"] == price_quality.fmt(rij["value"])
            ]
            assert len(waarde) == 1, (rij, waarde)
            kleuren = {stip["kleur"], waarde[0]["kleur"]}
            assert (kleuren == {negatief}) is (rij["kind"] == "negatief"), (rij, kleuren)
            gecontroleerd += rij["kind"] == "negatief"
    assert gecontroleerd == len(pq["charts"])
    ladder = [r for r in log if r.get("grafiek") == "ladder"]
    stippen = [r for r in ladder if r["soort"] == "dot"]
    assert len(stippen) == len(ladderdata["scenarios"]) == 4
    for stip, rij in zip(stippen, ladderdata["scenarios"], strict=True):
        tekst = price_quality.SHORT[rij["kind"]] + " " + price_quality.trim(rij["value"])
        labels = [r for r in ladder if r["soort"] == "text" and r["inhoud"] == tekst]
        assert len(labels) == 1, rij
        kleuren = {stip["kleur"], labels[0]["kleur"]}
        assert (kleuren == {negatief}) is (rij["kind"] == "negatief"), (rij, kleuren)


def test_p4_toont_het_basispad_en_stress_alleen_bij_het_tekort(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    negatief = SCENARIO_COLORS["negatief"]
    data = _schema(jaar1={"capexratio": Decimal(".15")}, buffer="30")  # tekort in jaar 1
    log = _tekenlog(monkeypatch)
    render(data)
    p4 = [r for r in log if r.get("pagina") == 4]
    pagina4 = data["company_page"]
    assert pagina4["growth"]["scenario_type"] == "basis"
    kleuren4 = {r["kleur"] for r in p4}
    assert SCENARIO_COLORS["basis"] in kleuren4
    assert not kleuren4 & {negatief, SCENARIO_COLORS["tegenvaller"], SCENARIO_COLORS["positief"]}
    assert any("Basispad" in r["inhoud"] for r in p4)
    stress = company.STRESS.lower()
    rijen4 = pagina4["cash_buffer"]["rows"]
    # Het tekortlabel met bedrag, op één regel of met het bedrag eronder (de renderer kiest).
    vormen = [
        [
            regel
            for rij in rijen4
            if rij["shortfall_label"] is not None
            for regel in company._buffer_lines(rij, wrap)
        ]
        for wrap in (False, True)
    ]
    assert vormen[0] == ["Financieringstekort 5,0"]
    # Dit dossier heeft geen ratio-reeks en geen verplichtingen: alleen het tekort is STRESS.
    assert (pagina4["growth"].get("secondary") or {}).get("kind") != "ratio"
    assert not pagina4["vulnerability"].get("items")
    in_stress = [r for r in p4 if r["kleur"] == stress]
    assert all(r["soort"] == "text" for r in in_stress)
    assert sorted(r["inhoud"] for r in in_stress) in [sorted(vorm) for vorm in vormen]


def test_negatief_volgt_het_ene_scenariopalet() -> None:
    kleuren = _kleuren(render(_schema()))
    assert "#5c2f0e" in kleuren
    assert not kleuren & {"#a3470d", "#a44e0d", "#b4561a"}  # de vroegere Negatief-kleuren
