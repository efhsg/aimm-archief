"""Aannames in beeld: groei, TTM-groei, gewogen verkoopmultiple, afstand tot KOPEN en de ⚠."""

from collections.abc import Callable
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, cast
from uuid import uuid4

import pytest
from legacy_run_fixture import versie9
from rapport_fixture import rapportinvoer, run_document
from test_eerste_analyse import basislijnproef

from aimm.analytics import _aannames_beeld as beeld
from aimm.analytics.analyse import aannames_in_beeld
from aimm.analytics.api import CALCULATION_VERSION
from aimm.analytics.beeld_contracts import Bandbreedte, Omslag
from aimm.analytics.run_contracts import Document, Json, Run
from aimm.application import analysis_read as read
from aimm.application.analysis_read import analyse_in_dossier
from aimm.equity_intelligence.contracts import Aanbeveling, DragendeAanname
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
    ("jaren", "aantal", "groei", "omzet"),
    [
        ([_jaar(D(100), D(105)), _jaar(D(105), D("110.25"))], 2, (D(".05"), D(".05")), D("110.25")),
        ([_jaar(None, D(105)), _jaar(D(0), D(110))], 3, (None, None), None),
    ],
)
def test_groei_en_omzet_in_laatste_jaar_met_en_zonder_vorige_periode(
    jaren: list[Document], aantal: int, groei: tuple[Decimal | None, ...], omzet: Decimal | None
) -> None:
    """Groei is omzet(t) / omzet(t-1) - 1; zonder vorige omzet of zonder dat jaar geen getal."""
    reeks = beeld.groeireeks({"rol": "basis", "jaren": jaren}, aantal)  # type: ignore[dict-item]
    assert (reeks.groei, reeks.omzet_jaar5) == (groei, omzet)


@pytest.mark.parametrize(("modeljaren", "gevuld"), [(5, True), (1, False)])
def test_omzet_en_groei_in_jaar_5_lezen_de_modeljaren_los_van_de_horizon(
    modeljaren: int, gevuld: bool
) -> None:
    """R1-F3: horizon 1 jaar met vijf modeljaren toont omzet in jaar 5 en groei voor jaar 1-5;
    met één modeljaar ontbreken ze."""
    run = _run(n=modeljaren, jaar1={"omzetgroei": D(".05")})
    beeldrun = aannames_in_beeld(run, SNAPSHOT, set())
    omzet = next(s for s in beeldrun.stroken if s.sleutel == "omzet")
    assert cast(Document, run.opgeloste_invoer["waarden"])["h"] == 1
    assert omzet.naam == "Omzet in jaar 5"
    assert all((s.waarde is not None) == gevuld for s in omzet.stippen)
    assert all(len(g.groei) == modeljaren for g in beeldrun.groei)
    if gevuld:
        basis = next(g for g in beeldrun.groei if g.rol == "basis")
        assert basis.omzet_jaar5 is not None and abs(
            basis.omzet_jaar5 - D(100) * D("1.05") ** 5
        ) < D("1e-20")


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
    assert stroken["k_e"].omslag == Omslag(D(".08"), D("-.2"), beeld.ECONOMISCH, None)
    assert stroken["omzet"].omslag.reden == beeld.NOG_NIET
    # Gewogen rendement -66% tegen eis 10%: 76 pp onder de eis.
    assert abs(cast(Decimal, beeldrun.verschil_met_eis) + D(".76")) < D("1e-30")


def test_afstand_tot_kopen_zonder_omslag() -> None:
    """Zonder omslag in het raster en zonder kₑ-zoekinterval: geen afstand, wel de reden."""
    beeldrun = aannames_in_beeld(_run(verkoopmaatstaf="ev_ebitda"), SNAPSHOT, set())
    stroken = {s.sleutel: s for s in beeldrun.stroken}
    assert stroken["ebitmarge"].omslag == Omslag(None, None, None, beeld.GEEN_IN_RASTER)
    assert stroken["k_e"].omslag == Omslag(None, None, None, beeld.NOG_NIET)
    assert [s.sleutel for s in beeldrun.stroken][:2] == ["verkoopmultiple", "ebitmarge"]
    assert beeldrun.stroken[-1].omslag.afstand is None


def _scenarios(run: Run) -> list[Document]:
    return cast(list[Document], cast(Document, run.opgeloste_invoer["waarden"])["scenarios"])


def _kansreden(reden: str) -> Callable[[Run], None]:
    def zet(run: Run) -> None:
        herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
        for scenario in _scenarios(run):
            herkomst[f"scenarios[{scenario['rol']}].gewicht"] = {"reden": reden}

    return zet


# R1-F6: een reden die snapshot of boekjaarhistorie citeert, noemt een bron; een reden die
# alleen een analistenoordeel geeft en zelf zegt dat het feit ontbreekt, niet.
_KANS_MET_BRON = _kansreden("Omzet groeide in boekjaar 2025 met 2,6% (snapshot netto_omzet).")
_KANS_ZONDER = _kansreden("Analistenaanname: prijsdruk. Geen bedrijfsfeit uit het snapshot.")


def _ke(run: Run, *waarden: str) -> None:
    for scenario, waarde in zip(_scenarios(run), waarden, strict=True):
        cast(Document, scenario["terminaal"])["eigenvermogenskosten"] = D(waarde)


def _groei(run: Run) -> None:
    jaar = cast(list[Document], _scenarios(run)[0]["jaren"])[0]
    jaar["omzetgroei"] = D(".2")


_INKOOP = SnapshotValue(
    "inkoop_eigen_aandelen",
    ReportingPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31)),
    None,
    D(500),
    "bedrag",
    "EUR",
    "bevestigd",
    (
        SnapshotSource(
            "esef",
            "R1",
            "inkoop",
            D(500),
            gross_buyback=D(500),
            available_on=SNAPSHOT.reference_date,
        ),
    ),
    False,
)


_NETTO_INKOOP = replace(
    _INKOOP,
    sources=(
        SnapshotSource(
            "eodhd", "L1", "Financials.Cash_Flow.yearly.2025-12-31.salePurchaseOfStock", D(500)
        ),
    ),
)


@pytest.mark.parametrize(
    ("teken", "strook", "wel", "niet"),
    [
        (beeld.KANS_ZONDER_BRON, "kans", _KANS_ZONDER, _KANS_MET_BRON),
        (beeld.GELIJKE_INVESTERINGEN, "investeringen", _groei, lambda r: None),
        (beeld.GEEN_INKOOP, None, lambda r: None, lambda r: None),
    ],
)  # fmt: skip
def test_waarschuwing_wel_en_niet(teken: str, strook: str | None, wel: Any, niet: Any) -> None:
    for aanwezig, bewerk in ((True, wel), (False, niet)):
        run = _run(verkoopmaatstaf="ev_ebitda")
        run = replace(run, opgeloste_invoer=deepcopy(run.opgeloste_invoer))
        bewerk(run)
        # R1-F9: alleen een afzonderlijke bruto-inkoop telt; de EODHD-nettopost niet.
        inkoop = _INKOOP if aanwezig else _NETTO_INKOOP
        snapshot = replace(SNAPSHOT, values=(*SNAPSHOT.values, inkoop))
        beeldrun = aannames_in_beeld(run, snapshot, set())
        tekens = (
            beeldrun.overige_waarschuwingen
            if strook is None
            else next(s for s in beeldrun.stroken if s.sleutel == strook).waarschuwingen
        )
        assert (teken in tekens) == aanwezig, (teken, aanwezig)
        if teken == beeld.GEEN_INKOOP and aanwezig:
            for dag in (SNAPSHOT.reference_date, SNAPSHOT.reference_date + timedelta(days=1), None):
                bron = replace(
                    inkoop.sources[0],
                    source_path="PaymentsToAcquireOrRedeemEntitysShares",
                    available_on=dag,
                )
                ander = replace(
                    snapshot, values=(*SNAPSHOT.values, replace(inkoop, sources=(bron,)))
                )
                signalen = aannames_in_beeld(run, ander, set()).overige_waarschuwingen
                assert (teken in signalen) == (dag == SNAPSHOT.reference_date)


_ALLE_BOVEN = (".12", ".12", ".12", ".12")
_GEMENGD = (".12", ".1", ".12", ".12")


@pytest.mark.parametrize(
    ("versie", "oud", "waarschuwing"),
    [
        (CALCULATION_VERSION, _ALLE_BOVEN, False),
        (CALCULATION_VERSION, _GEMENGD, False),
        (23, _ALLE_BOVEN, True),
        (23, _GEMENGD, False),
    ],
)
def test_ke_strook_per_rekenversie(versie: int, oud: tuple[str, ...], waarschuwing: bool) -> None:
    """Vanaf rekenversie 24 rekent de eindwaarde met de kₑ van de run: elke stip op CAPM en
    geen waarschuwing, ook met een oude terminale kₑ in het bestand. Een oudere run toont haar
    eigen kₑ, met de waarschuwing alleen als die in elk scenario boven CAPM ligt."""
    run = _run()
    run = replace(run, opgeloste_invoer=deepcopy(run.opgeloste_invoer), calculation_version=versie)
    _ke(run, *oud)
    strook = next(s for s in aannames_in_beeld(run, SNAPSHOT, set()).stroken if s.sleutel == "k_e")
    verwacht = (strook.anker,) * 4 if versie == CALCULATION_VERSION else tuple(map(D, oud))
    assert tuple(s.waarde for s in strook.stippen) == verwacht
    assert (beeld.KE_BOVEN_CAPM in strook.waarschuwingen) == waarschuwing


def test_bestaande_run_toont_de_sectie_zonder_nieuwe_rekenversie() -> None:
    """Een v9-run uit de opslag: de sectie verschijnt; zonder TTM een jaar eerder de reden."""
    run = versie9()
    snapshot: Snapshot = replace(SNAPSHOT, values=(_ttm(SNAPSHOT.reference_date, "1225"),))
    beeldrun = aannames_in_beeld(run, snapshot, set())
    assert run.calculation_version == 9
    assert len(beeldrun.stroken) == 6
    assert beeldrun.ttm_groei is None
    assert beeldrun.ttm_reden == beeld.TTM_ONTBREEKT


def _boekjaarhistorie(run: Run, rijen: list[Document]) -> Run:
    opgelost = deepcopy(run.opgeloste_invoer)
    cast(Document, opgelost["aanvullend"])["historie"] = cast(Json, rijen)
    return replace(run, opgeloste_invoer=opgelost)


def test_omzet_en_investeringen_tonen_eigen_historie_uit_de_boekjaren() -> None:
    """R1-F2: omzet 900-1000 en capex/omzet 10%-12% over 2024-2025; zonder boekjaren de reden."""
    rijen: list[Document] = [
        {"jaar": "2024", "waarden": {"netto_omzet": D(900), "capex_totaal": D(90)}},
        {"jaar": "2025", "waarden": {"netto_omzet": D(1000), "capex_totaal": D(120)}},
    ]
    for historie, verwacht in ((rijen, True), ([], False)):
        beeldrun = aannames_in_beeld(_boekjaarhistorie(_run(), historie), SNAPSHOT, set())
        stroken = {s.sleutel: s for s in beeldrun.stroken}
        omzet, capex = stroken["omzet"], stroken["investeringen"]
        if verwacht:
            assert omzet.historie == Bandbreedte(D(900), D(1000), "2024", "2025")
            assert capex.historie == Bandbreedte(D(".1"), D(".12"), "2024", "2025")
        else:
            assert omzet.historie is None and capex.historie is None
            assert "ontbreekt" in str(omzet.historie_reden) and "ontbreekt" in str(
                capex.historie_reden
            )


def _advies(*aannames: str | DragendeAanname) -> Aanbeveling:
    return Aanbeveling(
        "HOUDEN", "These.", aannames, "Algemeen tegenbewijs.", "agent", uuid4(), datetime.now(UTC)
    )


def _dragend(aanname: str, tegenbewijs: str) -> DragendeAanname:
    return DragendeAanname(aanname, "Anker.", "Bereik.", tegenbewijs, "Omslag.", ())


def test_tegenargument_komt_uit_het_tegenbewijs_van_de_dragende_aanname() -> None:
    """R1-F7: de dragende aanname over de verkoopmultiple geeft haar tegenbewijs aan die strook;
    een strook zonder dragende aanname en een advies in oude tekstvorm geven geen."""
    advies = _advies(_dragend("EV/EBITDA-verkoopmultiple van 25x op H", "Cyclisch dal in 2023."))
    beeldrun = aannames_in_beeld(_run(verkoopmaatstaf="ev_ebitda"), SNAPSHOT, set(), [advies])
    stroken = {s.sleutel: s for s in beeldrun.stroken}
    assert stroken["verkoopmultiple"].tegenargument == "Cyclisch dal in 2023."
    assert stroken["k_e"].tegenargument is None
    oud = aannames_in_beeld(_run(), SNAPSHOT, set(), [_advies("Verkoopmultiple blijft 25x.")])
    assert all(s.tegenargument is None for s in oud.stroken)


def _stress_in_pfcfe(run: Run) -> Run:
    opgelost = deepcopy(run.opgeloste_invoer)
    waarden = cast(Document, opgelost["waarden"])
    stresspad = waarden["stresspad"]
    for scenario in cast(list[Document], waarden["scenarios"]):
        if scenario["rol"] == stresspad:
            scenario["verkoopaanname"] = {"naam": "P/FCFE", "p_fcfe": D(95)}
    return replace(run, opgeloste_invoer=opgelost)


def test_verkoopstrook_volgt_maat_en_selectie_van_de_omslagmultiple() -> None:
    """R1-F8: een stresspad in P/FCFE staat niet als 95x tussen de EV/EBITDA-stippen van 6x;
    gemengde maten buiten het stresspad zetten geen stip op de as."""
    run = _stress_in_pfcfe(_run(verkoopmaatstaf="ev_ebitda"))
    stresspad = cast(Document, run.opgeloste_invoer["waarden"])["stresspad"]
    strook = next(
        s for s in aannames_in_beeld(run, SNAPSHOT, set()).stroken if s.sleutel == "verkoopmultiple"
    )
    assert strook.maat == "EV/EBITDA"
    assert {s.rol: s.waarde for s in strook.stippen} == {
        s.rol: None if s.rol == stresspad else D(6) for s in strook.stippen
    }
    opgelost = deepcopy(run.opgeloste_invoer)
    basis = next(
        s
        for s in cast(list[Document], cast(Document, opgelost["waarden"])["scenarios"])
        if s["rol"] == "basis"
    )
    basis["verkoopaanname"] = {"naam": "P/FCFE", "p_fcfe": D(20)}
    gemengd = aannames_in_beeld(replace(run, opgeloste_invoer=opgelost), SNAPSHOT, set())
    strook = next(s for s in gemengd.stroken if s.sleutel == "verkoopmultiple")
    assert strook.maat is None and all(s.waarde is None for s in strook.stippen)


@pytest.mark.parametrize("versie", [CALCULATION_VERSION, 3])
def test_analyse_toont_de_sectie_ook_voor_een_run_van_voor_versie_4(versie: int) -> None:
    """R1-F4: een opgeslagen run met rekenversie 3 houdt uitkomstschaal en stroken; de run zelf
    blijft gelijk."""
    env, data = basislijnproef()
    env.uitvoer = [data]
    env.voer_uit()
    run = replace(env.runs[0], calculation_version=versie)
    env.runs[0] = run
    gelezen = analyse_in_dossier(env.dossier, run.id).aannames
    assert gelezen is not None
    assert gelezen.irr == cast(Document, cast(Document, run.uitvoer["gewogen"])["irr"])["waarde"]
    assert len(gelezen.stroken) == 6
    assert env.runs[0] == run


def test_verkoopstrook_toont_het_stresspad_in_dezelfde_maat_buiten_het_gewogen() -> None:
    """Oordeel eerst R6: een stresspad dat in EV/EBITDA verkoopt, staat als stip (18x) op de as;
    het gewogen gemiddelde blijft zonder stresspad."""
    run = _run(verkoopmaatstaf="ev_ebitda")
    voor = next(
        s for s in aannames_in_beeld(run, SNAPSHOT, set()).stroken if s.sleutel == "verkoopmultiple"
    )
    opgelost = deepcopy(run.opgeloste_invoer)
    waarden = cast(Document, opgelost["waarden"])
    for scenario in cast(list[Document], waarden["scenarios"]):
        if scenario["rol"] == waarden["stresspad"]:
            scenario["verkoopaanname"] = {"naam": "EV/EBITDA", "ev_ebitda": D(18)}
    strook = next(
        s
        for s in aannames_in_beeld(replace(run, opgeloste_invoer=opgelost), SNAPSHOT, set()).stroken
        if s.sleutel == "verkoopmultiple"
    )
    assert {s.rol: s.waarde for s in strook.stippen} == {
        s.rol: D(18) if s.rol == waarden["stresspad"] else D(6) for s in strook.stippen
    }
    assert strook.gewogen == voor.gewogen


def test_kans_onder_de_eis_uit_gewichten_en_rendementen() -> None:
    """Oordeel eerst R3: 15/25/45/15 bij -10,16%, 6,00%, 15,15% en 30,02% tegen q 9% is 40%;
    zonder rendement geen kans, met de reden."""
    env, data = basislijnproef()
    env.uitvoer = [data]
    env.voer_uit()
    gelezen = analyse_in_dossier(env.dossier, env.runs[0].id)
    assert gelezen.kans_onder_eis is not None
    assert gelezen.kans_onder_eis["status"] == "bruikbaar"
    basis = gelezen.scenarios[0]
    rollen = ("negatief", "bescheiden tegenvaller", "basis", "positief")
    paren = zip(
        rollen,
        ("0.15", "0.25", "0.45", "0.15"),
        ("-0.1016", "0.06", "0.1515", "0.3002"),
        strict=True,
    )
    scenarios = tuple(
        replace(basis, rol=rol, gewicht=D(g), irr={"waarde": D(r), "status": "bruikbaar"})
        for rol, g, r in paren
    )
    assert read.kans_onder_eis(scenarios, D("0.09")) == {
        "waarde": D("0.40"), "status": "bruikbaar", "redenen": [],
    }  # fmt: skip
    zonder = (
        *scenarios[:3],
        replace(scenarios[3], irr={"waarde": None, "status": "onbeschikbaar"}),
    )
    assert read.kans_onder_eis(zonder, D("0.09")) == {
        "waarde": None, "status": "onbeschikbaar",
        "redenen": ["Rendement ontbreekt in scenario positief."],
    }  # fmt: skip
