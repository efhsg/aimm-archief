"""Handberekeningen voor Analytics volgens bijlage A en de rekenkernspec."""

from dataclasses import replace
from decimal import Decimal, localcontext
from typing import Any, Literal, cast
from uuid import uuid4

import pytest
from test_basislijn import JAARWAARDEN, boekjaar
from test_marktinvoer import aannames
from test_nieuwe_analyse import _Opslag

from aimm.analytics._run_input import REFERENTIEVERSIE, document_van, rekeninvoer
from aimm.analytics.api import CALCULATION_VERSION, bereken, historische_multiples
from aimm.analytics.contracts import (
    Aandelentransactie,
    Beloningsbudget,
    Bronwaarde,
    Cashbeloning,
    Controle,
    Datum,
    EconomischeVerkoop,
    Eenheid,
    EvEbitdaVerkoop,
    EvPosten,
    FcfeVerkoop,
    GroeiInterval,
    Horizonbrug,
    Invoer,
    Jaarinvoer,
    Maat,
    Markt,
    Methode,
    OmgekeerdeToets,
    Scenario,
    Scenariorol,
    Scenariouitvoer,
    Stand,
    Terminaal,
    Uitkeringsbasis,
    Verkoopaanname,
    Verkoopbedrag,
    Verwateringspad,
    Voorbehoud,
)
from aimm.analytics.decision import beslis
from aimm.analytics.returns import OUDE_REFERENTIE_REDEN, eindmultiple, multipleprijs
from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.run_output import _historie, cyclus
from aimm.analytics.runs import Runs, RunStore

D = Decimal
NUL = D(0)
EEN = D(1)
PEILDATUM = Datum(jaar=2026, maand=11, dag=21)
ROLLEN: tuple[Scenariorol, ...] = ("negatief", "bescheiden tegenvaller", "basis", "positief")
OPENING = Stand(omzet=D(100), cash=NUL, bruto_schuld=NUL, aandelen=EEN, werkkapitaal=NUL)
JAAR = Jaarinvoer(
    omzetgroei=NUL,
    ebitmarge=D(".1"),
    afschrijvingsratio=NUL,
    sbc_ratio=NUL,
    schuldrentevoet=NUL,
    cashrentevoet=NUL,
    belastingtarief=NUL,
    werkkapitaalratio=NUL,
    overige_nietkas=NUL,
    cashcorrectie=NUL,
    capexratio=D(".1"),
    leaseaflossingsratio=NUL,
    nieuwe_schuld=NUL,
    aflossing=NUL,
    sbc=Cashbeloning(),
    emissie=None,
    vrijwillige_inkoop=None,
    compensatie_inkoopprijs=None,
    dividendvloer=NUL,
    payout=NUL,
    cashbeleid="vasthouden",
)
TERMINAAL = Terminaal(
    groei=NUL,
    rendement_nieuw_eigen_vermogen=D(".1"),
    cashbeloningsratio=NUL,
)


def _invoer(
    *,
    jaren: tuple[Jaarinvoer, ...] = (JAAR,),
    basis: Uitkeringsbasis = "beleid",
) -> Invoer:
    return Invoer(
        p0=D(50),
        peildatum=PEILDATUM,
        h=len(jaren),
        n=len(jaren),
        opening=OPENING,
        scenarios=tuple(
            Scenario(
                rol=rol,
                gewicht=EEN,
                jaren=jaren,
                bufferpad=(NUL,) * (len(jaren) + 1),
                terminaal=TERMINAAL,
                verkoopaanname=EconomischeVerkoop(naam="Economische waarde"),
            )
            for rol in ROLLEN
        ),
        markt=Markt(
            rf=Bronwaarde(waarde=D(".04"), bron="Risicovrije rente", peildatum=PEILDATUM),
            beta=Bronwaarde(waarde=D("1.2"), bron="Bèta", peildatum=PEILDATUM),
            erp=Bronwaarde(waarde=D(".05"), bron="Risicopremie", peildatum=PEILDATUM),
            indexrendement=Bronwaarde(waarde=D(".08"), bron="Index", peildatum=PEILDATUM),
        ),
        q=D(".10"),
        zoekinterval=GroeiInterval(ondergrens=NUL, bovengrens=D(".20")),
        marges=(D(".20"),),
        beslissende_lacunes=(),
        stresspad="negatief",
        core_fcfe_referentie=D(10),
        methode=Methode(kasstroombasis="fcfe", eindfase="perpetuiteit", uitkeringsbasis=basis),
    )


def _verkoop(bedrag: str) -> Verkoopbedrag:
    return Verkoopbedrag(naam="Expliciete verkoopprijs", bedrag_per_aandeel=D(bedrag))


def _bijna(verwacht: Decimal | str, berekend: Decimal | None) -> None:
    verwacht = D(verwacht)
    print(f"verwacht {verwacht} | berekend {berekend}")
    assert berekend is not None
    tolerantie = max(D("1e-9"), D("1e-8") * max(abs(verwacht), abs(berekend)))
    assert abs(berekend - verwacht) <= tolerantie


def _basis_bij_groei(invoer: Invoer, groei: Decimal) -> Scenariouitvoer:
    scenarios = tuple(
        replace(s, jaren=tuple(replace(jaar, omzetgroei=groei) for jaar in s.jaren))
        if s.rol == "basis"
        else s
        for s in invoer.scenarios
    )
    uitkomst = bereken(replace(invoer, scenarios=scenarios))
    return next(s for s in uitkomst.scenarios if s.rol == "basis")


def _omgekeerde_toets(invoer: Invoer) -> OmgekeerdeToets:
    # Een gevonden groei is alleen een oplossing als de gewone waardering van bereken bij die
    # groei een geldige eindfase (A.7) en dus een V0 geeft, binnen de A.13-tolerantie van P0.
    toets = bereken(invoer).omgekeerde_toets
    groei = toets.omzetgroei.waarde
    assert (toets.aantal_oplossingen > 0) == (groei is not None)
    if groei is not None:
        gewoon = _basis_bij_groei(invoer, groei).waardering
        assert gewoon.ni_norm > NUL
        assert gewoon.v0.waarde is not None
        _bijna(invoer.p0, gewoon.v0.waarde)
        assert toets.terugrekening is not None
        assert toets.terugrekening.verwacht == invoer.p0
        assert toets.terugrekening.berekend == gewoon.v0.waarde
        assert toets.terugrekening.status == "geslaagd"
    return toets


def _aansluiting(
    controles: tuple[Controle, ...], naam: str, verwacht: str, eenheid: Eenheid
) -> None:
    aansluiting = next(c for c in controles if c.naam == naam)
    print(f"{naam}: verwacht {verwacht} | berekend {aansluiting.berekend} | {aansluiting}")
    referentie = D(verwacht)
    assert aansluiting.verwacht is not None
    assert aansluiting.berekend is not None
    _bijna(referentie, aansluiting.verwacht)
    _bijna(referentie, aansluiting.berekend)
    with localcontext() as context:
        context.prec = 34
        assert aansluiting.tolerantie == max(
            D("1e-9"), D("1e-8") * max(abs(aansluiting.verwacht), abs(aansluiting.berekend))
        )
    assert aansluiting.eenheid == eenheid
    assert aansluiting.verschil == NUL
    assert aansluiting.status == "geslaagd"


def test_a12_voorbeeld_1_jaarbrug() -> None:
    invoer = _invoer(
        jaren=(
            replace(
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
            ),
        )
    )
    opening = Stand(
        omzet=D(1000), cash=D(120), bruto_schuld=D(100), aandelen=D(100), werkkapitaal=D(100)
    )
    uitkomst = bereken(
        replace(
            invoer,
            opening=opening,
            scenarios=tuple(replace(s, bufferpad=(D(50), D(50))) for s in invoer.scenarios),
        )
    ).scenarios[0]
    jaar = uitkomst.jaren[0]
    for verwacht, berekend in (
        ("1050", jaar.eind.omzet),
        ("157.5", jaar.ebit),
        ("154.9", jaar.ebt),
        ("38.725", jaar.belasting),
        ("116.175", jaar.nettowinst),
        ("31.5", jaar.afschrijvingen),
        ("21", jaar.sbc_kosten),
        ("5", jaar.delta_werkkapitaal),
        ("163.675", jaar.cfo),
        ("111.175", jaar.cash_fcf),
        ("101.175", jaar.cash_fcfe),
        ("90", jaar.eind.bruto_schuld),
        ("100.5", jaar.eind.aandelen),
        ("50.5875", jaar.dividend),
        ("0.503358209", jaar.dividend_per_aandeel),
        ("160.5875", jaar.eind.cash),
        ("110.5875", uitkomst.liquiditeit[1].ruimte),
    ):
        _bijna(verwacht, berekend)
    assert all(controle.status == "geslaagd" for controle in uitkomst.controles)


def test_a12_voorbeeld_2_eindwaarde() -> None:
    """De eindwaarde rekent met de k_e van de run (3% + 1,2 x 5% = 9%); een oude terminale
    k_e in het aannamebestand telt niet mee."""
    # Jaarwinst 100 en capex 100 laten openingscash 80 staan.
    invoer = _invoer(jaren=(replace(JAAR, ebitmarge=EEN, capexratio=EEN),))
    assert invoer.markt is not None
    invoer = replace(
        invoer,
        markt=replace(invoer.markt, rf=replace(invoer.markt.rf, waarde=D(".03"))),
        opening=replace(OPENING, cash=D(80), aandelen=D(100)),
        scenarios=tuple(
            replace(
                s,
                bufferpad=(D(30), D(30)),
                terminaal=replace(
                    TERMINAAL, groei=D(".02"), rendement_nieuw_eigen_vermogen=D(".12")
                ),
            )
            for s in invoer.scenarios
        ),
    )
    uitkomsten = []
    for oude_k_e in ("0.09", "0.13"):
        document = cast(dict[str, Any], document_van(invoer))
        for scenario in document["scenarios"]:
            scenario["terminaal"]["eigenvermogenskosten"] = oude_k_e
        uitkomsten.append(bereken(rekeninvoer(document)).scenarios[0].waardering)
    uitkomst = uitkomsten[0]
    assert uitkomsten[1] == uitkomst
    _bijna("100", uitkomst.ni_norm)
    _bijna("85", uitkomst.fcfe_n_plus_1)
    _bijna("1214.285714286", uitkomst.tv.waarde)
    _bijna("12.642857143", uitkomst.p_n.waarde)


def _voorbeeld_3() -> Invoer:
    # D = 100 * (4% - 2%) = 2 en NI_norm = 3 / (1,02 * (1 - 2/12)).
    with localcontext() as context:
        context.prec = 40
        cashbeloningsratio = D(".04") - D(3) / (D("1.02") * (EEN - D(2) / D(12))) / D(100)
        p0 = D(2) / D("1.1") + D(2) / D("1.1") ** 2 + D("39.5") / D("1.1") ** 3
    jaar = replace(JAAR, ebitmarge=D(".04"), capexratio=D(".02"))
    invoer = _invoer(jaren=(jaar,) * 3, basis="capaciteit")
    return replace(
        invoer,
        h=2,
        p0=p0,
        scenarios=tuple(
            replace(
                s,
                terminaal=replace(
                    TERMINAAL,
                    groei=D(".02"),
                    rendement_nieuw_eigen_vermogen=D(".12"),
                    cashbeloningsratio=cashbeloningsratio,
                ),
            )
            for s in invoer.scenarios
        ),
    )


def test_a12_voorbeeld_3_horizon_en_invarianten() -> None:
    invoer = _voorbeeld_3()
    scenarios = bereken(invoer).scenarios
    uitkomst = scenarios[0]
    _bijna("37.50", uitkomst.waardering.tv.waarde)
    _bijna("33.148009016", uitkomst.waardering.v0.waarde)
    _bijna("35.909090909", uitkomst.waardering.p_h.waarde)
    for variant in (replace(invoer, h=3), replace(invoer, q=D(".13")), replace(invoer, p0=D(30))):
        opnieuw = bereken(variant).scenarios[0]
        assert opnieuw.jaren == uitkomst.jaren
        assert opnieuw.waardering.v0 == uitkomst.waardering.v0
        if variant.h == invoer.h:
            assert opnieuw.waardering.p_h == uitkomst.waardering.p_h
    assert all(controle.status == "geslaagd" for controle in uitkomst.controles)
    for scenario in scenarios:
        for naam in ("normscheiding", "prijsinvariantie"):
            _aansluiting(scenario.controles, f"{naam} V0", "33.148009016", "bedrag per aandeel")
            _aansluiting(scenario.controles, f"{naam} P[H]", "35.909090909", "bedrag per aandeel")
        _aansluiting(scenario.controles, "prijsinvariantie jaarbrug", "0", "jaren")
        _aansluiting(scenario.controles, "prijsinvariantie liquiditeit", "0", "toetsmomenten")
        for poort in ("financieringstekort", "buffertekort"):
            _aansluiting(scenario.controles, f"blokkade {poort}", "0", "fractie")


def test_a12_voorbeeld_4_vervangende_koopgrens() -> None:
    invoer = _invoer()
    data = zip(invoer.scenarios, ("1", "1", "1", "2"), ("55", "88", "110", "187"), strict=True)
    uitkomst = bereken(
        replace(
            invoer,
            scenarios=tuple(
                replace(s, gewicht=D(gewicht), verkoopaanname=_verkoop(verkoop))
                for s, gewicht, verkoop in data
            ),
        )
    )
    for verwacht, scenario in zip(("50", "80", "100", "170"), uitkomst.scenarios, strict=True):
        _bijna(verwacht, scenario.koopgrens.waarde)
    _bijna("125.40", uitkomst.gewogen.verkoop.waarde)
    _bijna("114", uitkomst.gewogen.koopgrens.waarde)
    assert uitkomst.gewogen.koopgrens.status == "bruikbaar"


@pytest.mark.parametrize(
    ("cash", "soort", "tekort"),
    [(D(20), "toereikend", "0"), (D(-5), "financieringstekort", "5")],
)
def test_a12_voorbeeld_5_liquiditeit(cash: Decimal, soort: str, tekort: str) -> None:
    buffer = D(30) if cash != D(20) else D(20)
    invoer = _invoer(jaren=(replace(JAAR, cashcorrectie=cash - D(30)),))
    uitkomst = bereken(
        replace(
            invoer,
            opening=replace(OPENING, cash=D(30)),
            scenarios=tuple(replace(s, bufferpad=(D(30), buffer)) for s in invoer.scenarios),
        )
    ).scenarios[0]
    print(f"verwacht {soort} | berekend {uitkomst.liquiditeit[1].soort}")
    assert uitkomst.liquiditeit[1].soort == soort
    _bijna(tekort, uitkomst.liquiditeit[1].tekort)
    assert uitkomst.liquiditeitslabel == "tussentijdse liquiditeit niet vastgesteld"


@pytest.mark.parametrize(("verkoop", "modelprijs", "irr"), [("55", "50", ".10"), ("0", "0", "-1")])
def test_verkoopaanname_en_totaalverlies(verkoop: str, modelprijs: str, irr: str) -> None:
    jaar = replace(JAAR, ebitmarge=D(".08"), capexratio=D(".08"))
    invoer = _invoer(jaren=(jaar,))
    uitkomst = bereken(
        replace(
            invoer,
            scenarios=tuple(replace(s, verkoopaanname=_verkoop(verkoop)) for s in invoer.scenarios),
        )
    ).scenarios[0]
    _bijna("80", uitkomst.waardering.p_h.waarde)
    _bijna(verkoop, uitkomst.gekozen_verkoop.waarde)
    _bijna(modelprijs, uitkomst.horizonrendement.modelprijs.waarde)
    _bijna(modelprijs, uitkomst.koopgrens.waarde)
    _bijna(irr, uitkomst.horizonrendement.irr.waarde)
    _bijna("55", uitkomst.benodigde_verkoop_q.waarde)
    _bijna("50", uitkomst.benodigde_verkoop_nul.waarde)
    aansluiting = next(c for c in uitkomst.controles if c.naam == "horizon-IRR")
    if verkoop == "0":
        label = "\N{MINUS SIGN}100%, totaalverlies"
        reden = "Geen discontovoet brengt nul ontvangsten terug op een positieve aankoopprijs."
        print(
            f"verwacht {label}, n.v.t., {reden} | "
            f"berekend {uitkomst.horizonrendement.irr_label}, "
            f"{aansluiting.status}, {aansluiting.reden}"
        )
        assert uitkomst.horizonrendement.irr_label == label
        assert aansluiting.status == "n.v.t."
        assert aansluiting.reden == reden
    else:
        assert aansluiting.status == "geslaagd"


@pytest.mark.parametrize("gewicht", [D(".25")])
def test_gewogen_irr_en_koopgrens_op_tijdstip(gewicht: Decimal) -> None:
    invoer = _invoer(jaren=(JAAR, JAAR))
    data = zip(invoer.scenarios, (NUL, NUL, D(20), D(20)), ("80", "80", "140", "140"), strict=True)
    scenarios = tuple(
        replace(
            s,
            gewicht=gewicht,
            verkoopaanname=_verkoop(verkoop),
            jaren=(
                replace(
                    JAAR,
                    ebitmarge=D(".3"),
                    capexratio=D(".3") - dividend / D(100),
                    dividendvloer=dividend,
                ),
                JAAR,
            ),
        )
        for s, dividend, verkoop in data
    )
    gewogen = bereken(replace(invoer, p0=D(100), scenarios=scenarios)).gewogen
    _bijna("10", gewogen.dividenden[0])
    _bijna("0", gewogen.dividenden[1])
    _bijna("110", gewogen.verkoop.waarde)
    _bijna(".10", gewogen.irr.waarde)
    _bijna("100", gewogen.koopgrens.waarde)
    assert all(controle.status == "geslaagd" for controle in gewogen.controles)


def test_marge_en_indexvergelijking() -> None:
    invoer = _invoer(jaren=(replace(JAAR, ebitmarge=D(".11"), capexratio=D(".11")),))
    uitkomst = bereken(replace(invoer, p0=D(80))).scenarios[0]
    _bijna("100", uitkomst.waardering.v0.waarde)
    _bijna(".20", uitkomst.veiligheidsmarge.waarde)
    _bijna(".25", uitkomst.opwaarts_potentieel.waarde)
    _bijna("80", uitkomst.margeprijzen[0].prijs.waarde)
    assert uitkomst.indexvergelijking.status == "beperkt vergelijkbaar"
    assert uitkomst.indexvergelijking.redenen

    invoer = _voorbeeld_3()
    assert invoer.markt is not None
    index = invoer.markt.indexrendement
    eerder = replace(index, peildatum=Datum(jaar=2026, maand=11, dag=20))
    capaciteit = bereken(replace(invoer, markt=replace(invoer.markt, indexrendement=eerder)))
    assert capaciteit.waarderingslabel == "capaciteitswaardering"
    assert capaciteit.contractversie == "3.0"
    assert capaciteit.calculation_version == CALCULATION_VERSION
    assert capaciteit.methode == capaciteit.scenarios[0].methode == invoer.methode
    _bijna(".10", capaciteit.scenarios[0].langetermijnrendement.waarde)
    vergelijking = capaciteit.scenarios[0].indexvergelijking
    assert vergelijking.status == "vergelijkbaar"
    _bijna(".02", vergelijking.verschil)
    later = replace(index, peildatum=Datum(jaar=2026, maand=11, dag=22))
    markt = replace(invoer.markt, indexrendement=later)
    afwijkend = bereken(replace(invoer, markt=markt)).scenarios[0].indexvergelijking
    assert afwijkend.status == "niet vergelijkbaar"
    assert afwijkend.redenen == ("Het indexrendement is van na de peildatum van P0.",)


def test_financieringstekort_na_h_blokkeert_ook_bij_gewicht_nul() -> None:
    invoer = _invoer(jaren=(JAAR, JAAR, JAAR))
    uitgeput = replace(JAAR, cashcorrectie=D(-5))
    herstel = replace(JAAR, cashcorrectie=D(20))
    risico = replace(invoer.scenarios[0], gewicht=NUL, jaren=(JAAR, uitgeput, herstel))
    uitkomst = bereken(replace(invoer, h=1, scenarios=(risico, *invoer.scenarios[1:])))
    assert uitkomst.scenarios[0].liquiditeit[2].soort == "financieringstekort"
    assert uitkomst.scenarios[0].liquiditeit[3].soort == "toereikend"
    assert uitkomst.scenarios[0].waardering.v0.status == "niet financierbaar"
    assert uitkomst.scenarios[0].koopgrens.waarde is not None
    assert uitkomst.scenarios[0].koopgrens.status == "niet financierbaar"
    assert uitkomst.gewogen.koopgrens.status == "geblokkeerd"
    assert any(
        "negatief: Jaar 2: financieringstekort" in r for r in uitkomst.gewogen.koopgrens.redenen
    )
    _aansluiting(uitkomst.scenarios[0].controles, "blokkade financieringstekort", "1", "fractie")


def test_voorbehoud_staat_niet_in_redenen_van_uitkomsten() -> None:
    """Spec 32: voorbehouden staan alleen in de invoer, niet achter koopgrens of modelzone."""
    invoer = _invoer()
    zonder = bereken(invoer)
    tekst = "Schuldverval is onbekend."
    met = replace(invoer, beslissende_lacunes=(Voorbehoud(tekst=tekst, bron="Jaarverslag p. 3"),))
    uitkomst = bereken(met)
    zone = beslis(uitkomst.gewogen, met.q, None)[2]
    redenen = (
        *uitkomst.gewogen.koopgrens.redenen,
        *zone.redenen,
        *(r for s in uitkomst.scenarios for r in s.koopgrens.redenen),
    )
    assert not any(tekst in r for r in redenen), redenen
    assert uitkomst.gewogen.koopgrens == zonder.gewogen.koopgrens
    # R1-F1: ook de omgekeerde toets kopieert ze niet, zonder en met oplossing.
    oplosbaar = _invoer(
        jaren=(replace(JAAR, ebitmarge=D(".20"), werkkapitaalratio=D(".10")),),
        basis="capaciteit",
    )
    oplosbaar = replace(
        oplosbaar,
        opening=replace(OPENING, werkkapitaal=D(10)),
        p0=D(230) / D("1.10"),
        beslissende_lacunes=met.beslissende_lacunes,
    )
    gevonden = bereken(oplosbaar)
    assert not uitkomst.omgekeerde_toets.aantal_oplossingen
    assert gevonden.omgekeerde_toets.aantal_oplossingen
    for uit in (uitkomst, gevonden):
        assert tekst not in str(document_van(uit))
    assert all(c.status == "geslaagd" for s in uitkomst.scenarios for c in s.controles)


def test_tekstvoorbehoud_lost_op_tot_item_zonder_bron() -> None:
    """Spec 32: een oud aannamebestand met tekstvoorbehouden leest als items zonder bron."""
    document = document_van(_invoer())
    document["beslissende_lacunes"] = ["Schuldverval is onbekend."]
    invoer = rekeninvoer(document)
    assert invoer.beslissende_lacunes == (Voorbehoud(tekst="Schuldverval is onbekend.", bron=""),)
    assert document_van(invoer)["beslissende_lacunes"] == [
        {"tekst": "Schuldverval is onbekend.", "bron": ""}
    ]


@pytest.mark.parametrize("naam", ["rf"])
@pytest.mark.parametrize("veld", [None])
def test_ontbrekende_marktgegevens_melden_veldnaam(naam: str, veld: str | None) -> None:
    invoer = _invoer()
    assert invoer.markt is not None
    bronwaarde = cast(Bronwaarde, getattr(invoer.markt, naam))
    ontbrekend = cast(Bronwaarde, None)
    if veld is not None:
        ontbrekend = replace(bronwaarde, **{veld: None})  # type: ignore[arg-type]
    markt = replace(invoer.markt, **{naam: ontbrekend})  # type: ignore[arg-type]
    pad = f"markt.{naam}" if veld is None else f"markt.{naam}.{veld}"
    with pytest.raises(ValueError) as fout:
        bereken(replace(invoer, markt=markt))
    print(f"verwacht {pad} | berekend {fout.value}")
    assert str(fout.value).split()[0] == pad


@pytest.mark.parametrize(
    "veld",
    ["gewicht", "som van gewichten"],
)
def test_ongeldige_of_ontbrekende_invoer_meldt_veldnaam(veld: str) -> None:
    invoer = _invoer()
    scenario = invoer.scenarios[0]
    with pytest.raises((TypeError, ValueError), match=veld):
        match veld:
            case "opening.omzet":
                bereken(replace(invoer, opening=replace(OPENING, omzet=cast(Decimal, None))))
            case "verkoopaanname":
                variant = replace(scenario, verkoopaanname=cast(Verkoopaanname, None))
                bereken(replace(invoer, scenarios=(variant, *invoer.scenarios[1:])))
            case "bufferpad":
                bereken(
                    replace(
                        invoer, scenarios=(replace(scenario, bufferpad=()), *invoer.scenarios[1:])
                    )
                )
            case "jaren":
                bereken(
                    replace(invoer, scenarios=(replace(scenario, jaren=()), *invoer.scenarios[1:]))
                )
            case "gewicht":
                bereken(
                    replace(
                        invoer, scenarios=(replace(scenario, gewicht=D(-1)), *invoer.scenarios[1:])
                    )
                )
            case "scenarios":
                bereken(replace(invoer, scenarios=invoer.scenarios[1:]))
            case "n":
                bereken(replace(invoer, n=0))
            case "som van gewichten":
                bereken(
                    replace(
                        invoer, scenarios=tuple(replace(s, gewicht=NUL) for s in invoer.scenarios)
                    )
                )
            case "kasstroombasis":
                Methode(eindfase="perpetuiteit", uitkeringsbasis="beleid")  # type: ignore[call-arg]
            case "eindfase":
                Methode(kasstroombasis="fcfe", uitkeringsbasis="beleid")  # type: ignore[call-arg]
            case "uitkeringsbasis":
                Methode(kasstroombasis="fcfe", eindfase="perpetuiteit")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("term", "reden"),
    [
        (replace(TERMINAAL, cashbeloningsratio=D(".10")), "NI_norm"),
        # De k_e van de run (10%) is niet groter dan g.
        (replace(TERMINAAL, groei=D(".1"), rendement_nieuw_eigen_vermogen=D(".2")), "k_e"),
    ],
)
def test_ongeldige_eindfase_blokkeert_waarde_en_koopgrens(term: Terminaal, reden: str) -> None:
    invoer = _invoer(basis="capaciteit")
    variant = replace(invoer.scenarios[0], terminaal=term, verkoopaanname=_verkoop("55"))
    uitkomst = bereken(replace(invoer, scenarios=(variant, *invoer.scenarios[1:])))
    scenario = uitkomst.scenarios[0]
    assert scenario.waardering.v0.waarde is None
    assert scenario.veiligheidsmarge.waarde is None
    assert any(reden in r for r in scenario.veiligheidsmarge.redenen)
    assert scenario.koopgrens.waarde == D(50)
    assert scenario.indexvergelijking.status == "beperkt vergelijkbaar"
    assert uitkomst.gewogen.koopgrens.status == "geblokkeerd"


def test_capaciteit_telt_vrije_cash_eenmaal() -> None:
    invoer = _invoer(jaren=(replace(JAAR, capexratio=NUL),))
    normalewaarde = bereken(invoer).scenarios[0]
    capaciteit = bereken(
        replace(
            invoer,
            methode=replace(invoer.methode, uitkeringsbasis="capaciteit"),
        )
    ).scenarios[0]
    assert normalewaarde.jaren[0].dividend == NUL
    assert normalewaarde.waardering.overtollige_cash == D(10)
    assert capaciteit.jaren[0].dividend == D(10)
    assert capaciteit.waardering.overtollige_cash == NUL
    _bijna(D(110) / D("1.10"), capaciteit.waardering.v0.waarde)
    assert capaciteit.waardering.v0 == normalewaarde.waardering.v0


def test_sbc_budget_en_compensatie_naast_externe_emissie() -> None:
    # 2 SBC-aandelen, compensatie kost 2 * 4, emissie levert 9 en 3 aandelen.
    invoer = _invoer(
        jaren=(
            replace(
                JAAR,
                sbc_ratio=D(".01"),
                sbc=Beloningsbudget(afwikkelingswaarde=D(6), referentieprijs=D(3)),
                compensatie_inkoopprijs=D(4),
                emissie=Aandelentransactie(bedrag=D(9), prijs=D(3)),
            ),
        )
    )
    jaar = bereken(invoer).scenarios[0].jaren[0]
    assert jaar.sbc_addback == EEN
    assert jaar.eind.aandelen == D(4)
    assert jaar.eind.cash == D(2)


def test_omgekeerde_toets_varieert_omzet_en_herinvestering() -> None:
    # Meetbaar 8 (spec 06-rekenkern), met de telling uit R8-F3.
    invoer = _invoer(
        jaren=(replace(JAAR, ebitmarge=D(".20"), werkkapitaalratio=D(".10")),),
        basis="capaciteit",
    )
    # Op 28 cijfers rondt de handkoers omhoog. De berekende V0 op 10% ligt er net onder,
    # waardoor ook een groei vlak boven 10% bij halvering afzonderlijk voldoet aan A.13.
    # Beide liggen binnen één roosterstap en vormen één oplossing.
    with localcontext() as context:
        context.prec = 28
        koers = D(230) / D("1.10")
    invoer = replace(invoer, opening=replace(OPENING, werkkapitaal=D(10)), p0=koers)
    variant = _omgekeerde_toets(invoer)
    _bijna(".10", variant.omzetgroei.waarde)
    print(f"aantal oplossingen: verwacht 1 | berekend {variant.aantal_oplossingen}")
    assert variant.aantal_oplossingen == 1
    assert variant.vaste_invoer == invoer
    assert variant.interval == invoer.zoekinterval
    assert variant.terugrekening is not None
    _bijna(koers, variant.terugrekening.berekend)
    assert variant.terugrekening.status == "geslaagd"

    groei = variant.omzetgroei.waarde
    assert groei is not None
    basis = _basis_bij_groei(invoer, groei)
    jaar = basis.jaren[0]
    _bijna("22", jaar.ebit)
    _bijna("11", jaar.capex)
    _bijna("1", jaar.delta_werkkapitaal)
    _bijna("10", jaar.dividend_per_aandeel)
    _bijna("220", basis.waardering.p_n.waarde)

    lager = GroeiInterval(ondergrens=NUL, bovengrens=D(".05"))
    afwezig = _omgekeerde_toets(replace(invoer, zoekinterval=lager))
    assert afwezig.omzetgroei == Maat(
        None, "onbeschikbaar", ("ingeprijsde groei boven 5,0% p.j. (bovengrens zoekinterval)",)
    )
    assert afwezig.terugrekening is None
    assert afwezig.aantal_oplossingen == 0

    hoger = GroeiInterval(ondergrens=D(".15"), bovengrens=D(".20"))
    assert _omgekeerde_toets(replace(invoer, zoekinterval=hoger)).omzetgroei == Maat(
        None, "onbeschikbaar", ("ingeprijsde groei onder 15,0% p.j. (ondergrens zoekinterval)",)
    )

    # Bij extra groei daalt de beschikbare kas sterker dan de eindwaarde stijgt.
    dalend = replace(
        invoer,
        p0=D(400),
        zoekinterval=lager,
        opening=replace(invoer.opening, cash=D(100), werkkapitaal=D(300)),
        scenarios=tuple(
            replace(s, jaren=(replace(s.jaren[0], werkkapitaalratio=D(3)),))
            for s in invoer.scenarios
        ),
    )
    assert _omgekeerde_toets(dalend).omzetgroei == Maat(
        None, "onbeschikbaar", ("geen oplossing in het interval",)
    )


# Twee jaar: bij 0% groei vrije cash 9,27 en 2, P[2] = 4,8303 / 0,10 = 48,303 en
# (9,27 * 1,10 + 2 + 48,303) / 1,10² = 50.
# Zes jaar: vijf keer 6,49, dan 0, P[6] = 4,49937411 / 0,10 = 44,9937411 en
# (6,49 * (1,1⁵ + 1,1⁴ + 1,1³ + 1,1² + 1,1) + 44,9937411) / 1,1⁶ = 88,57805 / 1,771561 = 50.


def test_historische_multiples() -> None:
    koers = D(20)
    waarden = {
        "nettowinst_gewone_aandeelhouders": D(20),
        "aandelen_uitstaand": D(10),
        "bruto_schuld_totaal": D(60),
        "liquide_middelen": D(10),
        "kortlopende_beleggingen": D(5),
        "minderheidsbelangen": D(5),
        "bedrijfsresultaat_ifrs": D(30),
        "afschrijvingen_amortisatie": D(10),
    }
    uitkomst = historische_multiples(koers, waarden)
    assert uitkomst.kw.waarde == D(10)
    assert uitkomst.ev_ebitda.waarde == D("6.25")
    del waarden["minderheidsbelangen"]
    uitkomst = historische_multiples(koers, waarden)
    assert uitkomst.kw.waarde == D(10)
    assert uitkomst.ev_ebitda.waarde is None
    assert uitkomst.ev_ebitda.redenen == ("minderheidsbelangen ontbreekt",)
    nul = historische_multiples(koers, {**waarden, "nettowinst_gewone_aandeelhouders": NUL})
    assert (nul.kw.waarde, nul.kw.status) == (None, "onbeschikbaar")
    assert nul.kw.redenen == ("nettowinst_gewone_aandeelhouders is niet positief",)
    # Een run zonder opgeslagen historie houdt haar K/W uit de winst per aandeel.
    oud = historische_multiples(koers, waarden, wpa=True)
    assert oud.kw.redenen == ("wpa_verwaterd_underlying ontbreekt",)
    del waarden["nettowinst_gewone_aandeelhouders"]
    uitkomst = historische_multiples(koers, waarden)
    assert uitkomst.kw.waarde is None
    assert uitkomst.kw.redenen == ("nettowinst_gewone_aandeelhouders ontbreekt",)
    uitkomst = historische_multiples(None, waarden)
    assert uitkomst.kw.waarde is uitkomst.ev_ebitda.waarde is None
    assert uitkomst.kw.redenen == uitkomst.ev_ebitda.redenen == ("slotkoers ontbreekt",)


def test_vaste_p_fcfe() -> None:
    jaar = replace(JAAR, ebitmarge=D(".4"), capexratio=NUL, dividendvloer=EEN)
    invoer = _invoer(jaren=(jaar,))
    invoer = replace(
        invoer,
        p0=D(20),
        opening=replace(OPENING, cash=D(20), aandelen=D(10)),
        # Na dividend 1 per aandeel houdt de basis 50 kas aan, waarvan 40 buffer.
        scenarios=tuple(replace(s, bufferpad=(NUL, D(40))) for s in invoer.scenarios),
        core_fcfe_referentie=D(30),
    )
    toets = bereken(invoer).p_fcfe_toets
    assert toets.overtollige_cash_p0 == 20
    assert toets.overtollige_cash_h == 10
    assert toets.fcfe_h == 40
    assert toets.multiple == 6
    assert toets.verkoopprijs.waarde == 25
    # A.9: (dividend 1 + verkoop 25) / koers 20 - 1.
    _bijna(".30", toets.irr.waarde)
    onbruikbaar = bereken(replace(invoer, core_fcfe_referentie=NUL)).p_fcfe_toets
    assert onbruikbaar.multiple is onbruikbaar.verkoopprijs.waarde is onbruikbaar.irr.waarde is None


def test_stresspad_met_nulgewicht() -> None:
    invoer = _invoer()
    invoer = replace(
        invoer,
        p0=D(100),
        scenarios=tuple(
            replace(s, gewicht=NUL, verkoopaanname=_verkoop("60"))
            if s.rol == "negatief"
            else replace(s, verkoopaanname=_verkoop("88"))
            for s in invoer.scenarios
        ),
        verliesbudget=D(".02"),
        concentratiegrens=D(".10"),
    )
    stress = bereken(invoer).stress
    assert stress.rol == "negatief"
    assert stress.verlies_p0.waarde == D(".40")
    _bijna(".25", stress.verlies_koopgrens.waarde)
    assert stress.positielimiet == D(".05")
    assert stress.concentratiegrens_bindt is False
    assert bereken(replace(invoer, verliesbudget=None)).stress.positielimiet is None


def test_fcfe_op_h_zonder_kasrente_en_aflossing() -> None:
    """EBIT 100, schuld 100 naar 50 tegen 10%, kasrente 8 en 20% belasting: FCFE 76 (A.4)."""
    jaar = replace(
        JAAR,
        ebitmarge=EEN,
        capexratio=NUL,
        schuldrentevoet=D(".1"),
        cashrentevoet=D(".08"),
        belastingtarief=D(".2"),
        aflossing=D(50),
    )
    invoer = _met_verkoop(
        _invoer(jaren=(jaar,)), FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering")
    )
    invoer = replace(
        invoer,
        opening=replace(OPENING, cash=D(100), bruto_schuld=D(100), aandelen=D(10)),
        core_fcfe_referentie=D(50),
    )
    uitvoer = bereken(invoer)
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    brug = basis.horizonbrug
    _bijna("76", brug.fcfe)
    # De fysieke kasstroom draagt kasrente en de aflossing: 78,4 - 50.
    _bijna("28.4", basis.jaren[0].cash_fcfe)
    # Eindkas 128,4 telt eenmaal mee; de multiple werkt alleen op de terugkerende FCFE.
    _bijna("128.4", brug.overtollige_cash)
    multiple = uitvoer.p_fcfe_toets.multiple
    assert multiple is not None
    _bijna((multiple * 76 + D("128.4")) / 10, basis.gekozen_verkoop.waarde)
    assert basis.gekozen_verkoop == uitvoer.p_fcfe_toets.verkoopprijs


def test_fcfe_op_h_zonder_sbc_terugtelling() -> None:
    jaar = replace(JAAR, ebitmarge=D(".4"), capexratio=NUL, sbc_ratio=D(".05"))
    invoer = _met_verkoop(
        _invoer(jaren=(jaar,)), FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering")
    )
    invoer = replace(invoer, opening=replace(OPENING, aandelen=D(10)), core_fcfe_referentie=D(30))
    for sbc in (Cashbeloning(), Verwateringspad(fractie_openingsaandelen=D(".01"))):
        invoer = replace(
            invoer,
            scenarios=tuple(
                replace(s, jaren=(replace(s.jaren[0], sbc=sbc),)) for s in invoer.scenarios
            ),
        )
        uitvoer = bereken(invoer)
        basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
        jaar_h = basis.jaren[0]
        assert jaar_h.cash_fcf is not None
        assert basis.horizonbrug.fcfe == jaar_h.cash_fcf - jaar_h.sbc_addback == 40
        assert basis.gekozen_verkoop == uitvoer.p_fcfe_toets.verkoopprijs
    # Bij volledige terugtelling ligt de fysieke kasstroom 5 SBC boven de FCFE op H.
    assert jaar_h.cash_fcf == 45


def test_nieuwe_analyse_neemt_alleen_een_referentie_van_deze_rekenversie_over() -> None:
    analyses = Runs(cast(RunStore, _Opslag()))
    snapshot = boekjaar()
    snapshot = replace(
        snapshot,
        historie=tuple(
            {**jaar, "waarden": {k: D(v) for k, v in JAARWAARDEN.items()}, "koers": None}
            for jaar in snapshot.historie
        ),
    )
    data = aannames()
    dag = snapshot.peildatum.isoformat()
    data["p0"] = {"snapshot": "slotkoers", "datum": dag}
    cast(Document, data["opening"])["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": dag}
    ouder = analyses.maak(uuid4(), snapshot, data, None).run
    assert ouder.calculation_version == CALCULATION_VERSION

    oud = replace(ouder, calculation_version=REFERENTIEVERSIE - 1)
    uitvoer = analyses.nieuwe_analyse(ouder.effect_id, snapshot, oud).run.uitvoer
    toets = cast(Document, uitvoer["p_fcfe_toets"])
    assert toets["referentie"] is None
    assert cast(Document, toets["irr"])["redenen"] == [OUDE_REFERENTIE_REDEN]

    nieuw = analyses.nieuwe_analyse(ouder.effect_id, snapshot, ouder).run.uitvoer
    assert cast(Document, nieuw["p_fcfe_toets"])["referentie"] == 10

    # Zonder oude ouder blijft een lege referentie een ontbrekende waarde.
    data["core_fcfe_referentie"] = {"waarde": None, "reden": OUDE_REFERENTIE_REDEN}
    with pytest.raises(ValueError, match="core_fcfe_referentie vereist een waarde"):
        analyses.maak(uuid4(), snapshot, data, None)


def _met_verkoop(invoer: Invoer, aanname: Verkoopaanname) -> Invoer:
    return replace(
        invoer, scenarios=tuple(replace(s, verkoopaanname=aanname) for s in invoer.scenarios)
    )


def _ev_invoer() -> Invoer:
    invoer = _invoer(jaren=(replace(JAAR, ebitmarge=EEN, capexratio=EEN),))
    return replace(
        _met_verkoop(invoer, EvEbitdaVerkoop(naam="EV/EBITDA", ev_ebitda=D(6))),
        p0=D(40),
        q=NUL,
        opening=replace(OPENING, cash=D(50), bruto_schuld=D(300), aandelen=D(10)),
        ev_posten=EvPosten(kortlopende_beleggingen=D(10), minderheidsbelangen=D(20)),
    )


def test_ev_verkoop_en_omslag() -> None:
    invoer = _ev_invoer()
    uitkomst = bereken(invoer)
    assert uitkomst.scenarios[0].gekozen_verkoop.waarde == 34
    assert uitkomst.scenarios[0].omslagmultiple.waarde == D("6.6")
    omslag = uitkomst.gewogen_omslagmultiple.waarde
    assert omslag == D("6.8")
    scenarios = tuple(
        replace(s, verkoopaanname=EvEbitdaVerkoop(naam="Omslag", ev_ebitda=omslag))
        if s.rol != invoer.stresspad
        else s
        for s in invoer.scenarios
    )
    terug = bereken(replace(invoer, scenarios=scenarios))
    assert terug.gewogen.koopgrens.waarde == invoer.p0
    assert terug.stress.verlies_p0 == uitkomst.stress.verlies_p0


def test_eindmultiple_asml_basis() -> None:
    mln = D(1_000_000)
    brug = Horizonbrug(
        aandelen=D("385421338.84"),
        bruto_schuld=D("4390.9") * mln,
        cash=6000 * mln,
        ebit=D("27982.17") * mln,
        afschrijvingen=D("2196.91") * mln,
        nettowinst=NUL,
        fcfe=NUL,
        overtollige_cash=NUL,
        ev_posten=EvPosten(kortlopende_beleggingen=D("405.9") * mln, minderheidsbelangen=NUL),
        operationele_leases=False,
    )
    aanname = EvEbitdaVerkoop(naam="EV/EBITDA", ev_ebitda=D(27))
    prijs = Maat(D("761.5381"), "bruikbaar", ())
    einde = eindmultiple(brug, aanname, prijs)
    assert einde.status == "bruikbaar"
    assert einde.waarde == pytest.approx(D("9.659"), abs=D(".001"))

    onbruikbaar = eindmultiple(replace(brug, ebit=NUL, afschrijvingen=NUL), aanname, prijs)
    assert onbruikbaar.waarde is None and onbruikbaar.status == "onbeschikbaar"
    assert onbruikbaar.redenen
    ontbrekend = Maat(None, "onbeschikbaar", ("Perpetuïteit levert geen prijs.",))
    assert eindmultiple(brug, aanname, ontbrekend) == ontbrekend


def test_eindmultiple_fcfe_keert_de_verkoopbrug_met_overtollige_kas_om() -> None:
    uitvoer = bereken(_fcfe_invoer(D(40), D(40)))
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    brug = basis.horizonbrug
    verkoop = basis.verkoopaanname
    assert brug.overtollige_cash is not None
    assert isinstance(verkoop, FcfeVerkoop) and brug.overtollige_cash > 0
    prijs = Maat(D(25), "bruikbaar", ())
    einde = eindmultiple(brug, verkoop, prijs)
    assert einde.waarde == D(6)
    assert multipleprijs(brug, verkoop, einde) == prijs
    for aanname in (_verkoop("25"), EconomischeVerkoop(naam="Economisch")):
        einde = eindmultiple(brug, aanname, prijs)
        assert einde.waarde is None and einde.status == "niet van toepassing" and einde.redenen


@pytest.mark.parametrize(
    ("ebit", "schuld", "leases", "reden"),
    (("0", "300", "financiering", "EBITDA niet positief"),),
)
def test_ev_verkoop_blokkeert_onbruikbare_waarden(
    ebit: str, schuld: str, leases: Literal["financiering", "operationeel"], reden: str
) -> None:
    invoer = _ev_invoer()
    invoer = replace(
        invoer,
        opening=replace(invoer.opening, bruto_schuld=D(schuld)),
        methode=replace(invoer.methode, leases=leases),
        scenarios=tuple(
            replace(s, jaren=(replace(s.jaren[0], ebitmarge=D(ebit), capexratio=NUL),))
            if D(ebit) <= NUL
            else s
            for s in invoer.scenarios
        ),
    )
    uitkomst = bereken(invoer)
    for scenario in uitkomst.scenarios:
        assert scenario.gekozen_verkoop.waarde is scenario.omslagmultiple.waarde is None
        assert scenario.gekozen_verkoop.status == "onbeschikbaar"
        assert scenario.omslagmultiple.status == scenario.koopgrens.status == "geblokkeerd"
        assert reden in scenario.gekozen_verkoop.redenen[0]
        assert scenario.omslagmultiple.redenen == scenario.koopgrens.redenen
    assert uitkomst.gewogen_omslagmultiple == uitkomst.gewogen.koopgrens


def _fcfe_invoer(ebit: Decimal, fcfe: Decimal) -> Invoer:
    jaar = replace(JAAR, ebitmarge=ebit / 100, capexratio=NUL, cashcorrectie=fcfe - ebit)
    invoer = _met_verkoop(
        _invoer(jaren=(jaar,)), FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering")
    )
    return replace(
        invoer,
        p0=D(20),
        q=NUL,
        opening=replace(OPENING, cash=D(20), aandelen=D(10)),
        scenarios=tuple(replace(s, bufferpad=(NUL, D(50))) for s in invoer.scenarios),
        core_fcfe_referentie=D(30),
    )


@pytest.mark.parametrize("ebit", (D(40),))
def test_fcfe_verkoop_gebruikt_dezelfde_multiple_en_toets(ebit: Decimal) -> None:
    uitvoer = bereken(_fcfe_invoer(ebit, D(40)))
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    assert basis.horizonbrug.ev_posten is None
    assert uitvoer.p_fcfe_toets.multiple == 6
    assert basis.gekozen_verkoop == uitvoer.p_fcfe_toets.verkoopprijs
    assert basis.gekozen_verkoop.waarde == 25
    assert basis.omslagmultiple.waarde == D("4.75")


def test_fcfe_verkoop_blokkeert_niet_positieve_referentie() -> None:
    uitvoer = bereken(replace(_fcfe_invoer(D(40), D(40)), core_fcfe_referentie=NUL))
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    assert basis.gekozen_verkoop.waarde is None
    assert basis.gekozen_verkoop.status == "onbeschikbaar"
    assert basis.gekozen_verkoop.redenen[0] == "De core-FCFE-referentie is niet positief."


@pytest.mark.parametrize("fcfe", (D(0),))
def test_fcfe_verkoop_blokkeert_niet_positieve_fcfe(fcfe: Decimal) -> None:
    uitvoer = bereken(_fcfe_invoer(D(40), fcfe))
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    assert basis.gekozen_verkoop == uitvoer.p_fcfe_toets.verkoopprijs
    assert basis.gekozen_verkoop.waarde is basis.omslagmultiple.waarde is None
    assert basis.gekozen_verkoop.redenen[0] == "FCFE van jaar H niet positief"
    assert basis.omslagmultiple.redenen == basis.koopgrens.redenen
    assert basis.koopgrens.status == "geblokkeerd"


def test_omslag_k_e_zoekt_boven_g_en_rekent_terug() -> None:
    invoer = _invoer()
    assert bereken(invoer).omslag_k_e.status == "niet van toepassing"
    scenarios = tuple(
        replace(s, terminaal=replace(s.terminaal, groei=D(".02"))) for s in invoer.scenarios
    )
    invoer = replace(
        invoer,
        scenarios=scenarios,
        k_e_zoekinterval=GroeiInterval(ondergrens=D(".01"), bovengrens=D(".20")),
    )
    omslag = bereken(invoer).omslag_k_e
    assert omslag.waarde is not None and omslag.waarde > D(".02")
    markt = invoer.markt
    assert markt is not None
    with localcontext() as context:
        context.prec = 34
        rf = omslag.waarde - markt.beta.waarde * markt.erp.waarde
    terug = bereken(
        replace(
            invoer,
            markt=replace(markt, rf=replace(markt.rf, waarde=rf)),
            scenarios=scenarios,
        )
    )
    _bijna(invoer.p0, terug.gewogen.koopgrens.waarde)
    onoplosbaar = bereken(
        replace(invoer, k_e_zoekinterval=GroeiInterval(ondergrens=D(".01"), bovengrens=D(".02")))
    )
    assert onoplosbaar.omslag_k_e.redenen == ("geen oplossing in het interval",)


@pytest.mark.parametrize(
    "aanname",
    (
        EvEbitdaVerkoop(naam="EV/EBITDA", ev_ebitda=D(6)),
        FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering"),
    ),
)
def test_aannamebestand_leest_beide_multipleverkoopvormen(aanname: Verkoopaanname) -> None:
    invoer = _met_verkoop(_ev_invoer(), aanname)
    assert rekeninvoer(document_van(invoer)) == invoer


def test_aannamebestand_meldt_alle_vormfouten_samen() -> None:
    """Spec eerste-analyse-alle-weigeringen: één fout met elk gebrek, in bestandsvolgorde."""
    invoer = _invoer()
    assert rekeninvoer(document_van(invoer)) == invoer
    document = document_van(invoer)
    scenarios = cast(list[dict[str, Json]], document["scenarios"])
    for scenario in scenarios[:2]:
        jaar = cast(list[dict[str, Json]], scenario["jaren"])[0]
        del jaar["capexratio"], jaar["ebitmarge"]
    cast(list[dict[str, Json]], scenarios[1]["jaren"])[0]["onbekend"] = 1
    rollen = [scenario["rol"] for scenario in scenarios[:2]]
    with pytest.raises(ValueError) as fout:
        rekeninvoer(document)
    assert str(fout.value).splitlines() == [
        f"scenarios[{rollen[0]}].jaren[1].ebitmarge ontbreekt",
        f"scenarios[{rollen[0]}].jaren[1].capexratio ontbreekt",
        f"scenarios[{rollen[1]}].jaren[1].onbekend is geen invoerveld",
        f"scenarios[{rollen[1]}].jaren[1].ebitmarge ontbreekt",
        f"scenarios[{rollen[1]}].jaren[1].capexratio ontbreekt",
    ]


def test_kasstroom_uit_modeltoestand_en_leaseaflossing_met_omzet() -> None:
    jaar = replace(
        JAAR,
        omzetgroei=D(".1"),
        ebitmarge=D(".3"),
        afschrijvingsratio=D(".1"),
        sbc_ratio=D(".02"),
        sbc=Verwateringspad(fractie_openingsaandelen=D(".01")),
        schuldrentevoet=D(".05"),
        cashrentevoet=D(".02"),
        belastingtarief=D(".25"),
        werkkapitaalratio=D(".1"),
        overige_nietkas=D(3),
        cashcorrectie=D(2),
        capexratio=D(".08"),
        leaseaflossingsratio=D(".06"),
    )
    invoer = replace(
        _invoer(jaren=(jaar, jaar)),
        opening=replace(OPENING, cash=D(10), bruto_schuld=D(20), werkkapitaal=D(10)),
    )
    uitvoer = bereken(invoer).scenarios[0]
    j1, j2 = uitvoer.jaren
    assert j1.nettowinst == D("24.15")
    assert j1.cash_fcf == D("25.95")  # 24.15 + 11 + 2.2 + 3 + 2 - 1 - 8.8 - 6.6
    assert j2.capex == D("9.68") and j2.leaseaflossing == D("7.26")
    assert all(c.status == "geslaagd" for c in uitvoer.controles)
    assert j1.eind.bruto_schuld == j2.eind.bruto_schuld == 20
    operationeel = replace(invoer, methode=replace(invoer.methode, leases="operationeel"))
    zonder = replace(
        operationeel,
        scenarios=tuple(
            replace(s, jaren=tuple(replace(j, leaseaflossingsratio=D("NaN")) for j in s.jaren))
            for s in operationeel.scenarios
        ),
    )
    assert bereken(zonder).scenarios == bereken(operationeel).scenarios
    assert bereken(operationeel).scenarios[0].jaren[0].cash_fcf == D("32.55")
    negatief = replace(jaar, leaseaflossingsratio=D("-.01"))
    with pytest.raises(ValueError, match="leaseaflossingsratio moet niet-negatief"):
        bereken(_invoer(jaren=(negatief,)))


def test_kw_bij_p0_zonder_peildatumaandelen_valt_terug_op_boekjaaraandelen_met_reden() -> None:
    # AF-12: zonder peildatumaandelen rekent de K/W met boekjaaraandelen en noemt dat.
    jaar: Document = {
        "jaar": "2025",
        "begin": "2025-01-01",
        "einde": "2025-12-31",
        "koers": None,
        "waarden": {"nettowinst_gewone_aandeelhouders": D(20), "aandelen_uitstaand": D(10)},
    }
    uitvoer: Document = {
        "scenarios": [
            {"rol": "basis", "horizonbrug": {"operationele_leases": True, "ev_posten": None}}
        ]
    }
    historie = _historie([jaar], {"p0": D(20)}, uitvoer, None, {"aandelen": None})
    kw = cast(Document, cast(Document, historie["bij_p0"])["kw"])
    assert (kw["waarde"], kw["status"]) == (D(10), "bruikbaar")
    assert kw["redenen"] == ["aandelen per boekjaareinde 2025: geen aandelenstand op de peildatum"]
    reden = "De kwartaalstand ligt vóór de splitsing 11/10."
    na_splitsing = _historie(
        [jaar], {"p0": D(20)}, uitvoer, None, {"aandelen": None, "aandelen_reden": reden}
    )
    geweigerd = cast(Document, cast(Document, na_splitsing["bij_p0"])["kw"])
    assert geweigerd["waarde"] is None and geweigerd["redenen"] == [reden]


def test_kwaliteitsmaatstaven_asml_2025_en_noemer_nul() -> None:
    # Aanbeveling op doel: ROIC (Koller e.a.), kasconversie en FCF per aandeel uit het snapshot.
    waarden: dict[str, Json] = {
        "bedrijfsresultaat_ifrs": D("12054.0"),
        "resultaat_voor_belasting": D("12158.7"),
        "belastinglast": D("2162.4"),
        "nettowinst_gewone_aandeelhouders": D("9609.4"),
        "operationele_kasstroom": D("13826.5"),
        "capex_totaal": D("1573.6"),
        "betaalde_rente_buiten_cfo": D("114.5"),
        "leasebetalingen": D("88.7"),
        "eigen_vermogen": D("19612.2"),
        "minderheidsbelangen": D(0),
        "bruto_schuld_totaal": D("4390.9"),
        "liquide_middelen": D("12916.0"),
        "kortlopende_beleggingen": D("405.9"),
        "aandelen_uitstaand": D("387.0"),
    }
    jaar: Document = {
        "jaar": "2025",
        "begin": "2025-01-01",
        "einde": "2025-12-31",
        "koers": None,
        "waarden": waarden,
    }
    uitvoer: Document = {
        "scenarios": [
            {"rol": "basis", "horizonbrug": {"operationele_leases": True, "ev_posten": None}}
        ]
    }
    kasbasis: Json = {
        "2025": {"vindplaats": "Jaarverslag 2025", "leasebetalingen_buiten_cfo": True}
    }

    def historie(**wijziging: Decimal) -> Document:
        rij: Json = {**jaar, "waarden": {**waarden, **wijziging}}
        return _historie([rij], {"p0": D(600)}, uitvoer, kasbasis, None)

    goed = historie()
    maatstaven = cast(Document, cast(list[Document], goed["boekjaren"])[0]["maatstaven"])
    roic = cast(Decimal, cast(Document, goed["rendement_op_kapitaal"])["waarde"])
    conversie = cast(Decimal, cast(Document, maatstaven["kasconversie"])["waarde"])
    per_aandeel = cast(Decimal, cast(Document, maatstaven["fcf_per_aandeel"])["waarde"])
    assert abs(roic - D("0.9278")) <= D("0.0001")
    assert abs(conversie - D("1.2539")) <= D("0.0001")
    assert abs(per_aandeel - D("31.14")) <= D("0.01")

    fout = historie(liquide_middelen=D(30000))
    assert fout["rendement_op_kapitaal"] == {
        "waarde": None,
        "status": "niet van toepassing",
        "redenen": ["Geïnvesteerd kapitaal is niet positief."],
    }


def test_cyclus_asml_2019_2025_daling_en_te_korte_reeks() -> None:
    omzet = ["11820.0", "13978.5", "18611.0", "21173.4", "27558.5", "28262.9", "32667.3"]
    ebit = ["2716.7", "4243.8", "7043.9", "7321.0", "9511.9", "9937.1", "12054.0"]
    jaren = [str(j) for j in range(2019, 2026)]
    asml = cyclus([(j, D(o), D(e)) for j, o, e in zip(jaren, omzet, ebit, strict=True)])
    marge = cast(Document, asml["ebitmarge"])
    assert asml["boekjaren"] == 7
    assert (marge["laag_jaar"], marge["hoog_jaar"]) == ("2019", "2021")
    for veld, verwacht in (("laag", "0.2298"), ("gemiddeld", "0.3319"), ("hoog", "0.3785")):
        assert abs(cast(Decimal, marge[veld]) - D(verwacht)) <= D("0.0001")
    assert (asml["jaren_omzetdaling"], asml["grootste_omzetdaling"]) == (0, 0)

    reeks = cyclus([(str(j), D(o), D(10)) for j, o in enumerate((100, 120, 90, 110))])
    assert (reeks["jaren_omzetdaling"], reeks["grootste_omzetdaling"]) == (1, D("-0.25"))
    kort = cyclus([("2024", D(100), D(10)), ("2025", D(110), D(11))])
    assert (kort["status"], kort["redenen"]) == (
        "niet van toepassing",
        ["Minder dan drie boekjaren in het snapshot."],
    )
