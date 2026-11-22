"""A.7 en A.9: verkoop op H en inversie van dezelfde waardebrug."""

from decimal import Decimal

from aimm.analytics.contracts import (
    EvEbitdaVerkoop,
    FcfeToets,
    FcfeVerkoop,
    Horizonbrug,
    Invoer,
    Maat,
    Multipleverkoop,
    Scenariouitvoer,
)
from aimm.analytics.projection import NUL, kwalificeer
from aimm.analytics.returns import benodigde_verkoop, financieringsstatus, horizonrendement
from aimm.analytics.valuation import EBITDA_REDEN, LEASE_REDEN, ev_correctie

GEEN_OPLOSSING = Maat(None, "onbeschikbaar", ("geen oplossing in het interval",))


def niet_van_toepassing(reden: str) -> Maat:
    return Maat(None, "niet van toepassing", (reden,))


def huidige_fcfe_multiple(invoer: Invoer, cash_p0: Decimal) -> Maat:
    if invoer.core_fcfe_referentie <= NUL:
        return Maat(None, "onbeschikbaar", ("De core-FCFE-referentie is niet positief.",))
    return Maat(
        (invoer.p0 * invoer.opening.aandelen - cash_p0) / invoer.core_fcfe_referentie,
        "bruikbaar",
        (),
    )


def multiplebasis(brug: Horizonbrug, aanname: Multipleverkoop) -> tuple[Decimal, Decimal] | Maat:
    """Kasstroombasis en optelling bij de uitkomst van multiple maal kasstroombasis."""
    if isinstance(aanname, FcfeVerkoop):
        if brug.fcfe <= NUL:
            return Maat(None, "onbeschikbaar", ("FCFE van jaar H niet positief",))
        return brug.fcfe, brug.overtollige_cash
    ebitda = brug.ebit + brug.afschrijvingen
    if ebitda <= NUL:
        return Maat(None, "onbeschikbaar", (EBITDA_REDEN,))
    if brug.operationele_leases:
        return Maat(None, "onbeschikbaar", (LEASE_REDEN,))
    if brug.ev_posten is None:
        raise ValueError("EV/EBITDA-verkoop vereist ev_posten")
    return ebitda, -ev_correctie(brug.bruto_schuld, brug.cash, brug.ev_posten)


def multipleprijs(brug: Horizonbrug, aanname: Multipleverkoop, multiple: Maat) -> Maat:
    basis = multiplebasis(brug, aanname)
    if multiple.waarde is None:
        return multiple
    if isinstance(basis, Maat):
        return basis
    kasstroom, correctie = basis
    prijs = (multiple.waarde * kasstroom + correctie) / brug.aandelen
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
    kasstroom, correctie = basis
    return Maat(
        (vereiste_prijs * brug.aandelen - correctie) / kasstroom, grens.status, grens.redenen
    )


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
            kasstroom, correctie = basis
            helling += scenario.gewicht * kasstroom / brug.aandelen
            vast += scenario.gewicht * correctie / brug.aandelen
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
                return kwalificeer(prijsmaat, grens.status, grens.redenen)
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
    dividenden = tuple(jaar.dividend_per_aandeel for jaar in basis.jaren[: invoer.h])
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
