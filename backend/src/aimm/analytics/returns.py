"""Interne persoonlijke prijsgrenzen en rendementen op expliciete ontvangsten."""

from collections.abc import Callable
from decimal import Decimal

from aimm.analytics.contracts import (
    Bronwaarde,
    Controle,
    EvEbitdaVerkoop,
    FcfeToets,
    FcfeVerkoop,
    GewogenUitvoer,
    Horizonbrug,
    Horizonrendement,
    Indexvergelijking,
    Invoer,
    Jaarbrug,
    Liquiditeit,
    Maat,
    Margeprijs,
    Multipleverkoop,
    Scenariouitvoer,
    ScenarioVoorWeging,
    Status,
    Stresstoets,
    Verkoopaanname,
    Verkoopbedrag,
    Waardering,
)
from aimm.analytics.projection import EEN, NUL, controle, kwalificeer
from aimm.analytics.valuation import EBITDA_REDEN, LEASE_REDEN, economische_pv, ev_correctie

GEEN_OPLOSSING = Maat(None, "onbeschikbaar", ("geen oplossing in het interval",))

TOTAALVERLIES = "\N{MINUS SIGN}100%, totaalverlies"
_TOTAALVERLIES_REDEN = (
    "Geen discontovoet brengt nul ontvangsten terug op een positieve aankoopprijs."
)


def bisectie(
    verschil: Callable[[Decimal], Decimal],
    laag: Decimal,
    hoog: Decimal,
    verschil_laag: Decimal,
    verschil_hoog: Decimal,
) -> Decimal:
    """A.9 en A.11: verfijn een ingesloten nulpunt tot op rekenprecisie."""
    while verschil_laag and verschil_hoog:
        midden = laag + (hoog - laag) / 2
        if midden in (laag, hoog):
            break
        verschil_midden = verschil(midden)
        if verschil_midden.is_signed() == verschil_laag.is_signed():
            laag, verschil_laag = midden, verschil_midden
        else:
            hoog, verschil_hoog = midden, verschil_midden
    return laag if abs(verschil_laag) <= abs(verschil_hoog) else hoog


def _irr(p0: Decimal, dividenden: tuple[Decimal, ...], verkoop: Decimal) -> Decimal:
    """A.9: los de conventionele IRR op via de positieve discontofactor."""
    ontvangsten = (*dividenden[:-1], dividenden[-1] + verkoop)

    def verschil(factor: Decimal) -> Decimal:
        return (
            sum(
                (bedrag * factor**jaar for jaar, bedrag in enumerate(ontvangsten, 1) if bedrag), NUL
            )
            - p0
        )

    hoog = EEN
    verschil_hoog = verschil(hoog)
    while verschil_hoog < NUL:
        hoog *= 2
        verschil_hoog = verschil(hoog)
    factor = bisectie(verschil, NUL, hoog, -p0, verschil_hoog)
    return EEN / factor - EEN


def horizonprijs(q: Decimal, dividenden: tuple[Decimal, ...], verkoop: Maat) -> Maat:
    """A.8-A.10: waardeer de gekozen verkoop en dividenden tegen de norm."""
    if verkoop.waarde is None:
        return verkoop
    return Maat(economische_pv(dividenden, verkoop.waarde, q), verkoop.status, verkoop.redenen)


def horizonrendement(
    p0: Decimal,
    q: Decimal,
    dividenden: tuple[Decimal, ...],
    verkoop: Maat,
) -> tuple[Horizonrendement, tuple[Controle, ...]]:
    """A.8-A.10 en A.13: waardeer de gekozen verkoop en reken IRR en norm na."""
    prijs = verkoop.waarde
    modelprijs = horizonprijs(q, dividenden, verkoop)
    modelwaarde = modelprijs.waarde
    if prijs is None or modelwaarde is None:
        return Horizonrendement(modelprijs=verkoop, irr=verkoop, irr_label=None), (
            _irr_niet_van_toepassing(" ".join(verkoop.redenen), p0),
        )

    normcontrole = controle(
        "norm q op gekozen verkoop",
        prijs,
        benodigde_verkoop(modelwaarde, dividenden, q),
        "bedrag per aandeel",
    )
    if prijs == NUL and not any(dividenden):
        irr = Maat(-EEN, verkoop.status, verkoop.redenen)
        return Horizonrendement(modelprijs=modelprijs, irr=irr, irr_label=TOTAALVERLIES), (
            normcontrole,
            _irr_niet_van_toepassing(_TOTAALVERLIES_REDEN, p0),
        )

    rendement = _irr(p0, dividenden, prijs)
    irr = Maat(rendement, verkoop.status, verkoop.redenen)
    return Horizonrendement(modelprijs=modelprijs, irr=irr, irr_label=None), (
        normcontrole,
        controle(
            "horizon-IRR", p0, economische_pv(dividenden, prijs, rendement), "bedrag per aandeel"
        ),
    )


def _irr_niet_van_toepassing(reden: str, p0: Decimal) -> Controle:
    """A.13: leg vast waarom de IRR niet naar de aankoopprijs kan worden teruggerekend."""
    return Controle(
        naam="horizon-IRR",
        verwacht=p0,
        berekend=None,
        verschil=None,
        eenheid="bedrag per aandeel",
        tolerantie=None,
        status="n.v.t.",
        reden=reden,
    )


def _lt_rendement(
    p0: Decimal,
    dividenden: tuple[Decimal, ...],
    vervolgkasstroom: Decimal,
    groei: Decimal,
) -> Decimal:
    """A.9: waardeer ook de perpetuïteit tegen het gezochte rendement r > g."""

    def verschil(afstand_tot_groei: Decimal) -> Decimal:
        # Vermenigvuldig de prijsvergelijking met r - g om op de ondergrens te kunnen toetsen.
        voet = groei + afstand_tot_groei
        return (
            economische_pv(dividenden, NUL, voet) - p0
        ) * afstand_tot_groei + vervolgkasstroom / (EEN + voet) ** len(dividenden)

    boven = EEN
    verschil_boven = verschil(boven)
    while verschil_boven > NUL:
        boven *= 2
        verschil_boven = verschil(boven)
    return groei + bisectie(verschil, NUL, boven, verschil(NUL), verschil_boven)


def langetermijnrendement(
    invoer: Invoer,
    jaren: tuple[Jaarbrug, ...],
    waarde: Waardering,
    groei: Decimal,
) -> Maat:
    """A.9: gebruik uitsluitend een volledig uitkeerbare reeks en geldige perpetuïteit."""
    if invoer.methode.uitkeringsbasis == "beleid":
        return Maat(None, "onbeschikbaar", ("Het beleidspad is geen capaciteitswaardering.",))
    if waarde.fcfe_n_plus_1 is None or jaren[-1].eind.aandelen is None:
        return Maat(None, "onbeschikbaar", waarde.v0.redenen)
    dividenden = tuple(jaar.dividendbedrag_per_aandeel for jaar in jaren)
    vervolgkasstroom = waarde.fcfe_n_plus_1 / jaren[-1].eind.aandelen
    rendement = _lt_rendement(invoer.p0, dividenden, vervolgkasstroom, groei)
    if rendement <= groei:
        return Maat(None, "onbeschikbaar", ("Geen oplosbaar rendement boven de terminale groei.",))
    return Maat(rendement, waarde.v0.status, waarde.v0.redenen)


def vergelijk_index(rendement: Maat, invoer: Invoer) -> Indexvergelijking:
    """A.8-A.9: vergelijk gelijke maten met indexrendement van uiterlijk de peildatum van P0."""
    if invoer.markt is None:
        return Indexvergelijking(
            indexrendement=None,
            status="niet vergelijkbaar",
            verschil=None,
            redenen=("Marktgegevens ontbreken.",),
        )
    index = invoer.markt.indexrendement
    indexdatum, p0_datum = index.peildatum, invoer.peildatum
    if (indexdatum.jaar, indexdatum.maand, indexdatum.dag) > (
        p0_datum.jaar,
        p0_datum.maand,
        p0_datum.dag,
    ):
        return Indexvergelijking(
            indexrendement=index,
            status="niet vergelijkbaar",
            verschil=None,
            redenen=("Het indexrendement is van na de peildatum van P0.",),
        )
    if beperking := invoer.markt.indexbeperking:
        return Indexvergelijking(
            indexrendement=index,
            status="beperkt vergelijkbaar",
            verschil=None,
            redenen=(beperking, *rendement.redenen),
        )
    return _vergelijk_langetermijnrendement(index, rendement)


def _vergelijk_langetermijnrendement(index: Bronwaarde, rendement: Maat) -> Indexvergelijking:
    """A.8: toon het verschil alleen wanneer de langetermijnmaat beschikbaar is."""
    if rendement.waarde is None or rendement.status == "niet financierbaar":
        return Indexvergelijking(
            indexrendement=index,
            status="beperkt vergelijkbaar",
            verschil=None,
            redenen=rendement.redenen,
        )
    return Indexvergelijking(
        indexrendement=index,
        status="vergelijkbaar",
        verschil=rendement.waarde - index.waarde,
        redenen=rendement.redenen,
    )


def benodigde_verkoop(p0: Decimal, dividenden: tuple[Decimal, ...], q: Decimal) -> Decimal:
    """A.9: reken het na dividenden resterende prijsdeel door naar H."""
    return (p0 - economische_pv(dividenden, NUL, q)) * (EEN + q) ** len(dividenden)


def veiligheidsmaten(
    p0: Decimal,
    v0: Maat,
    marges: tuple[Decimal, ...],
) -> tuple[Maat, Maat, tuple[Margeprijs, ...]]:
    """A.9: bereken marge, opwaarts potentieel en prijs bij marge op positieve bruikbare V0."""
    waarde = v0.waarde
    if waarde is None or waarde <= NUL or v0.status == "niet financierbaar":
        zonder_waarde = Maat(
            None,
            v0.status if v0.redenen else "onbeschikbaar",
            v0.redenen or ("De veiligheidsmaten vereisen een positieve V0.",),
        )
        return zonder_waarde, zonder_waarde, tuple(Margeprijs(m, zonder_waarde) for m in marges)
    return (
        Maat(EEN - p0 / waarde, v0.status, v0.redenen),
        Maat(waarde / p0 - EEN, v0.status, v0.redenen),
        tuple(Margeprijs(m, Maat(waarde * (EEN - m), v0.status, v0.redenen)) for m in marges),
    )


def financieringsstatus(pad: tuple[Liquiditeit, ...]) -> tuple[Status, tuple[str, ...]]:
    """A.6: een tekort op enig gemeten tijdstip blijft gelden voor het hele pad."""
    redenen = tuple(
        f"{'Opening' if moment.jaar == 0 else f'Jaar {moment.jaar}'}: "
        f"{moment.soort} van {moment.tekort}."
        for moment in pad
        if moment.soort != "toereikend"
    )
    if any(moment.soort == "financieringstekort" for moment in pad):
        return "niet financierbaar", redenen
    return ("conditioneel" if redenen else "bruikbaar"), redenen


def koopgrens(modelprijs: Maat, v0: Maat) -> Maat:
    """A.10: behoud de deelgrens; voorbehouden staan alleen in de opgeloste invoer."""
    redenen = tuple(dict.fromkeys((*modelprijs.redenen, *v0.redenen)))
    if modelprijs.status == "niet financierbaar":
        return Maat(modelprijs.waarde, modelprijs.status, redenen)
    geblokkeerd = modelprijs.status != "bruikbaar" or v0.status != "bruikbaar"
    return Maat(modelprijs.waarde, "geblokkeerd" if geblokkeerd else "bruikbaar", redenen)


def blokkadecontroles(pad: tuple[Liquiditeit, ...], grens: Maat) -> tuple[Controle, ...]:
    """A.13: een aanwezig beletsel vereist een blokkade van K_s."""
    geblokkeerd = grens.status != "bruikbaar"
    return tuple(
        controle(
            f"blokkade {naam}", Decimal(aanwezig), Decimal(aanwezig and geblokkeerd), "fractie"
        )
        for naam, aanwezig in (
            ("financieringstekort", any(moment.cash < NUL for moment in pad)),
            ("buffertekort", any(NUL <= moment.cash < moment.buffer for moment in pad)),
        )
    )


def _gewogen_verkoop(scenarios: tuple[ScenarioVoorWeging, ...]) -> Maat:
    """A.10: weeg de gekozen verkopen en vermeld liquiditeitsproblemen uit de scenario's."""
    totaal = NUL
    redenen: list[str] = []
    status: Status = "bruikbaar"
    for scenario in scenarios:
        if scenario.gewicht == NUL:
            continue
        verkoop = scenario.gekozen_verkoop
        redenen.extend(f"{scenario.rol}: {reden}" for reden in verkoop.redenen)
        if verkoop.waarde is None:
            status = "onbeschikbaar"
        else:
            totaal += scenario.gewicht * verkoop.waarde
            if status != "onbeschikbaar" and (
                verkoop.status == "niet financierbaar" or status == "bruikbaar"
            ):
                status = verkoop.status
    return Maat(None if status == "onbeschikbaar" else totaal, status, tuple(redenen))


def weeg_scenarios(invoer: Invoer, scenarios: tuple[ScenarioVoorWeging, ...]) -> GewogenUitvoer:
    """A.10: weeg ontvangsten per tijdstip, bereken IRR en weeg de afzonderlijke K_s."""
    dividenden = tuple(
        sum(
            (
                scenario.gewicht * scenario.jaren[tijd].dividendbedrag_per_aandeel
                for scenario in scenarios
            ),
            NUL,
        )
        for tijd in range(invoer.h)
        if invoer.opening.aandelen is not None
    )
    verkoop = _gewogen_verkoop(scenarios)
    horizon, controles = horizonrendement(invoer.p0, invoer.q, dividenden, verkoop)
    waarden = [(s.gewicht, s.koopgrens.waarde) for s in scenarios if s.gewicht > NUL]
    waarde = (
        None
        if any(grens is None for _, grens in waarden)
        else sum((gewicht * grens for gewicht, grens in waarden if grens is not None), NUL)
    )
    redenen = tuple(dict.fromkeys(f"{s.rol}: {r}" for s in scenarios for r in s.koopgrens.redenen))
    geblokkeerd = any(s.koopgrens.status != "bruikbaar" for s in scenarios)
    grens = Maat(waarde, "geblokkeerd" if geblokkeerd else "bruikbaar", redenen)
    if waarde is not None and horizon.modelprijs.waarde is not None:
        controles += (
            controle("gewogen koopgrens", waarde, horizon.modelprijs.waarde, "bedrag per aandeel"),
        )
    return GewogenUitvoer(
        dividenden=dividenden,
        verkoop=verkoop,
        koopgrens=grens,
        irr=horizon.irr,
        irr_label=horizon.irr_label,
        controles=controles,
    )


def stresstoets(invoer: Invoer, scenario: Scenariouitvoer, grens: Maat) -> Stresstoets:
    """A.10: ongedisconteerd verlies op het gekozen pad, onafhankelijk van zijn gewicht."""
    verkoop = scenario.gekozen_verkoop
    verlies_p0 = verlies_grens = verkoop
    if verkoop.waarde is not None:
        ontvangst = verkoop.waarde + sum(
            (jaar.dividendbedrag_per_aandeel for jaar in scenario.jaren[: invoer.h]), NUL
        )
        verlies_p0 = Maat(EEN - ontvangst / invoer.p0, verkoop.status, verkoop.redenen)
        if grens.status == "bruikbaar" and grens.waarde is not None and grens.waarde > NUL:
            verlies_grens = Maat(EEN - ontvangst / grens.waarde, verkoop.status, verkoop.redenen)
        else:
            verlies_grens = Maat(None, "onbeschikbaar", ("Geen positieve bruikbare K(q).",))

    limiet = bindt = None
    verlies = verlies_p0.waarde
    budget, concentratie = invoer.verliesbudget, invoer.concentratiegrens
    if verlies is not None and budget is not None and concentratie is not None:
        plafond = budget / verlies if verlies > NUL else concentratie
        limiet = min(plafond, concentratie)
        bindt = concentratie <= plafond
    return Stresstoets(
        rol=scenario.rol,
        verlies_p0=verlies_p0,
        verlies_koopgrens=verlies_grens,
        positielimiet=limiet,
        concentratiegrens_bindt=bindt,
    )


def niet_van_toepassing(reden: str) -> Maat:
    return Maat(None, "niet van toepassing", (reden,))


OUDE_REFERENTIE_REDEN = "Referentie van vóór deze rekenversie kan SBC terugtellen."


def huidige_fcfe_multiple(invoer: Invoer, cash_p0: Decimal) -> Maat:
    if invoer.opening.aandelen is None:
        return Maat(None, "onbeschikbaar", ("Aandelenstand op de peildatum ontbreekt.",))
    if invoer.core_fcfe_referentie is None:
        return Maat(None, "onbeschikbaar", (OUDE_REFERENTIE_REDEN,))
    if invoer.core_fcfe_referentie <= NUL:
        return Maat(None, "onbeschikbaar", ("De core-FCFE-referentie is niet positief.",))
    return Maat(
        (invoer.p0 * invoer.opening.aandelen - cash_p0) / invoer.core_fcfe_referentie,
        "bruikbaar",
        (),
    )


def multiplebasis(
    brug: Horizonbrug, aanname: Multipleverkoop
) -> tuple[Decimal, Decimal, Decimal] | Maat:
    """Kasstroombasis, correctie en aandelen voor de prijs per aandeel."""
    if brug.aandelen is None or brug.cash is None or brug.overtollige_cash is None:
        return Maat(None, "onbeschikbaar", ("Aandelenstand op de peildatum ontbreekt.",))
    if isinstance(aanname, FcfeVerkoop):
        if brug.fcfe is None or brug.fcfe <= NUL:
            return Maat(None, "onbeschikbaar", ("FCFE van jaar H niet positief",))
        return brug.fcfe, brug.overtollige_cash, brug.aandelen
    ebitda = brug.ebit + brug.afschrijvingen
    if ebitda <= NUL:
        return Maat(None, "onbeschikbaar", (EBITDA_REDEN,))
    if brug.operationele_leases:
        return Maat(None, "onbeschikbaar", (LEASE_REDEN,))
    if brug.ev_posten is None:
        raise ValueError("EV/EBITDA-verkoop vereist ev_posten")
    return ebitda, -ev_correctie(brug.bruto_schuld, brug.cash, brug.ev_posten), brug.aandelen


def multipleprijs(brug: Horizonbrug, aanname: Multipleverkoop, multiple: Maat) -> Maat:
    basis = multiplebasis(brug, aanname)
    if multiple.waarde is None:
        return multiple
    if isinstance(basis, Maat):
        return basis
    kasstroom, correctie, aandelen = basis
    prijs = (multiple.waarde * kasstroom + correctie) / aandelen
    if prijs < NUL:
        reden = (
            "nettoschuld boven ondernemingswaarde"
            if isinstance(aanname, EvEbitdaVerkoop)
            else "De vaste multiple geeft een negatieve verkoopprijs."
        )
        return Maat(None, "onbeschikbaar", (reden,))
    return Maat(prijs, "bruikbaar", ())


def omslagmultiple(
    brug: Horizonbrug, aanname: Multipleverkoop, grens: Maat, vereiste_prijs: Decimal
) -> Maat:
    if grens.waarde is None:
        return grens
    basis = multiplebasis(brug, aanname)
    if isinstance(basis, Maat):
        return basis
    kasstroom, correctie, aandelen = basis
    return Maat((vereiste_prijs * aandelen - correctie) / kasstroom, grens.status, grens.redenen)


def eindmultiple(brug: Horizonbrug, aanname: Verkoopaanname, p_h: Maat) -> Maat:
    """Druk P[H] uit in de maat van de gekozen verkoopbrug."""
    if not isinstance(aanname, EvEbitdaVerkoop | FcfeVerkoop):
        reden = (
            "De verkoopaanname is een vast bedrag per aandeel."
            if isinstance(aanname, Verkoopbedrag)
            else "De verkoopaanname is de economische waarde op H."
        )
        return niet_van_toepassing(reden)
    prijs = p_h.waarde
    if prijs is None or p_h.status not in {"bruikbaar", "conditioneel"}:
        status = p_h.status if p_h.status not in {"bruikbaar", "conditioneel"} else "onbeschikbaar"
        return Maat(None, status, p_h.redenen or ("Economische waarde op H ontbreekt.",))
    if not prijs.is_finite() or prijs < NUL:
        return Maat(None, "onbeschikbaar", ("Economische waarde op H is geen geldige prijs.",))
    if brug.aandelen is None or brug.aandelen <= NUL:
        return Maat(None, "onbeschikbaar", ("Het aantal aandelen op H is niet positief.",))
    if isinstance(aanname, EvEbitdaVerkoop) and brug.ev_posten is None:
        return Maat(None, "onbeschikbaar", ("EV-posten voor de verkoopbrug op H ontbreken.",))
    return omslagmultiple(brug, aanname, p_h, prijs)


def gewogen_omslagmultiple(
    invoer: Invoer,
    scenarios: tuple[Scenariouitvoer, ...],
    grens: Maat,
    dividenden: tuple[Decimal, ...],
) -> Maat:
    """Los de lineaire gewogen verkoop op. Het stresspad houdt zijn gekozen verkoop."""
    passend = {
        s.rol: s.verkoopaanname
        for s in scenarios
        if s.rol != invoer.stresspad and isinstance(s.verkoopaanname, EvEbitdaVerkoop | FcfeVerkoop)
    }
    heeft_gewicht = any(s.gewicht for s in scenarios if s.rol in passend)
    gemengde_maten = len({type(aanname) for aanname in passend.values()}) > 1
    if not heeft_gewicht or gemengde_maten:
        reden = (
            "Gemengde maten voor multipleverkoop."
            if gemengde_maten
            else "Geen gewogen scenario met multipleverkoop buiten het stresspad."
        )
        return niet_van_toepassing(reden)
    if grens.waarde is None:
        return grens

    helling = vast = NUL
    for scenario in scenarios:
        if not scenario.gewicht:
            continue
        brug = scenario.horizonbrug
        if (aanname := passend.get(scenario.rol)) is not None:
            basis = multiplebasis(brug, aanname)
            if isinstance(basis, Maat):
                return basis
            kasstroom, correctie, aandelen = basis
            helling += scenario.gewicht * kasstroom / aandelen
            vast += scenario.gewicht * correctie / aandelen
        else:
            prijs = scenario.gekozen_verkoop.waarde
            if prijs is None:
                return grens
            vast += scenario.gewicht * prijs
    multiple = (benodigde_verkoop(invoer.p0, dividenden, invoer.q) - vast) / helling
    for scenario in scenarios:
        if (aanname := passend.get(scenario.rol)) is not None:
            prijsmaat = multipleprijs(
                scenario.horizonbrug, aanname, Maat(multiple, "bruikbaar", ())
            )
            if prijsmaat.waarde is None:
                return koopgrens(prijsmaat, grens)
    return Maat(multiple, grens.status, grens.redenen)


def fcfe_toets(
    invoer: Invoer, cash_p0: Decimal, multiple: Maat, basis: Scenariouitvoer
) -> FcfeToets:
    brug = basis.horizonbrug
    if isinstance(basis.verkoopaanname, FcfeVerkoop):
        verkoop = basis.gekozen_verkoop
    else:
        aanname = FcfeVerkoop(naam="P/FCFE op H", p_fcfe="zonder herwaardering")
        status, redenen = financieringsstatus(basis.liquiditeit[: invoer.h + 1])
        verkoop = kwalificeer(multipleprijs(brug, aanname, multiple), status, redenen)
    dividenden = (
        tuple(jaar.dividendbedrag_per_aandeel for jaar in basis.jaren[: invoer.h])
        if brug.aandelen is not None
        else ()
    )
    rendement, _ = horizonrendement(invoer.p0, invoer.q, dividenden, verkoop)
    return FcfeToets(
        referentie=invoer.core_fcfe_referentie,
        overtollige_cash_p0=cash_p0,
        overtollige_cash_h=brug.overtollige_cash,
        fcfe_h=brug.fcfe,
        multiple=multiple.waarde,
        verkoopprijs=verkoop,
        irr=rendement.irr,
        economische_prijs=basis.waardering.p_h,
    )
