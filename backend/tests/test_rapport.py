"""Rapport (R2, Resultaat 1 en 3): schema 8 uit de opgeslagen run en tekenen zonder database.

Risico's: een getal dat niet uit de run komt, een afwijkend advies zonder reden, een
gevoeligheid die ten onrechte als zoneomslag telt, een gestapelde negatieve inkoop, een
verzwegen lacune en een rapport dat bij gelijke invoer anders uitvalt of tekst laat overlopen.
"""

from dataclasses import replace
from typing import Any

import pytest
from rapport_fixture import rapportinvoer, run_document

from aimm.application.rapport_schema import schema8
from aimm.report import ReportError, render


def _schema(**run: Any) -> dict[str, Any]:
    return schema8(rapportinvoer(run_document(**run)))


def test_vijf_paginas_en_gelijke_bytes_bij_gelijke_invoer() -> None:
    invoer = rapportinvoer()
    eerste, tweede = render(schema8(invoer)), render(schema8(invoer))
    assert eerste == tweede
    assert eerste.count(b"/Type /Page\n") + eerste.count(b"/Type /Page ") == 5


def test_voorpagina_volgt_de_run_en_de_nieuwste_aanbeveling() -> None:
    data = _schema()
    cover = data["cover"]
    run: Any = run_document()
    assert cover["price"] == 100.0
    assert cover["tiles"][0]["value"] == "10,0%"  # gewogen IRR op 0,1 procentpunt
    assert cover["tiles"][1]["value"] == "€100,00"  # K(q) op centen
    assert cover["action_label"] == "HOUDEN" and cover["modelzone"] == "KOPEN"
    assert cover["these"]["text"] == "Proefthese."
    assert "positie onbekend" in cover["header_line"]
    assert cover["quote_note"] == "koers 21 nov 2026 · advies 24 nov 2026"
    assert cover["cashflow_definition"] == (
        "Operationele kasstroom min investeringen plus netto schuldopname."
    )
    uitkering = run["uitkeringsrendement"]
    assert cover["payout"]["total"] == float(uitkering["totaal"]["waarde"])
    assert (cover["payout"]["period"], cover["payout"]["basis"]) == ("2026", "aangekondigd")
    # Gelijk advies en modelzone: geen these als reden.
    gelijk = schema8(rapportinvoer(uitkomst="KOPEN"))["cover"]
    assert gelijk["these"] is None


def test_gevoeligheid_telt_alleen_als_omslag_bij_een_ander_zonelabel() -> None:
    hoger, blokkade = _schema()["cover"]["sensitivities"]
    assert (hoger["zone"], hoger["flip"], hoger["assumption"]) == ("HOUDEN", True, "q")
    assert (blokkade["zone"], blokkade["flip"]) == (None, False)
    assert blokkade["zone_label"] == "geblokkeerd: Financiering niet vastgesteld."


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
    assert data["cover"]["header_line"].startswith("[ontbreekt: sector]")
    assert data["cover"]["peer_text"] == "Sectorgenoten: [ontbreekt: sectorgenoten]"
    assert data["company_page"]["headline"]["text"] == "[ontbreekt: kwaliteitsoordeel]"
    assert data["business_page"]["price_quality_data"]["watch_reason"] == (
        "[ontbreekt: controlepunten]"
    )


def test_bronnen_koppelen_oordeel_aan_vindplaats_en_publicatiedatum() -> None:
    data = _schema()
    risico = data["cover"]["risico"]
    titels = {b["id"]: b["title"] for b in data["audit_page"]["prepared"]["sources_view"]}
    assert len(risico["source_refs"]) == 2
    getoond = [titels[n] for n in risico["source_refs"]]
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


def test_geblokkeerde_run_toont_status_zonder_getallen() -> None:
    reden = "EBITDA ≤ 0, ook op het stresspad."
    run: Any = run_document(lacunes=(reden,))
    # Zoals bij EV/EBITDA-verkoop zonder positieve EBITDA: de IRR zelf is onbeschikbaar.
    run["gewogen"]["irr"] = {"waarde": None, "status": "onbeschikbaar", "redenen": [reden]}
    data = schema8(rapportinvoer(run, uitkomst="ONVOLDOENDE BASIS"))
    tegels = data["cover"]["tiles"]
    assert [t["value"] for t in tegels] == [None, None, None]
    assert all(t["status"] != "" for t in tegels)
    assert reden in tegels[1]["status"]
    assert data["confidence_page"]["weighted_return"] is None
    assert len(render(data)) > 0
