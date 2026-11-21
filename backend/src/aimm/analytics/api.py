"""Publieke berekening voor Analytics."""

from collections.abc import Callable
from dataclasses import fields, replace
from decimal import Context, Decimal, localcontext

from aimm.analytics.contracts import (
    Aandelentransactie,
    Beloningsbudget,
    Bronwaarde,
    Cashbeloning,
    Controle,
    EconomischeVerkoop,
    GroeiInterval,
    Invoer,
    Jaarbrug,
    Jaarinvoer,
    Liquiditeit,
    Maat,
    Markt,
    OmgekeerdeToets,
    Scenario,
    Scenariouitvoer,
    Stand,
    Terminaal,
    Uitvoer,
    Verkoopbedrag,
    Verwateringspad,
    Waardering,
)
from aimm.analytics.projection import (
    EEN,
    NUL,
    Helling,
    brugcontroles,
    controle,
    kwalificeer,
    liquiditeit,
    projecteer,
)
from aimm.analytics.returns import (
    benodigde_verkoop,
    bisectie,
    blokkadecontroles,
    financieringsstatus,
    horizonrendement,
    koopgrens,
    langetermijnrendement,
    veiligheidsmaten,
    vergelijk_index,
    weeg_scenarios,
)
from aimm.analytics.valuation import (
    fcfe_perpetuiteit,
    waardehelling,
    waarderingscontroles,
    waarderingsstatus,
)

__all__ = ("bereken",)

CALCULATION_VERSION = 1
_CONTRACTVERSIE = "2.0"
_ROLLEN = ("negatief", "bescheiden tegenvaller", "basis", "positief")
_LIQUIDITEITSLABEL = "tussentijdse liquiditeit niet vastgesteld"


def _decimaal(pad: str, waarde: Decimal) -> None:
    """A.2: ieder vereist getal is een eindige Decimal."""
    if not isinstance(waarde, Decimal) or not waarde.is_finite():
        raise ValueError(f"{pad} vereist een eindige Decimal")


def _decimalen(
    pad: str,
    invoer: Aandelentransactie
    | Beloningsbudget
    | Invoer
    | Jaarinvoer
    | Bronwaarde
    | Scenario
    | Verkoopbedrag
    | Verwateringspad
    | Terminaal
    | Stand
    | GroeiInterval,
) -> None:
    """A.2: valideren van de verplichte decimale velden van een invoerobject."""
    for veld in fields(invoer):
        if veld.type is Decimal:
            _decimaal(f"{pad}.{veld.name}", getattr(invoer, veld.name))


def _niet_negatief(pad: str, **waarden: Decimal) -> None:
    """A.2: valideer de invoervelden waarvan een negatief bedrag ongeldig is."""
    for veld, waarde in waarden.items():
        if waarde < NUL:
            raise ValueError(f"{pad}.{veld} moet niet-negatief zijn")


def _valideer_sbc(pad: str, jaar: Jaarinvoer) -> None:
    """A.2 en A.5: één expliciete afwikkeling met een geldige aandelenbasis."""
    sbc = jaar.sbc
    match sbc:
        case Cashbeloning():
            pass
        case Verwateringspad():
            _decimalen(f"{pad}.sbc", sbc)
            _niet_negatief(f"{pad}.sbc", fractie_openingsaandelen=sbc.fractie_openingsaandelen)
        case Beloningsbudget():
            _decimalen(f"{pad}.sbc", sbc)
            _niet_negatief(f"{pad}.sbc", afwikkelingswaarde=sbc.afwikkelingswaarde)
            if sbc.referentieprijs <= NUL:
                raise ValueError(f"{pad}.sbc.referentieprijs moet positief zijn")
        case _:
            raise ValueError(f"{pad}.sbc vereist een expliciete afwikkeling")
    if jaar.compensatie_inkoopprijs is not None:
        _decimaal(f"{pad}.compensatie_inkoopprijs", jaar.compensatie_inkoopprijs)
        if jaar.compensatie_inkoopprijs <= NUL:
            raise ValueError(f"{pad}.compensatie_inkoopprijs moet positief zijn")


def _valideer_jaar(pad: str, jaar: Jaarinvoer) -> None:
    """A.2 en A.4-A.5: valideer de ratio's, stromen en prijzen van één jaar."""
    if not isinstance(jaar, Jaarinvoer):
        raise ValueError(f"{pad} vereist volledige jaarinvoer")
    _decimalen(pad, jaar)
    _niet_negatief(
        pad,
        afschrijvingsratio=jaar.afschrijvingsratio,
        sbc_ratio=jaar.sbc_ratio,
        capexratio=jaar.capexratio,
        nieuwe_schuld=jaar.nieuwe_schuld,
        aflossing=jaar.aflossing,
        dividendvloer=jaar.dividendvloer,
    )
    if jaar.omzetgroei <= -EEN:
        raise ValueError(f"{pad}.omzetgroei moet groter zijn dan -100%")
    for veld, waarde in (("belastingtarief", jaar.belastingtarief), ("payout", jaar.payout)):
        if not NUL <= waarde <= EEN:
            raise ValueError(f"{pad}.{veld} moet tussen 0 en 1 liggen")
    if jaar.cashbeleid not in ("vasthouden", "inkoop", "dividend boven de buffer"):
        raise ValueError(f"{pad}.cashbeleid vereist een geldige keuze")
    _valideer_sbc(pad, jaar)
    for naam, transactie in (
        ("emissie", jaar.emissie),
        ("vrijwillige_inkoop", jaar.vrijwillige_inkoop),
    ):
        if transactie is not None:
            _decimalen(f"{pad}.{naam}", transactie)
            _niet_negatief(f"{pad}.{naam}", bedrag=transactie.bedrag)
            if transactie.prijs <= NUL:
                raise ValueError(f"{pad}.{naam}.prijs moet positief zijn")


def _valideer_verkoop(pad: str, scenario: Scenario) -> None:
    """A.7: een expliciete, benoemde verkoopaanname is verplicht."""
    verkoop = scenario.verkoopaanname
    if not isinstance(verkoop, EconomischeVerkoop | Verkoopbedrag) or not verkoop.naam.strip():
        raise ValueError(f"{pad}.verkoopaanname vereist een benoemde aanname")
    if isinstance(verkoop, Verkoopbedrag):
        _decimalen(f"{pad}.verkoopaanname", verkoop)
        _niet_negatief(f"{pad}.verkoopaanname", bedrag_per_aandeel=verkoop.bedrag_per_aandeel)


def _valideer_scenario(scenario: Scenario, n: int) -> None:
    """A.2-A.3 en A.6: een volledig jaar- en bufferpad per scenariorol."""
    pad = f"scenarios[{scenario.rol}]"
    _decimalen(pad, scenario)
    _niet_negatief(pad, gewicht=scenario.gewicht)
    if scenario.jaren is None or len(scenario.jaren) != n:
        raise ValueError(f"{pad}.jaren vereist {n} jaarwaarden")
    if scenario.bufferpad is None or len(scenario.bufferpad) != n + 1:
        raise ValueError(f"{pad}.bufferpad vereist de opening en {n} jaarwaarden")
    for tijd, buffer in enumerate(scenario.bufferpad):
        _decimaal(f"{pad}.bufferpad[{tijd}]", buffer)
        if buffer < NUL:
            raise ValueError(f"{pad}.bufferpad[{tijd}] moet niet-negatief zijn")
    for tijd, jaar in enumerate(scenario.jaren, 1):
        _valideer_jaar(f"{pad}.jaren[{tijd}]", jaar)
    if not isinstance(scenario.terminaal, Terminaal):
        raise ValueError(f"{pad}.terminaal vereist expliciete eindfase-invoer")
    _decimalen(f"{pad}.terminaal", scenario.terminaal)
    _niet_negatief(f"{pad}.terminaal", cashbeloningsratio=scenario.terminaal.cashbeloningsratio)
    _valideer_verkoop(pad, scenario)


def _valideer_methode(invoer: Invoer) -> None:
    """A.1 en A.7: gebruik alleen de expliciet ondersteunde methodevelden."""
    methode = invoer.methode
    if methode.kasstroombasis != "fcfe":
        raise ValueError("methode.kasstroombasis vereist fcfe")
    if methode.eindfase != "perpetuiteit":
        raise ValueError("methode.eindfase vereist perpetuiteit")
    if methode.uitkeringsbasis not in ("beleid", "capaciteit"):
        raise ValueError("methode.uitkeringsbasis vereist beleid of capaciteit")


def _valideer_tijdas_en_opening(invoer: Invoer) -> None:
    """A.2: valideer de jaargrenzen, aankoopkoers en beginbalans."""
    if type(invoer.h) is not int or invoer.h <= 0:
        raise ValueError("h moet een positief geheel getal zijn")
    if type(invoer.n) is not int or invoer.n < invoer.h:
        raise ValueError("n moet een geheel getal zijn en minstens h zijn")
    if invoer.peildatum is None:
        raise ValueError("peildatum van p0 is vereist")
    if invoer.p0 <= NUL:
        raise ValueError("p0 moet positief zijn")
    _decimalen("opening", invoer.opening)
    _niet_negatief("opening", cash=invoer.opening.cash, bruto_schuld=invoer.opening.bruto_schuld)
    if invoer.opening.omzet <= NUL:
        raise ValueError("opening.omzet moet positief zijn")
    if invoer.opening.aandelen <= NUL:
        raise ValueError("opening.aandelen moet positief zijn")


def _kapitaalkosten(invoer: Invoer) -> Decimal:
    """A.8: valideer de marktbronnen en bepaal k_e uit CAPM."""
    markt = invoer.markt
    if not isinstance(markt, Markt):
        raise ValueError("markt vereist expliciete marktgegevens")
    for naam, bronwaarde in (
        ("rf", markt.rf),
        ("beta", markt.beta),
        ("erp", markt.erp),
        ("indexrendement", markt.indexrendement),
    ):
        pad = f"markt.{naam}"
        if not isinstance(bronwaarde, Bronwaarde):
            raise ValueError(f"{pad} vereist een waarde met bron en peildatum")
        _decimalen(pad, bronwaarde)
        if not bronwaarde.bron or not bronwaarde.bron.strip():
            raise ValueError(f"{pad}.bron is vereist")
        if bronwaarde.peildatum is None:
            raise ValueError(f"{pad}.peildatum is vereist")
    k_e = markt.rf.waarde + markt.beta.waarde * markt.erp.waarde
    if k_e <= -EEN:
        raise ValueError("k_e uit rf + beta * erp moet groter zijn dan -100%")
    return k_e


def _valideer_invoer(invoer: Invoer) -> None:
    """A.1-A.3, A.9-A.11: valideer modelbereik, vaste rollen, norm en zoekinterval."""
    _decimalen("invoer", invoer)
    _valideer_tijdas_en_opening(invoer)
    _valideer_methode(invoer)
    rollen = tuple(scenario.rol for scenario in invoer.scenarios) if invoer.scenarios else ()
    if len(rollen) != len(_ROLLEN) or set(rollen) != set(_ROLLEN):
        ontbreekt = ", ".join(rol for rol in _ROLLEN if rol not in rollen)
        raise ValueError(f"scenarios vereist vier unieke rollen. Ontbrekend: {ontbreekt or 'geen'}")
    for scenario in invoer.scenarios:
        _valideer_scenario(scenario, invoer.n)
    if not any(scenario.gewicht for scenario in invoer.scenarios):
        raise ValueError("som van gewichten moet positief zijn")
    if invoer.q <= -EEN:
        raise ValueError("q moet groter zijn dan -100%")
    interval = invoer.zoekinterval
    _decimalen("zoekinterval", interval)
    if not -EEN < interval.ondergrens <= interval.bovengrens:
        raise ValueError("zoekinterval vereist -100% < ondergrens ≤ bovengrens")
    for marge in invoer.marges:
        _decimaal("marges", marge)
    if any(not reden.strip() for reden in invoer.beslissende_lacunes):
        raise ValueError("beslissende_lacunes vereist een reden per lacune")


def _economisch_scenario(
    invoer: Invoer, scenario: Scenario, k_e: Decimal
) -> tuple[tuple[Jaarbrug, ...], tuple[Liquiditeit, ...], Waardering]:
    """A.4-A.8: bereken jaarbrug, liquiditeit en economische waardering."""
    jaren = projecteer(invoer.opening, scenario, invoer.methode.uitkeringsbasis)
    pad = liquiditeit(jaren, scenario.bufferpad)
    waarde = fcfe_perpetuiteit(jaren, scenario.terminaal, scenario.bufferpad[-1], invoer.h, k_e)
    return jaren, pad, waarde


def _invariantiecontroles(
    invoer: Invoer,
    scenario: Scenario,
    jaren: tuple[Jaarbrug, ...],
    pad: tuple[Liquiditeit, ...],
    waardering: Waardering,
) -> tuple[Controle, ...]:
    """A.13: herbereken afzonderlijk met een andere norm en aankoopprijs."""
    normvariant = replace(invoer, q=invoer.q / 2 if invoer.q else EEN)
    prijsvariant = replace(invoer, p0=invoer.p0 / 2)
    _, _, normwaarde = _economisch_scenario(normvariant, scenario, _kapitaalkosten(normvariant))
    prijsjaren, prijspad, prijswaarde = _economisch_scenario(
        prijsvariant, scenario, _kapitaalkosten(prijsvariant)
    )
    controles = [
        controle(
            "prijsinvariantie jaarbrug",
            NUL,
            Decimal(sum(a != b for a, b in zip(jaren, prijsjaren, strict=True))),
            "jaren",
        ),
        controle(
            "prijsinvariantie liquiditeit",
            NUL,
            Decimal(sum(a != b for a, b in zip(pad, prijspad, strict=True))),
            "toetsmomenten",
        ),
    ]
    for naam, verwacht, berekend in (
        ("normscheiding V0", waardering.v0, normwaarde.v0),
        ("normscheiding P[H]", waardering.p_h, normwaarde.p_h),
        ("prijsinvariantie V0", waardering.v0, prijswaarde.v0),
        ("prijsinvariantie P[H]", waardering.p_h, prijswaarde.p_h),
    ):
        if verwacht.waarde is None or berekend.waarde is None:
            onbeschikbaar = verwacht.waarde is None and berekend.waarde is None
            controles.append(
                Controle(
                    naam=naam,
                    verwacht=verwacht.waarde,
                    berekend=berekend.waarde,
                    verschil=None,
                    eenheid="bedrag per aandeel",
                    tolerantie=None,
                    status="n.v.t." if onbeschikbaar else "afwijking",
                    reden=(
                        " ".join(verwacht.redenen)
                        if onbeschikbaar
                        else "De variant verandert de beschikbaarheid van de waardering."
                    ),
                )
            )
        else:
            controles.append(controle(naam, verwacht.waarde, berekend.waarde, "bedrag per aandeel"))
    return tuple(controles)


def _bereken_scenario(
    invoer: Invoer,
    scenario: Scenario,
    k_e: Decimal,
    totaalgewicht: Decimal,
) -> Scenariouitvoer:
    """A.4-A.10 en A.13: sluit de jaarbrug, waardering en persoonlijke maten op elkaar aan."""
    jaren, pad, waardering = _economisch_scenario(invoer, scenario, k_e)
    status, redenen = financieringsstatus(pad)
    waardering = waarderingsstatus(waardering, status, redenen)
    verkoop = waardering.p_h
    if isinstance(scenario.verkoopaanname, Verkoopbedrag):
        verkoop = Maat(scenario.verkoopaanname.bedrag_per_aandeel, status, redenen)
    dividenden = tuple(jaar.dividend_per_aandeel for jaar in jaren)
    horizon, controles = horizonrendement(invoer.p0, invoer.q, dividenden[: invoer.h], verkoop)
    langetermijn = langetermijnrendement(
        invoer,
        jaren,
        waardering,
        scenario.terminaal.groei,
    )
    marge, potentieel, prijzen = veiligheidsmaten(invoer.p0, waardering.v0, invoer.marges)
    grens = koopgrens(horizon.modelprijs, waardering.v0, invoer.beslissende_lacunes)
    return Scenariouitvoer(
        rol=scenario.rol,
        gewicht=scenario.gewicht / totaalgewicht,
        methode=invoer.methode,
        jaren=jaren,
        liquiditeit=pad,
        liquiditeitslabel=_LIQUIDITEITSLABEL,
        waardering=waardering,
        verkoopaanname=scenario.verkoopaanname,
        gekozen_verkoop=verkoop,
        horizonrendement=horizon,
        koopgrens=grens,
        langetermijnrendement=langetermijn,
        indexvergelijking=vergelijk_index(langetermijn, invoer),
        benodigde_verkoop_q=Maat(
            benodigde_verkoop(invoer.p0, dividenden[: invoer.h], invoer.q), status, redenen
        ),
        benodigde_verkoop_nul=Maat(
            benodigde_verkoop(invoer.p0, dividenden[: invoer.h], NUL), status, redenen
        ),
        veiligheidsmarge=marge,
        opwaarts_potentieel=potentieel,
        margeprijzen=prijzen,
        controles=(
            *brugcontroles(jaren),
            *waarderingscontroles(waardering, jaren, scenario.terminaal, invoer.h, k_e),
            *controles,
            *_invariantiecontroles(invoer, scenario, jaren, pad, waardering),
            *blokkadecontroles(pad, invoer.beslissende_lacunes, grens),
        ),
    )


def _groeivariant(scenario: Scenario, groei: Decimal) -> Scenario:
    """A.11: zet uniforme groei, met behoud van de marge-, capex- en WC-ratio's."""
    return replace(
        scenario,
        jaren=tuple(replace(jaar, omzetgroei=groei) for jaar in scenario.jaren),
    )


def _omgekeerde_toets(invoer: Invoer, basis: Scenario) -> OmgekeerdeToets:
    """A.11: zoek een groei die de volledig herberekende waarde laat aansluiten op P0."""
    koers = +invoer.p0
    resolutie = koers.next_plus() - koers
    # Op rekenprecisie p stapelt de afronding van jaarbrug, TV en disconto zich op tot meer
    # dan één stap van P0. Op 2p blijft die opgestapelde fout vele ordes onder één stap van
    # P0 op precisie p. Daarom loopt de hele toets op 2p: k_e uit CAPM, de geldige
    # zoekgrenzen, het zoeken en de terugrekening. Een grens is zo geldig op de precisie
    # waarop ze ook wordt gewaardeerd.
    with localcontext() as context:
        context.prec *= 2
        return _toets_op_precisie(invoer, basis, _kapitaalkosten(invoer), resolutie)


def _toets_op_precisie(
    invoer: Invoer, basis: Scenario, k_e: Decimal, resolutie: Decimal
) -> OmgekeerdeToets:
    """A.11 en A.13: los de groei op en reken V0 bij die groei terug naar P0."""
    interval = invoer.zoekinterval
    groei = _zoek_groei(invoer, basis, k_e, resolutie)
    if groei is not None:
        variant = _groeivariant(basis, groei)
        jaren = projecteer(invoer.opening, variant, invoer.methode.uitkeringsbasis)
        v0 = fcfe_perpetuiteit(jaren, basis.terminaal, basis.bufferpad[-1], invoer.h, k_e).v0
        if v0.waarde is not None:
            terugrekening = controle(
                "V0 bij opgeloste groei", invoer.p0, v0.waarde, "bedrag per aandeel"
            )
            if terugrekening.status == "geslaagd":
                status, redenen = financieringsstatus(liquiditeit(jaren, basis.bufferpad))
                maat = kwalificeer(Maat(groei, "bruikbaar", ()), status, redenen)
                return OmgekeerdeToets(
                    interval=interval,
                    vaste_invoer=invoer,
                    omzetgroei=maat,
                    terugrekening=terugrekening,
                )
    return OmgekeerdeToets(
        interval=interval,
        vaste_invoer=invoer,
        omzetgroei=Maat(None, "onbeschikbaar", ("geen oplossing in het interval",)),
        terugrekening=None,
    )


def _geldige_grens(
    ongeldig: Decimal,
    geldig: Decimal,
    verschil: Callable[[Decimal], Decimal | None],
) -> Decimal:
    """A.7 en A.11: beperk het zoekinterval tot een positieve terminale winst."""
    # Eindomzet is monotoon in de uniforme groei. Winst is daarop lineair vóór belasting,
    # met vaste eindschuld. Daardoor is het geldige deel van het interval aaneengesloten.
    while True:
        midden = geldig + (ongeldig - geldig) / 2
        if midden in (geldig, ongeldig):
            return geldig
        if verschil(midden) is None:
            ongeldig = midden
        else:
            geldig = midden


def _zoek_groei(
    invoer: Invoer, basis: Scenario, k_e: Decimal, resolutie: Decimal
) -> Decimal | None:
    """A.11: zoek een koersoplossing op het geldige deel van het opgegeven interval."""

    def waardeverschil(groei: Decimal) -> tuple[Decimal | None, tuple[Jaarbrug, ...]]:
        variant = _groeivariant(basis, groei)
        jaren = projecteer(invoer.opening, variant, invoer.methode.uitkeringsbasis)
        waarde = fcfe_perpetuiteit(jaren, basis.terminaal, basis.bufferpad[-1], invoer.h, k_e)
        verschil = None if waarde.v0.waarde is None else waarde.v0.waarde - invoer.p0
        return verschil, jaren

    def verschil(groei: Decimal) -> Decimal | None:
        return waardeverschil(groei)[0]

    def helling(jaren: tuple[Jaarbrug, ...], laag: Decimal, hoog: Decimal) -> Helling:
        return waardehelling(basis, jaren, laag, hoog, k_e)

    laag, hoog = invoer.zoekinterval.ondergrens, invoer.zoekinterval.bovengrens
    laag_geldig = verschil(laag) is not None
    hoog_geldig = verschil(hoog) is not None
    if not laag_geldig and not hoog_geldig:
        return None
    if not laag_geldig:
        laag = _geldige_grens(laag, hoog, verschil)
    if not hoog_geldig:
        hoog = _geldige_grens(hoog, laag, verschil)

    def grensverschil(groei: Decimal, opgegeven: bool) -> Decimal:
        verschil = waardeverschil(groei)[0]
        if verschil is None:
            raise ArithmeticError("De eindfase is ongeldig binnen het geldige zoekinterval")
        # Een opgegeven intervalgrens is gesloten: een verschil binnen één stap van P0 op
        # precisie p is V0 = P0; een groter verschil heeft op 2p een betrouwbaar teken.
        # Waar NI_norm = 0 is het zoekgebied open (A.7): daar telt alleen het teken.
        if opgegeven and abs(verschil) <= resolutie:
            return NUL
        return +verschil

    return _zoek_nulpunt(
        (laag, grensverschil(laag, laag_geldig), not laag_geldig),
        (hoog, grensverschil(hoog, hoog_geldig), not hoog_geldig),
        waardeverschil,
        helling,
    )


def _zoek_nulpunt(
    ondergrens: tuple[Decimal, Decimal, bool],
    bovengrens: tuple[Decimal, Decimal, bool],
    waardeverschil: Callable[[Decimal], tuple[Decimal | None, tuple[Jaarbrug, ...]]],
    helling: Callable[[tuple[Jaarbrug, ...], Decimal, Decimal], Helling],
) -> Decimal | None:
    """A.11: grens deelintervallen af met de maximale waardeverandering, ook bij raakpunten."""
    laag, v_laag, _ = ondergrens
    hoog, v_hoog, _ = bovengrens
    # Een open grens naast NI_norm = 0 is zelf nooit een oplossing; nul heeft daar geen teken.
    open_nul = {grens for grens, v, open_ in (ondergrens, bovengrens) if open_ and v == NUL}

    def verschil(punt: Decimal) -> Decimal:
        resultaat, _ = waardeverschil(punt)
        if resultaat is None:
            raise ArithmeticError("De eindfase is ongeldig binnen het geldige zoekinterval")
        return resultaat

    def teken_wisselt(a: Decimal, b: Decimal) -> bool:
        return bool(a) and bool(b) and a.is_signed() != b.is_signed()

    intervallen = [(laag, hoog, v_laag, v_hoog)]
    while intervallen:
        onder, boven, v_onder, v_boven = intervallen.pop()
        if v_onder == NUL and onder not in open_nul:
            return onder
        if v_boven == NUL and boven not in open_nul:
            return boven
        if teken_wisselt(v_onder, v_boven):
            return bisectie(verschil, onder, boven, v_onder, v_boven)
        midden = onder + (boven - onder) / 2
        if midden in (onder, boven):
            continue
        v_midden, jaren = waardeverschil(midden)
        if v_midden is None:
            raise ArithmeticError("De eindfase is ongeldig binnen het geldige zoekinterval")
        if v_midden == NUL:
            return midden
        if teken_wisselt(v_onder, v_midden):
            return bisectie(verschil, onder, midden, v_onder, v_midden)
        afgeleide = helling(jaren, onder, boven)
        straal = max(midden - onder, boven - midden)
        if afgeleide.laag >= NUL or afgeleide.hoog <= NUL:
            continue
        if abs(v_midden) > afgeleide.bereik(straal):
            continue
        intervallen.extend(((midden, boven, v_midden, v_boven), (onder, midden, v_onder, v_midden)))
    return None


def bereken(invoer: Invoer) -> Uitvoer:
    """A.1-A.13: reken vier expliciete scenario's en de omgekeerde toets zuiver door."""
    with localcontext(Context(prec=34)):
        _valideer_invoer(invoer)
        k_e = _kapitaalkosten(invoer)
        totaalgewicht = sum((scenario.gewicht for scenario in invoer.scenarios), NUL)
        scenarios = tuple(
            _bereken_scenario(invoer, scenario, k_e, totaalgewicht) for scenario in invoer.scenarios
        )
        basis = next(scenario for scenario in invoer.scenarios if scenario.rol == "basis")
        label = (
            "capaciteitswaardering"
            if invoer.methode.uitkeringsbasis == "capaciteit"
            else "waardering op dividendbeleid"
        )
        return Uitvoer(
            methode=invoer.methode,
            waarderingslabel=label,
            calculation_version=CALCULATION_VERSION,
            contractversie=_CONTRACTVERSIE,
            eigenvermogenskosten=k_e,
            scenarios=scenarios,
            gewogen=weeg_scenarios(invoer, scenarios),
            omgekeerde_toets=_omgekeerde_toets(invoer, basis),
        )
