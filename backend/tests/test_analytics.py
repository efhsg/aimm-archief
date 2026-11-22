"""Handberekeningen voor Analytics volgens bijlage A en de rekenkernspec."""

from dataclasses import replace
from decimal import Decimal, localcontext
from typing import Literal, cast

import pytest

from aimm.analytics._run_input import document_van, rekeninvoer
from aimm.analytics.api import bereken, historische_multiples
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
    Invoer,
    Jaarinvoer,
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
)
from aimm.application.use_cases import _multipleband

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
    eigenvermogenskosten=D(".1"),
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
    # Jaarwinst 100 en capex 100 laten openingscash 80 staan.
    invoer = _invoer(jaren=(replace(JAAR, ebitmarge=EEN, capexratio=EEN),))
    uitkomst = (
        bereken(
            replace(
                invoer,
                opening=replace(OPENING, cash=D(80), aandelen=D(100)),
                scenarios=tuple(
                    replace(
                        s,
                        bufferpad=(D(30), D(30)),
                        terminaal=replace(
                            TERMINAAL,
                            groei=D(".02"),
                            rendement_nieuw_eigen_vermogen=D(".12"),
                            eigenvermogenskosten=D(".09"),
                        ),
                    )
                    for s in invoer.scenarios
                ),
            )
        )
        .scenarios[0]
        .waardering
    )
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
        for poort in ("financieringstekort", "buffertekort", "beslissende lacune"):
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
    [
        (D(25), "buffertekort", "5"),
        (D(-5), "financieringstekort", "5"),
        (D(20), "toereikend", "0"),
    ],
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


def test_a12_damodaran_fcfe() -> None:
    # Werkblad D[1] = 5,777 * 50%. Zonder afschrijvings- of schuldcorrectie op FCFE.
    invoer = _invoer(
        jaren=(replace(JAAR, ebitmarge=D(".05777"), capexratio=D(".028885")),),
        basis="capaciteit",
    )
    markt = replace(
        invoer.markt,
        rf=replace(invoer.markt.rf, waarde=D(".07")),
        beta=replace(invoer.markt.beta, waarde=D("1.1")),
        erp=replace(invoer.markt.erp, waarde=D(".055")),
    )
    uitkomst = bereken(
        replace(
            invoer,
            markt=markt,
            scenarios=tuple(
                replace(
                    s,
                    terminaal=replace(
                        TERMINAAL,
                        groei=D(".06"),
                        rendement_nieuw_eigen_vermogen=D(".12"),
                        eigenvermogenskosten=D(".1305"),
                    ),
                )
                for s in invoer.scenarios
            ),
        )
    )
    _bijna(".1305", uitkomst.eigenvermogenskosten)
    _bijna("2.8885", uitkomst.scenarios[0].jaren[0].dividend_per_aandeel)
    _bijna("3.06181", uitkomst.scenarios[0].waardering.fcfe_n_plus_1)
    _bijna("40.97163120567375", uitkomst.scenarios[0].waardering.v0.waarde)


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


@pytest.mark.parametrize("gewicht", [EEN, D(".25")])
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
    capaciteit = bereken(invoer)
    assert capaciteit.waarderingslabel == "capaciteitswaardering"
    assert capaciteit.contractversie == "3.0"
    assert capaciteit.calculation_version == 3
    assert capaciteit.methode == capaciteit.scenarios[0].methode == invoer.methode
    _bijna(".10", capaciteit.scenarios[0].langetermijnrendement.waarde)
    _bijna(".02", capaciteit.scenarios[0].indexvergelijking.verschil)
    andere_datum = replace(
        invoer.markt.indexrendement, peildatum=Datum(jaar=2026, maand=11, dag=20)
    )
    markt = replace(invoer.markt, indexrendement=andere_datum)
    afwijkend = bereken(replace(invoer, markt=markt)).scenarios[0].indexvergelijking
    print(f"verwacht niet vergelijkbaar | berekend {afwijkend.status}")
    assert afwijkend.status == "niet vergelijkbaar"
    assert afwijkend.redenen


def test_tekort_op_opening_blijft_blokkeren_na_herstel() -> None:
    invoer = _invoer()
    uitkomst = bereken(
        replace(
            invoer,
            opening=replace(OPENING, cash=D(25)),
            scenarios=tuple(
                replace(
                    s,
                    bufferpad=(D(30), D(30)),
                    jaren=(replace(JAAR, cashcorrectie=D(35)),),
                )
                for s in invoer.scenarios
            ),
        )
    )
    scenario = uitkomst.scenarios[0]
    _bijna("5", scenario.liquiditeit[0].tekort)
    _bijna("60", scenario.liquiditeit[1].cash)
    for maat in (
        scenario.waardering.v0,
        scenario.horizonrendement.modelprijs,
        scenario.horizonrendement.irr,
    ):
        assert maat.status == "conditioneel"
        assert maat.waarde is not None
        assert maat.redenen == ("Opening: buffertekort van 5.",)
    assert uitkomst.gewogen.koopgrens.status == "geblokkeerd"
    _aansluiting(scenario.controles, "blokkade buffertekort", "1", "fractie")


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


def test_beslissende_lacune_is_aparte_poort() -> None:
    invoer = _invoer()
    assert bereken(invoer).gewogen.koopgrens.status == "bruikbaar"
    uitkomst = bereken(replace(invoer, beslissende_lacunes=("Schuldverval is onbekend.",)))
    assert uitkomst.gewogen.koopgrens.status == "geblokkeerd"
    assert uitkomst.gewogen.koopgrens.redenen == ("Schuldverval is onbekend.",)
    _aansluiting(uitkomst.scenarios[0].controles, "blokkade beslissende lacune", "1", "fractie")


@pytest.mark.parametrize("naam", ["rf", "beta", "erp", "indexrendement"])
@pytest.mark.parametrize("veld", [None, "waarde", "bron", "peildatum"])
def test_ontbrekende_marktgegevens_melden_veldnaam(naam: str, veld: str | None) -> None:
    invoer = _invoer()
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
    [
        "opening.omzet",
        "verkoopaanname",
        "bufferpad",
        "scenarios",
        "jaren",
        "n",
        "gewicht",
        "som van gewichten",
        "kasstroombasis",
        "eindfase",
        "uitkeringsbasis",
    ],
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
        (replace(TERMINAAL, groei=D("-.01")), "terminale groei"),
        (replace(TERMINAAL, groei=D(".10")), "k_e terminaal"),
        (
            replace(
                TERMINAAL,
                groei=D(".02"),
                rendement_nieuw_eigen_vermogen=D(".02"),
                eigenvermogenskosten=D(".09"),
            ),
            "R_E",
        ),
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
    print(f"verwacht geen oplossing in het interval | berekend {afwezig.omzetgroei.redenen}")
    assert afwezig.omzetgroei.waarde is None
    assert afwezig.omzetgroei.redenen == ("geen oplossing in het interval",)
    assert afwezig.terugrekening is None
    assert afwezig.aantal_oplossingen == 0


@pytest.mark.parametrize(
    ("koers", "nulpunt", "kleinste_groei"),
    [
        ("209.0909092", ".1000000006", ".10"),
        ("209.0909090", ".0999999995", ".0999999995"),
    ],
)
def test_omgekeerde_toets_voegt_roosterpunt_en_nabije_halveringskandidaat_samen(
    koers: str, nulpunt: str, kleinste_groei: str
) -> None:
    # R11-F1, op de invoer van Meetbaar 8: D = 10 en P[1] = 200(1 + groei),
    # dus groei = (1,10 P0 - 210) / 200.
    # Op het roosterpunt 10% is V0 = 230 / 1,10, binnen A.13 voor beide koersen. Roosterpunt
    # en halveringskandidaat liggen binnen één roosterstap en vormen één oplossing.
    invoer = replace(
        _invoer(
            jaren=(replace(JAAR, ebitmarge=D(".20"), werkkapitaalratio=D(".10")),),
            basis="capaciteit",
        ),
        opening=replace(OPENING, werkkapitaal=D(10)),
        p0=D(koers),
    )
    for kandidaat in (D(".10"), D(nulpunt)):
        waardering = _basis_bij_groei(invoer, kandidaat).waardering
        assert waardering.ni_norm > NUL
        _bijna(koers, waardering.v0.waarde)

    toets = _omgekeerde_toets(invoer)
    groei = toets.omzetgroei.waarde
    print(
        f"verwacht groei {kleinste_groei} en 1 oplossing | berekend {groei} "
        f"en {toets.aantal_oplossingen}"
    )
    assert groei is not None
    assert abs(groei - D(kleinste_groei)) <= D("1e-12")
    assert toets.aantal_oplossingen == 1


def test_omgekeerde_toets_vindt_raakpunt_binnen_interval() -> None:
    # R9-F1 en R10-F1.
    # Met x = 1 + groei: eindcash 200 - 2,2x - 99x², TV 100x² en geen dividend.
    # V0 = (x - 1,1)² + 198,79 raakt P0 alleen bij groei 10%.
    invoer = _invoer(
        jaren=(
            replace(JAAR, capexratio=D(".122")),
            replace(JAAR, capexratio=D("1.09")),
        )
    )
    markt = replace(invoer.markt, rf=replace(invoer.markt.rf, waarde=D("-.06")))
    variant = bereken(
        replace(
            invoer,
            p0=D("198.79"),
            markt=markt,
            opening=replace(OPENING, cash=D(200)),
            zoekinterval=GroeiInterval(ondergrens=NUL, bovengrens=D(".21")),
        )
    ).omgekeerde_toets
    _bijna(".10", variant.omzetgroei.waarde)
    assert variant.terugrekening is not None
    _bijna("198.79", variant.terugrekening.berekend)

    # R9-F1: met P0 198,790001 is (x - 1,1)² = 0,000001 bij groei 9,9% en 10,1%; bij 10%
    # ligt |V0 - P0| = 0,000001 binnen 1e-8 * 198,790001. Drie bevestigde kandidaten.
    # R10-F1: met P0 198,7900000001 is (x - 1,1)² = 1e-10 bij groei 9,999% en 10,001%; bij
    # 10% ligt |V0 - P0| = 1e-10 binnen de tolerantie. Ook drie bevestigde kandidaten.
    # In beide gevallen liggen de kandidaten binnen één roosterstap: één oplossing.
    for geval, p0, groei in (
        ("R9-F1", "198.790001", ".099"),
        ("R10-F1", "198.7900000001", ".09999"),
    ):
        raak = _omgekeerde_toets(
            replace(
                invoer,
                p0=D(p0),
                markt=markt,
                opening=replace(OPENING, cash=D(200)),
                zoekinterval=GroeiInterval(ondergrens=NUL, bovengrens=D(".21")),
            )
        )
        assert raak.terugrekening is not None
        print(
            f"{geval}: verwacht {groei}, {p0} en 1 | berekend {raak.omzetgroei.waarde}, "
            f"{raak.terugrekening.berekend} en {raak.aantal_oplossingen}"
        )
        _bijna(groei, raak.omzetgroei.waarde)
        _bijna(p0, raak.terugrekening.berekend)
        assert raak.aantal_oplossingen == 1


# Twee jaar: bij 0% groei vrije cash 9,27 en 2, P[2] = 4,8303 / 0,10 = 48,303 en
# (9,27 * 1,10 + 2 + 48,303) / 1,10² = 50.
# Zes jaar: vijf keer 6,49, dan 0, P[6] = 4,49937411 / 0,10 = 44,9937411 en
# (6,49 * (1,1⁵ + 1,1⁴ + 1,1³ + 1,1² + 1,1) + 44,9937411) / 1,1⁶ = 88,57805 / 1,771561 = 50.
@pytest.mark.parametrize(
    ("jaren", "dividenden", "p_n"),
    [
        (
            (
                replace(JAAR, ebitmarge=D(".1"), capexratio=D(".0073")),
                replace(JAAR, ebitmarge=D(".048303"), capexratio=D(".028303")),
            ),
            ("9.27", "2"),
            "48.303",
        ),
        (
            (replace(JAAR, ebitmarge=D(".1"), capexratio=D(".0351")),) * 5
            + (replace(JAAR, ebitmarge=D(".0449937411"), capexratio=D(".0449937411")),),
            ("6.49",) * 5 + ("0",),
            "44.9937411",
        ),
    ],
)
def test_omgekeerde_toets_vindt_bovengrens_bij_afrondingsruis(
    jaren: tuple[Jaarinvoer, ...], dividenden: tuple[str, ...], p_n: str
) -> None:
    # R1-F1 (twee jaar) en R2-F1 (zes jaar); de koers 50,00000001 komt uit R8-F2.
    interval = GroeiInterval(ondergrens=D("-.10"), bovengrens=NUL)
    invoer = replace(_invoer(jaren=jaren, basis="capaciteit"), zoekinterval=interval)
    uitkomst = bereken(invoer)
    scenario = next(s for s in uitkomst.scenarios if s.rol == "basis")
    for verwacht, jaar in zip(dividenden, scenario.jaren, strict=True):
        _bijna(verwacht, jaar.dividend_per_aandeel)
    _bijna(p_n, scenario.waardering.p_n.waarde)
    toets = _omgekeerde_toets(invoer)
    _bijna("0", toets.omzetgroei.waarde)
    assert toets.omzetgroei.waarde == interval.bovengrens
    assert toets.terugrekening is not None
    _bijna("50", toets.terugrekening.berekend)
    assert toets.terugrekening.status == "geslaagd"

    assert toets.aantal_oplossingen == 1

    # R8-F2: |V0 - P0| = 0,00000001 ligt binnen de A.13-tolerantie 1e-8 * 50,00000001.
    grens = _omgekeerde_toets(replace(invoer, p0=D("50.00000001")))
    print(f"P0 50,00000001: verwacht 0% | berekend {grens.omzetgroei.waarde}")
    assert grens.omzetgroei.waarde == interval.bovengrens
    assert grens.aantal_oplossingen == 1
    assert grens.terugrekening is not None
    _bijna("50", grens.terugrekening.berekend)


def test_omgekeerde_toets_begint_pas_bij_geldige_eindfase() -> None:
    # Geen reviewgeval: zoekmethode van Resultaat 3, herzien in Review-ronde 8 (P0 0,10 -> 1).
    # Winst 10(1 + groei) - 11 door rente over de vaste eindschuld, nul bij groei 10%.
    # V0 = (100(1 + groei) - 110) / 1,10 zolang de terminale winst positief is.
    # Roosterpunten 0% tot en met 10% tellen niet; 11% geeft V0 0,909 en 11,5% 1,364,
    # dus V0 = 1 bij 100(1 + groei) = 111,1, groei 11,1%.
    jaar = replace(JAAR, schuldrentevoet=D(".10"), cashcorrectie=D(11))
    invoer = _invoer(jaren=(jaar,))
    variant = _omgekeerde_toets(
        replace(invoer, p0=EEN, opening=replace(OPENING, bruto_schuld=D(110)))
    )
    assert variant.terugrekening is not None
    _bijna(".111", variant.omzetgroei.waarde)
    _bijna("1", variant.terugrekening.berekend)
    assert variant.aantal_oplossingen == 1


def test_omgekeerde_toets_vindt_oplossing_naast_grens_van_geldige_eindfase() -> None:
    # R3-F1.
    # Met x = 1 + groei: terminale winst 31x - 18x - 17 = 13x - 17, geen dividend of
    # overtollige cash, dus V0 = (13x - 17) / 0,10 / 1,10. V0 = 1 geeft 13x = 17,11, dus
    # groei 4,11/13 = 31,6153846%. De terminale winst is pas positief boven groei 4/13.
    jaar = replace(
        JAAR,
        ebitmarge=D(".31"),
        capexratio=D(".31"),
        schuldrentevoet=D(".10"),
        cashcorrectie=D(17),
    )
    invoer = _invoer(jaren=(jaar,))
    scenarios = tuple(
        replace(s, terminaal=replace(TERMINAAL, cashbeloningsratio=D(".18")))
        for s in invoer.scenarios
    )
    toets = _omgekeerde_toets(
        replace(
            invoer,
            p0=EEN,
            opening=replace(OPENING, bruto_schuld=D(170)),
            scenarios=scenarios,
            zoekinterval=GroeiInterval(ondergrens=D("-.20"), bovengrens=D(".50")),
        )
    )
    _bijna(D("4.11") / 13, toets.omzetgroei.waarde)
    assert toets.terugrekening is not None
    _bijna("1", toets.terugrekening.berekend)
    assert toets.terugrekening.status == "geslaagd"


def test_omgekeerde_toets_neemt_open_grens_van_eindfase_niet_als_oplossing() -> None:
    # R4-F1.
    # Met x = 1 + groei: terminale winst 32x - 20x - 15 = 12x - 15, nul bij groei 25%.
    # Dividend 1,10 en eindcash 0, dus V0 = (1,10 + (12x - 15) / 0,10) / 1,10
    # = 1 + (12x - 15) / 0,11. Bij elke geldige groei is V0 > 1; V0 = 2 bij groei 3,11/12.
    jaar = replace(
        JAAR,
        ebitmarge=D(".32"),
        capexratio=D(".32"),
        schuldrentevoet=D(".10"),
        cashcorrectie=D(15),
        dividendvloer=D("1.10"),
    )
    invoer = _invoer(jaren=(jaar,))
    scenarios = tuple(
        replace(s, terminaal=replace(TERMINAAL, cashbeloningsratio=D(".20")))
        for s in invoer.scenarios
    )
    invoer = replace(
        invoer,
        p0=EEN,
        opening=replace(OPENING, cash=D("1.10"), bruto_schuld=D(150)),
        scenarios=scenarios,
        zoekinterval=GroeiInterval(ondergrens=D("-.20"), bovengrens=D(".50")),
    )
    afwezig = _omgekeerde_toets(invoer)
    print(f"verwacht geen oplossing in het interval | berekend {afwezig.omzetgroei.redenen}")
    assert afwezig.omzetgroei.waarde is None
    assert afwezig.omzetgroei.redenen == ("geen oplossing in het interval",)
    assert afwezig.terugrekening is None
    assert afwezig.aantal_oplossingen == 0

    toets = _omgekeerde_toets(replace(invoer, p0=D(2)))
    _bijna(D("3.11") / 12, toets.omzetgroei.waarde)
    assert toets.terugrekening is not None
    _bijna("2", toets.terugrekening.berekend)
    assert toets.terugrekening.status == "geslaagd"


def test_omgekeerde_toets_vergelijkt_exact_naast_open_grens_van_eindfase() -> None:
    # R5-F1.
    # Met x = 1 + groei: EBIT en capex elk 0,128x^t en schuldrente 0,25 per jaar, dus
    # eindcash 131,30 - 3 * 0,25 - (5 + 15 + 110,55) = 0 en terminale winst 0,128x³ - 0,25,
    # nul bij groei 25%. Op tijdstip 3: 5 * 1,21 + 15 * 1,10 + 110,55 = 133,10 = 100 * 1,331.
    # V0 = 100 + (1,28x³ - 2,5) / 1,331 ligt dus bij elke geldige groei boven 100.
    # Bij groei 30%: omzet 219,7, terminale winst 0,281216 - 0,25 = 0,031216, TV 0,31216 en
    # V0 = (133,10 + 0,31216) / 1,331 = 133,41216 / 1,331.
    jaren = tuple(
        replace(
            JAAR,
            ebitmarge=D(".00128"),
            capexratio=D(".00128"),
            schuldrentevoet=D(".10"),
            dividendvloer=D(vloer),
        )
        for vloer in ("5", "15", "110.55")
    )
    invoer = replace(
        _invoer(jaren=jaren),
        p0=D(100),
        opening=replace(OPENING, cash=D("131.30"), bruto_schuld=D("2.50")),
        zoekinterval=GroeiInterval(ondergrens=D("-.20"), bovengrens=D(".50")),
    )
    afwezig = _omgekeerde_toets(invoer)
    print(f"verwacht geen oplossing in het interval | berekend {afwezig.omzetgroei}")
    assert afwezig.omzetgroei.waarde is None
    assert afwezig.omzetgroei.redenen == ("geen oplossing in het interval",)
    assert afwezig.terugrekening is None
    assert afwezig.aantal_oplossingen == 0

    koers = D("133.41216") / D("1.331")
    toets = _omgekeerde_toets(replace(invoer, p0=koers))
    _bijna(".30", toets.omzetgroei.waarde)
    assert toets.omzetgroei.status == "bruikbaar"
    assert toets.terugrekening is not None
    _bijna(koers, toets.terugrekening.berekend)
    assert toets.terugrekening.status == "geslaagd"

    basis = _basis_bij_groei(invoer, D(".30"))
    for verwacht, jaar in zip(("5", "15", "110.55"), basis.jaren, strict=True):
        _bijna(verwacht, jaar.dividend_per_aandeel)
    _bijna("0", basis.jaren[-1].eind.cash)
    _bijna("0.031216", basis.waardering.ni_norm)
    _bijna("0.31216", basis.waardering.tv.waarde)
    _bijna(koers, basis.waardering.v0.waarde)


def test_omgekeerde_toets_verwerpt_groei_zonder_geldige_gewone_waardering() -> None:
    # R6-F1.
    # Met x = 1 + groei: EBIT en capex elk 0,16x^t en schuldrente 0,25 per jaar, dus de vrije
    # cash is 100,25 - 0,25 = 100 en 253,25 - 0,25 = 253, uitgekeerd over drie aandelen.
    # Op tijdstip 2: 100 * 1,10 + 253 = 363 = 3 * 100 * 1,21. Terminale winst 0,16x² - 0,25,
    # nul bij groei 25%. V0 = 100 + (1,6x² - 2,5) / 3,63 ligt dus bij elke geldige groei
    # boven 100. Bij groei 30%: terminale winst 0,2704 - 0,25 = 0,0204, TV 0,204 en
    # V0 = (363 + 0,204) / 3,63 = 363,204 / 3,63.
    jaren = tuple(
        replace(
            JAAR,
            ebitmarge=D(".0016"),
            capexratio=D(".0016"),
            schuldrentevoet=D(".10"),
            cashcorrectie=D(correctie),
        )
        for correctie in ("100.25", "253.25")
    )
    invoer = replace(
        _invoer(jaren=jaren, basis="capaciteit"),
        p0=D(100),
        opening=replace(OPENING, aandelen=D(3), bruto_schuld=D("2.50")),
        zoekinterval=GroeiInterval(ondergrens=D("-.20"), bovengrens=D(".50")),
    )
    afwezig = _omgekeerde_toets(invoer)
    print(f"verwacht geen oplossing in het interval | berekend {afwezig.omzetgroei}")
    assert afwezig.omzetgroei.waarde is None
    assert afwezig.omzetgroei.redenen == ("geen oplossing in het interval",)
    assert afwezig.terugrekening is None
    assert afwezig.aantal_oplossingen == 0

    koers = D("363.204") / D("3.63")
    toets = _omgekeerde_toets(replace(invoer, p0=koers))
    _bijna(".30", toets.omzetgroei.waarde)
    assert toets.omzetgroei.status == "bruikbaar"
    assert toets.terugrekening is not None
    _bijna(koers, toets.terugrekening.berekend)

    basis = _basis_bij_groei(invoer, D(".30"))
    for verwacht, jaar in zip((D(100) / 3, D(253) / 3), basis.jaren, strict=True):
        _bijna(verwacht, jaar.dividend_per_aandeel)
    _bijna("0", basis.jaren[-1].eind.cash)
    _bijna("0.0204", basis.waardering.ni_norm)
    _bijna("0.204", basis.waardering.tv.waarde)
    _bijna(koers, basis.waardering.v0.waarde)


def test_omgekeerde_toets_zoekt_door_na_afgewezen_kandidaat() -> None:
    # R7-F1: de invoer van R6-F1 met EBIT-marges 2,7% en 0,16%, capexratio's 0% en 2,86% en
    # cashcorrecties 96,875 en 257,46875; x = 1 + groei, schuldrente 0,25 per jaar.
    # Vrije cash 96,625 + 2,7x en 257,21875 - 2,7x², NI_norm = 0,16x² - 0,25 (open grens
    # bij 25%), TV = 1,6x² - 2,5. Op tijdstip 2 met 3 * 1,21 = 3,63:
    # V0 = 100 - 1,1(x - 1,25)(x - 1,45) / 3,63, dus V0 > 100 op (25%, 45%).
    # Bij 45%: (100,54 * 1,10 + 251,542 + 0,864) / 3,63 = 100.
    jaren = tuple(
        replace(
            JAAR,
            ebitmarge=D(marge),
            capexratio=D(capex),
            schuldrentevoet=D(".10"),
            cashcorrectie=D(correctie),
        )
        for marge, capex, correctie in (
            (".027", "0", "96.875"),
            (".0016", ".0286", "257.46875"),
        )
    )
    invoer = replace(
        _invoer(jaren=jaren, basis="capaciteit"),
        p0=D(100),
        opening=replace(OPENING, aandelen=D(3), bruto_schuld=D("2.50")),
        zoekinterval=GroeiInterval(ondergrens=D("-.20"), bovengrens=D(".50")),
    )
    toets = _omgekeerde_toets(invoer)
    assert toets.terugrekening is not None
    print(
        f"R7-F1: verwacht 45%, 100 en 1 oplossing | berekend {toets.omzetgroei.waarde}, "
        f"{toets.terugrekening.berekend} en {toets.aantal_oplossingen}"
    )
    _bijna(".45", toets.omzetgroei.waarde)
    # De afzonderlijk afgeronde dividenden geven op 45% een V0 net onder 100.
    # Links van 45% ligt de tekenwissel. De halveringskandidaat en 45% voldoen beide en
    # liggen binnen één roosterstap: één oplossing.
    assert toets.omzetgroei.waarde is not None and toets.omzetgroei.waarde < D(".45")
    assert toets.aantal_oplossingen == 1
    _bijna("100", toets.terugrekening.berekend)

    # Twee echte oplossingen blijven twee: V0 - 100 = 1,1(x - 1,25)(1,45 - x) / 3,63 is
    # 1/440 als (x - 1,25)(1,45 - x) = 0,0075, dus bij groei 30% en 40%.
    twee = _omgekeerde_toets(replace(invoer, p0=D(100) + EEN / D(440)))
    print(
        f"R7-F1, P0 100 + 1/440: verwacht 30% en 2 | berekend {twee.omzetgroei.waarde} "
        f"en {twee.aantal_oplossingen}"
    )
    _bijna(".30", twee.omzetgroei.waarde)
    assert twee.aantal_oplossingen == 2

    basis = _basis_bij_groei(invoer, D(".45"))
    for verwacht, jaar in zip((D("100.54") / 3, D("251.542") / 3), basis.jaren, strict=True):
        _bijna(verwacht, jaar.dividend_per_aandeel)
    _bijna("0", basis.jaren[-1].eind.cash)
    _bijna("0.0864", basis.waardering.ni_norm)
    _bijna("0.864", basis.waardering.tv.waarde)
    _bijna("100", basis.waardering.v0.waarde)
    # Bij 30%: 1,1 * 0,05 * 0,15 / 3,63 = 0,00825 / 3,63 boven 100.
    _bijna(
        D(100) + D(".00825") / D("3.63"), _basis_bij_groei(invoer, D(".30")).waardering.v0.waarde
    )


def test_historische_multiples() -> None:
    koers = D(20)
    waarden = {
        "wpa_verwaterd_underlying": D(2),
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
    uitkomst = historische_multiples(koers, {**waarden, "wpa_verwaterd_underlying": NUL})
    assert uitkomst.kw.waarde is None
    assert "wpa_verwaterd_underlying" in uitkomst.kw.redenen[0]
    uitkomst = historische_multiples(None, waarden)
    assert uitkomst.kw.waarde is uitkomst.ev_ebitda.waarde is None
    assert uitkomst.kw.redenen == uitkomst.ev_ebitda.redenen == ("slotkoers ontbreekt",)


def test_vaste_p_fcfe() -> None:
    jaar = replace(JAAR, ebitmarge=D(".4"), capexratio=NUL)
    invoer = _invoer(jaren=(jaar,))
    invoer = replace(
        invoer,
        p0=D(20),
        opening=replace(OPENING, cash=D(20), aandelen=D(10)),
        # Bij gelijkblijvend cashbeleid houdt de basis 60 kas aan, waarvan 50 buffer.
        scenarios=tuple(replace(s, bufferpad=(NUL, D(50))) for s in invoer.scenarios),
        core_fcfe_referentie=D(30),
    )
    toets = bereken(invoer).p_fcfe_toets
    assert toets.overtollige_cash_p0 == 20
    assert toets.overtollige_cash_h == 10
    assert toets.fcfe_h == 40
    assert toets.multiple == 6
    assert toets.verkoopprijs.waarde == 25
    _bijna(".25", toets.irr.waarde)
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


@pytest.mark.parametrize(
    ("ebit", "schuld", "leases", "reden"),
    (
        ("0", "300", "financiering", "EBITDA niet positief"),
        ("-1", "300", "financiering", "EBITDA niet positief"),
        ("1", "300", "operationeel", "Beperkt vergelijkbaar"),
        ("1", "700", "financiering", "nettoschuld boven ondernemingswaarde"),
    ),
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


def test_historische_ev_band_neemt_alleen_positieve_ebitda_op() -> None:
    posten = {
        "aandelen_uitstaand": D(10),
        "bruto_schuld_totaal": NUL,
        "liquide_middelen": NUL,
        "kortlopende_beleggingen": NUL,
        "minderheidsbelangen": NUL,
        "afschrijvingen_amortisatie": NUL,
    }
    historie: list[tuple[str, Decimal]] = []
    for jaar, ebit in (("2024", D(-10)), ("2025", D(20))):
        maat = historische_multiples(D(10), {**posten, "bedrijfsresultaat_ifrs": ebit}).ev_ebitda
        if maat.waarde is None:
            assert maat.status == "onbeschikbaar" and maat.redenen == ("EBITDA niet positief",)
            assert _multipleband(historie)["reden"]
        else:
            historie.append((jaar, maat.waarde))
    assert _multipleband(historie) == {"jaren": ["2025"], "laag": D(5), "hoog": D(5)}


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


@pytest.mark.parametrize("ebit", (D(40), D(-10)))
def test_fcfe_verkoop_gebruikt_dezelfde_multiple_en_toets(ebit: Decimal) -> None:
    uitvoer = bereken(_fcfe_invoer(ebit, D(40)))
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    assert basis.horizonbrug.ev_posten is None
    assert uitvoer.p_fcfe_toets.multiple == 6
    assert basis.gekozen_verkoop == uitvoer.p_fcfe_toets.verkoopprijs
    assert basis.gekozen_verkoop.waarde == 25
    assert basis.omslagmultiple.waarde == D("4.75")


@pytest.mark.parametrize("fcfe", (D(0), D(-10)))
def test_fcfe_verkoop_blokkeert_niet_positieve_fcfe(fcfe: Decimal) -> None:
    uitvoer = bereken(_fcfe_invoer(D(40), fcfe))
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    assert basis.gekozen_verkoop == uitvoer.p_fcfe_toets.verkoopprijs
    assert basis.gekozen_verkoop.waarde is basis.omslagmultiple.waarde is None
    assert basis.gekozen_verkoop.redenen[0] == "FCFE van jaar H niet positief"
    assert basis.omslagmultiple.redenen == basis.koopgrens.redenen
    assert basis.koopgrens.status == "geblokkeerd"


@pytest.mark.parametrize(
    ("referentie", "p0", "reden"),
    ((D(0), D(20), "core-FCFE-referentie"), (D(30), D(1), "negatieve verkoopprijs")),
)
def test_fcfe_verkoop_blokkeert_onbruikbare_referentie_of_prijs(
    referentie: Decimal, p0: Decimal, reden: str
) -> None:
    invoer = replace(_fcfe_invoer(D(40), D(40)), p0=p0, core_fcfe_referentie=referentie)
    uitvoer = bereken(invoer)
    basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
    assert basis.gekozen_verkoop == uitvoer.p_fcfe_toets.verkoopprijs
    assert basis.gekozen_verkoop.waarde is basis.omslagmultiple.waarde is None
    assert reden in basis.gekozen_verkoop.redenen[0]
    assert basis.koopgrens.status == "geblokkeerd"


def test_gewogen_omslagmultiple_zonder_passende_maat() -> None:
    assert bereken(_invoer()).gewogen_omslagmultiple.status == "niet van toepassing"
    invoer = _ev_invoer()
    scenarios = tuple(
        replace(s, verkoopaanname=FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering"))
        if s.rol == "basis"
        else s
        for s in invoer.scenarios
    )
    assert bereken(replace(invoer, scenarios=scenarios)).gewogen_omslagmultiple.status == (
        "niet van toepassing"
    )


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
    with localcontext() as context:
        context.prec = 34
        rf = omslag.waarde - markt.beta.waarde * markt.erp.waarde
    terug = bereken(
        replace(
            invoer,
            markt=replace(markt, rf=replace(markt.rf, waarde=rf)),
            scenarios=tuple(
                replace(s, terminaal=replace(s.terminaal, eigenvermogenskosten=omslag.waarde))
                for s in scenarios
            ),
        )
    )
    _bijna(invoer.p0, terug.gewogen.koopgrens.waarde)
    onoplosbaar = bereken(
        replace(invoer, k_e_zoekinterval=GroeiInterval(ondergrens=D(".01"), bovengrens=D(".02")))
    )
    assert onoplosbaar.omslag_k_e.redenen == ("geen oplossing in het interval",)


def test_omslag_k_e_tussen_g_en_eerste_geldige_roosterpunt() -> None:
    invoer = _invoer(jaren=(replace(JAAR, ebitmarge=D(".0011"), capexratio=D(".0011")),))
    k_e = D(".022")
    scenarios = tuple(
        replace(s, terminaal=replace(s.terminaal, groei=D(".02"), eigenvermogenskosten=k_e))
        for s in invoer.scenarios
    )
    invoer = replace(invoer, p0=D("40.80"), scenarios=scenarios)
    markt = invoer.markt
    rf = k_e - markt.beta.waarde * markt.erp.waarde
    terug = bereken(replace(invoer, markt=replace(markt, rf=replace(markt.rf, waarde=rf))))
    assert terug.scenarios[0].waardering.fcfe_n_plus_1 == D(".08976")
    assert terug.gewogen.koopgrens.waarde == D("40.80")

    omslag = bereken(
        replace(
            invoer,
            k_e_zoekinterval=GroeiInterval(ondergrens=D(".019"), bovengrens=D(".024")),
        )
    ).omslag_k_e
    assert omslag.waarde == k_e
    assert omslag.status == "bruikbaar"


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
