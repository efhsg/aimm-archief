"""Aannames in beeld: groei, TTM-groei, gewogen verkoopmultiple, afstand tot KOPEN en de ⚠."""

from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, cast
from uuid import uuid4

import pytest
from legacy_run_fixture import versie9
from rapport_fixture import rapportinvoer, run_document

from aimm.analytics.api import CALCULATION_VERSION
from aimm.analytics.run_contracts import Document, Run
from aimm.application import aannames_beeld as beeld
from aimm.application.aannames_beeld import aannames_in_beeld
from aimm.evidence.contracts import ReportingPeriod, Snapshot, SnapshotSource, SnapshotValue

D = Decimal
SNAPSHOT = rapportinvoer().snapshot


def _run(**opties: Any) -> Run:
    uitvoer = dict(run_document(**opties))
    opgelost = cast(Document, uitvoer.pop("_opgelost"))
    return Run(
        uuid4(), uuid4(), uuid4(), None, {}, opgelost, uitvoer, CALCULATION_VERSION, "3.0", "",
        datetime.now(UTC),
    )  # fmt: skip


def _jaar(begin: object, eind: object) -> Document:
    return {"begin": {"omzet": begin}, "eind": {"omzet": eind}}  # type: ignore[dict-item]


@pytest.mark.parametrize(
    ("jaren", "h", "groei", "omzet_h"),
    [
        ([_jaar(D(100), D(105)), _jaar(D(105), D("110.25"))], 2, (D(".05"), D(".05")), D("110.25")),
        ([_jaar(None, D(105)), _jaar(D(0), D(110))], 3, (None, None), None),
    ],
)
def test_groei_en_omzet_in_jaar_h_met_en_zonder_vorige_periode(
    jaren: list[Document], h: int, groei: tuple[Decimal | None, ...], omzet_h: Decimal | None
) -> None:
    """Groei is omzet(t) / omzet(t-1) - 1; zonder vorige omzet of zonder jaar H geen getal."""
    reeks = beeld.groeireeks({"rol": "basis", "jaren": jaren}, h)  # type: ignore[dict-item]
    assert (reeks.groei, reeks.omzet_h) == (groei, omzet_h)


def _ttm(dag: date, waarde: str) -> SnapshotValue:
    bron = SnapshotSource("eodhd", "L1", "Financials.Income_Statement.quarterly", D(waarde), dag)
    return SnapshotValue(
        "netto_omzet", None, dag, D(waarde), "bedrag", "EUR", "bevestigd", (bron,), False
    )


@pytest.mark.parametrize(("vorig", "groei"), [(True, D(".225")), (False, None)])
def test_ttm_groei_met_en_zonder_ttm_een_jaar_eerder(vorig: bool, groei: Decimal | None) -> None:
    """ASML: 22,5% omzetgroei over de laatste twaalf maanden; zonder eerdere TTM de reden."""
    waarden = (_ttm(SNAPSHOT.reference_date, "1225"),) + (
        (_ttm(date(2025, 9, 28), "1000"),) if vorig else ()
    )
    snapshot = replace(SNAPSHOT, values=SNAPSHOT.values + waarden)
    uitkomst, reden = beeld.ttm_groei(*beeld.ttm_omzet(snapshot))
    assert uitkomst == groei
    assert reden == (None if vorig else beeld.TTM_ONTBREEKT)
    assert reden is None or "ontbreekt" in reden


def _verkoop(rol: str, gewicht: str, aanname: Document, brug: Document) -> Document:
    return {"rol": rol, "gewicht": D(gewicht), "verkoopaanname": aanname, "horizonbrug": brug}


EV10: Document = {"naam": "EV/EBITDA", "ev_ebitda": D(10)}
EV20: Document = {"naam": "EV/EBITDA", "ev_ebitda": D(20)}
PFCFE: Document = {"naam": "P/FCFE", "p_fcfe": "zonder herwaardering"}
VAST: Document = {"naam": "Stress", "bedrag_per_aandeel": D(5)}


def _brug(ebit: int, fcfe: int) -> Document:
    return {"aandelen": D(10), "ebit": D(ebit), "afschrijvingen": D(0), "fcfe": D(fcfe)}


@pytest.mark.parametrize(
    ("scenarios", "multiple", "reden"),
    [
        # Gelijke maat EV/EBITDA, kasstroombasis 2 en 6 per aandeel: (.5x2x10 + .5x6x20) / 4.
        (
            [
                _verkoop("negatief", ".2", VAST, _brug(500, 500)),
                _verkoop("basis", ".4", EV10, _brug(20, 0)),
                _verkoop("positief", ".4", EV20, _brug(60, 0)),
            ],
            D("17.5"),
            None,
        ),
        # Gelijke maat P/FCFE zonder herwaardering: de huidige multiple 12, ongelijke bases.
        (
            [
                _verkoop("negatief", ".2", EV10, _brug(500, 500)),
                _verkoop("basis", ".4", PFCFE, _brug(0, 20)),
                _verkoop("positief", ".4", PFCFE, _brug(0, 60)),
            ],
            D(12),
            None,
        ),
        # Gemengde maten buiten het stresspad: dezelfde afwijsreden als de omslagmultiple.
        (
            [
                _verkoop("negatief", ".2", VAST, _brug(500, 500)),
                _verkoop("basis", ".4", EV10, _brug(20, 20)),
                _verkoop("positief", ".4", PFCFE, _brug(60, 60)),
            ],
            None,
            "Gemengde maten voor multipleverkoop.",
        ),
    ],
)
def test_gewogen_verkoopmultiple_naar_kans_maal_kasstroombasis(
    scenarios: list[Document], multiple: Decimal | None, reden: str | None
) -> None:
    """Het stresspad houdt zijn vaste verkoop en telt niet mee in het gemiddelde."""
    assert beeld.gewogen_verkoopmultiple(scenarios, "negatief", D(12)) == (multiple, reden)


def _met_omslagen(run: Run) -> Run:
    """Omslagen in elke strook: raster +0,5 pp marge, +10 pp kans op Positief, kₑ 8%."""
    uitvoer = deepcopy(run.uitvoer)
    raster = cast(Document, uitvoer["gevoeligheidsraster"])
    for cel in cast(list[Document], raster["cellen"]):
        if cel["multiplefactor"] == 1 and cel["margeverschil"] == D(".005"):
            cel["modelzone"] = {"waarde": "KOPEN", "status": "bruikbaar", "redenen": []}
    uitvoer["omslaggewicht"] = {
        "waarde": D(10), "scenario": "positief", "status": "bruikbaar", "redenen": [],
        "modelzone": {"waarde": "KOPEN", "status": "bruikbaar", "redenen": []},
    }  # fmt: skip
    uitvoer["omslag_k_e"] = {"waarde": D(".08"), "status": "bruikbaar", "redenen": []}
    return replace(run, uitvoer=uitvoer)


def test_afstand_tot_kopen_per_strook_met_omslag_bepaalt_de_volgorde() -> None:
    """EV/EBITDA 6 tegen gewogen omslagmultiple 16,13: +169%; marge 100% +0,5 pp is +0,5%;
    kₑ 10% naar 8% is -20%; kans 25% + 10 pp is +40%; groei en investeringen ongerekend."""
    beeldrun = aannames_in_beeld(_met_omslagen(_run(verkoopmaatstaf="ev_ebitda")), SNAPSHOT, set())
    stroken = {s.sleutel: s for s in beeldrun.stroken}
    assert [s.sleutel for s in beeldrun.stroken] == [
        "ebitmarge", "k_e", "kans", "verkoopmultiple", "omzet", "investeringen",
    ]  # fmt: skip
    assert stroken["verkoopmultiple"].gewogen == D(6)
    afstand = stroken["verkoopmultiple"].omslag.afstand
    assert afstand is not None and abs(afstand - (D("16.13333") / 6 - 1)) < D("0.00001")
    assert stroken["ebitmarge"].omslag.afstand == D(".005")
    assert (stroken["kans"].omslag.waarde, stroken["kans"].omslag.afstand) == (D(".35"), D(".4"))
    assert stroken["k_e"].omslag == beeld.Omslag(D(".08"), D("-.2"), beeld.ECONOMISCH, None)
    assert stroken["omzet"].omslag.reden == beeld.NOG_NIET
    # Gewogen rendement -66% tegen eis 10%: 76 pp onder de eis.
    assert abs(cast(Decimal, beeldrun.verschil_met_eis) + D(".76")) < D("1e-30")


def test_afstand_tot_kopen_zonder_omslag() -> None:
    """Zonder omslag in het raster en zonder kₑ-zoekinterval: geen afstand, wel de reden."""
    beeldrun = aannames_in_beeld(_run(verkoopmaatstaf="ev_ebitda"), SNAPSHOT, set())
    stroken = {s.sleutel: s for s in beeldrun.stroken}
    assert stroken["ebitmarge"].omslag == beeld.Omslag(None, None, None, beeld.GEEN_IN_RASTER)
    assert stroken["k_e"].omslag == beeld.Omslag(None, None, None, beeld.NOG_NIET)
    assert [s.sleutel for s in beeldrun.stroken][:2] == ["verkoopmultiple", "ebitmarge"]
    assert beeldrun.stroken[-1].omslag.afstand is None


def _scenarios(run: Run) -> list[Document]:
    return cast(list[Document], cast(Document, run.opgeloste_invoer["waarden"])["scenarios"])


def _kans_met_bron(run: Run) -> None:
    herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
    for scenario in _scenarios(run):
        herkomst[f"scenarios[{scenario['rol']}].gewicht"] = {
            "reden": "Consensus", "bronnen": [{"bron": "document"}],
        }  # fmt: skip


def _ke(run: Run, *waarden: str) -> None:
    for scenario, waarde in zip(_scenarios(run), waarden, strict=True):
        cast(Document, scenario["terminaal"])["eigenvermogenskosten"] = D(waarde)


def _groei(run: Run) -> None:
    jaar = cast(list[Document], _scenarios(run)[0]["jaren"])[0]
    jaar["omzetgroei"] = D(".2")


_INKOOP = SnapshotValue(
    "inkoop_eigen_aandelen",
    ReportingPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31)),
    None, D(500), "bedrag", "EUR", "bevestigd",
    (SnapshotSource("sec", "10-K", "PaymentsToAcquireOrRedeemEntitysShares", D(500)),), False,
)  # fmt: skip


@pytest.mark.parametrize(
    ("teken", "strook", "wel", "niet"),
    [
        (beeld.KANS_ZONDER_BRON, "kans", lambda r: None, _kans_met_bron),
        (beeld.KE_BOVEN_CAPM, "k_e", lambda r: _ke(r, ".12", ".12", ".12", ".12"),
         lambda r: _ke(r, ".12", ".1", ".12", ".12")),
        (beeld.GELIJKE_INVESTERINGEN, "investeringen", _groei, lambda r: None),
        (beeld.GEEN_INKOOP, None, lambda r: None, lambda r: None),
    ],
)  # fmt: skip
def test_waarschuwing_wel_en_niet(teken: str, strook: str | None, wel: Any, niet: Any) -> None:
    for aanwezig, bewerk in ((True, wel), (False, niet)):
        run = _run(verkoopmaatstaf="ev_ebitda")
        run = replace(run, opgeloste_invoer=deepcopy(run.opgeloste_invoer))
        bewerk(run)
        snapshot = SNAPSHOT
        if strook is None and aanwezig:
            snapshot = replace(SNAPSHOT, values=(*SNAPSHOT.values, _INKOOP))
        beeldrun = aannames_in_beeld(run, snapshot, set())
        tekens = (
            beeldrun.overige_waarschuwingen
            if strook is None
            else next(s for s in beeldrun.stroken if s.sleutel == strook).waarschuwingen
        )
        assert (teken in tekens) == aanwezig, (teken, aanwezig)


def test_bestaande_run_toont_de_sectie_zonder_nieuwe_rekenversie() -> None:
    """Een v9-run uit de opslag: de sectie verschijnt; zonder TTM een jaar eerder de reden."""
    run = versie9()
    snapshot: Snapshot = replace(SNAPSHOT, values=(_ttm(SNAPSHOT.reference_date, "1225"),))
    beeldrun = aannames_in_beeld(run, snapshot, set())
    assert run.calculation_version == 9
    assert len(beeldrun.stroken) == 6
    assert beeldrun.ttm_groei is None
    assert beeldrun.ttm_reden == beeld.TTM_ONTBREEKT
