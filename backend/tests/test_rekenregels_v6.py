"""Rekenversie 6: underlying marge, omzetgroei, nettoschuld/EBITDA en kasrendement J1.

Per regel één normaal geval en één faalgeval met vaste invoer; de uitkomst ligt vooraf vast
binnen de A.13-tolerantie (relatief 1e-8, absoluut 1e-9).
"""

from dataclasses import replace
from decimal import Decimal
from typing import Any, cast

import pytest
from rapport_fixture import run_document
from test_analytics import JAAR, OPENING, _invoer

from aimm.analytics.api import bereken
from aimm.analytics.contracts import Aandelentransactie, Stand, Verwateringspad
from aimm.analytics.run_contracts import Document
from aimm.analytics.run_output import kasrendement_j1

D = Decimal


def _jaar(jaar: int, **waarden: int) -> Document:
    return {
        "jaar": str(jaar),
        "begin": f"{jaar}-01-01",
        "einde": f"{jaar}-12-31",
        "koers": None,
        "waarden": {k: D(v) for k, v in waarden.items()},
    }


def _maatstaven(*rijen: Document) -> list[dict[str, Any]]:
    run: Any = run_document(historie=list(rijen))
    return [rij["maatstaven"] for rij in run["historie"]["boekjaren"]]


def _waarde(maat: dict[str, Any], verwacht: str) -> None:
    assert maat["status"] == "bruikbaar" and maat["redenen"] == []
    assert float(maat["waarde"]) == pytest.approx(float(verwacht), rel=1e-8, abs=1e-9)


def _status(maat: dict[str, Any], reden: str) -> None:
    assert (maat["waarde"], maat["status"], maat["redenen"]) == (
        None,
        "niet van toepassing",
        [reden],
    )


def test_underlying_marge() -> None:
    (goed,) = _maatstaven(_jaar(2025, netto_omzet=100_000, underlying_bedrijfsresultaat=4_000))
    _waarde(goed["underlying_marge"], "0.04")
    (zonder,) = _maatstaven(_jaar(2025, netto_omzet=100_000))
    _status(zonder["underlying_marge"], "Underlying bedrijfsresultaat of netto-omzet ontbreekt.")
    (nul,) = _maatstaven(_jaar(2025, netto_omzet=0, underlying_bedrijfsresultaat=4_000))
    _status(nul["underlying_marge"], "Netto-omzet is niet positief.")


def test_omzetgroei_tegen_het_direct_voorafgaande_boekjaar() -> None:
    _, groei = _maatstaven(_jaar(2024, netto_omzet=100), _jaar(2025, netto_omzet=105))
    _waarde(groei["omzetgroei"], "0.05")
    # Een gat van een boekjaar: geen direct voorafgaand jaar, ook niet het eerdere.
    eerste, gat = _maatstaven(_jaar(2023, netto_omzet=100), _jaar(2025, netto_omzet=105))
    _status(eerste["omzetgroei"], "Geen direct voorafgaand boekjaar.")
    _status(gat["omzetgroei"], "Geen direct voorafgaand boekjaar.")


def test_nettoschuld_ebitda_op_balansdatum() -> None:
    posten = {
        "bruto_schuld_zonder_leases": 300,
        "leaseverplichtingen": 200,
        "liquide_middelen": 100,
        "afschrijvingen_amortisatie": 50,
    }
    (goed,) = _maatstaven(_jaar(2025, bedrijfsresultaat_ifrs=150, **posten))
    _waarde(goed["nettoschuld_ebitda"], "2")  # (300 + 200 - 100) / (150 + 50)
    (negatief,) = _maatstaven(_jaar(2025, bedrijfsresultaat_ifrs=-60, **posten))
    _status(negatief["nettoschuld_ebitda"], "EBITDA is niet positief.")
    del posten["leaseverplichtingen"]
    (zonder,) = _maatstaven(_jaar(2025, bedrijfsresultaat_ifrs=150, **posten))
    _status(
        zonder["nettoschuld_ebitda"],
        "Schuld zonder leases, leaseverplichtingen, liquide middelen of EBITDA ontbreekt.",
    )


def test_kasrendement_j1_is_fcfe_van_basis_op_beurswaarde() -> None:
    # A.12, rekengeval 1: cash-FCFE 101,175 bij 100 aandelen en P0 €50.
    jaar = replace(
        JAAR,
        omzetgroei=D(".05"),
        ebitmarge=D(".15"),
        belastingtarief=D(".25"),
        afschrijvingsratio=D(".03"),
        sbc_ratio=D(".02"),
        capexratio=D(".05"),
        werkkapitaalratio=D(".10"),
        schuldrentevoet=D(".05"),
        cashrentevoet=D(".02"),
        aflossing=D(10),
        sbc=Verwateringspad(fractie_openingsaandelen=D(".01")),
        vrijwillige_inkoop=Aandelentransactie(bedrag=D(10), prijs=D(20)),
        payout=D(".5"),
    )
    invoer = _invoer(jaren=(jaar,))
    invoer = replace(
        invoer,
        opening=Stand(
            omzet=D(1000), cash=D(120), bruto_schuld=D(100), aandelen=D(100), werkkapitaal=D(100)
        ),
        scenarios=tuple(replace(s, bufferpad=(D(50), D(50))) for s in invoer.scenarios),
    )
    uitvoer = bereken(invoer)
    maat = kasrendement_j1(uitvoer, invoer)
    assert maat.status == "bruikbaar"
    assert float(cast(Decimal, maat.waarde)) == pytest.approx(0.020235, rel=1e-8, abs=1e-9)
    nul = kasrendement_j1(uitvoer, replace(invoer, opening=replace(OPENING, aandelen=D(0))))
    assert (nul.waarde, nul.status, nul.redenen) == (
        None,
        "niet van toepassing",
        ("De beurswaarde (P0 maal aandelen) is niet positief.",),
    )


def test_run_bewaart_kasrendement_j1() -> None:
    run: Any = run_document()
    assert run["kasrendement_j1"]["status"] == "bruikbaar"
