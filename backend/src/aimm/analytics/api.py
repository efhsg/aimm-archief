"""Publieke berekening voor Analytics."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, fields, replace
from decimal import Context, Decimal, localcontext

from aimm.analytics.contracts import (
    Aandelentransactie,
    Beloningsbudget,
    Bronwaarde,
    Cashbeloning,
    Controle,
    EconomischeVerkoop,
    EvEbitdaVerkoop,
    EvPosten,
    FcfeVerkoop,
    GewogenUitvoer,
    GroeiInterval,
    Horizonbrug,
    Invoer,
    Jaarbrug,
    Jaarinvoer,
    Liquiditeit,
    Maat,
    Markt,
    Multiples,
    OmgekeerdeToets,
    Scenario,
    Scenariorol,
    Scenariouitvoer,
    ScenarioVoorWeging,
    Stand,
    Status,
    Terminaal,
    Uitvoer,
    Verkoopbedrag,
    Verwateringspad,
    Waardering,
)
from aimm.analytics.projection import (
    EEN,
    NUL,
    brugcontroles,
    controle,
    kwalificeer,
    liquiditeit,
    projecteer,
)
from aimm.analytics.returns import (
    GEEN_OPLOSSING,
    benodigde_verkoop,
    blokkadecontroles,
    eindmultiple,
    fcfe_toets,
    financieringsstatus,
    gewogen_omslagmultiple,
    horizonprijs,
    horizonrendement,
    huidige_fcfe_multiple,
    koopgrens,
    langetermijnrendement,
    multipleprijs,
    niet_van_toepassing,
    omslagmultiple,
    stresstoets,
    veiligheidsmaten,
    vergelijk_index,
    weeg_scenarios,
)
from aimm.analytics.valuation import (
    LEASE_REDEN,
    economische_pv,
    fcfe_perpetuiteit,
    historische_multiples,
    horizonbrug,
    waarderingscontroles,
    waarderingsstatus,
)

__all__ = (
    "CALCULATION_VERSION",
    "CONTRACTVERSIE",
    "bereken",
    "herlever_beta",
    "historische_multiples",
    "horizonmultiples",
    "weeg",
    "weeg_licht",
)

CALCULATION_VERSION = 24
CONTRACTVERSIE = "3.0"
_ROLLEN = ("negatief", "bescheiden tegenvaller", "basis", "positief")
_LIQUIDITEITSLABEL = "tussentijdse liquiditeit niet vastgesteld"
_ROOSTERSTAP = Decimal(".005")


def herlever_beta(
    beta_ongeleverd: Decimal,
    tarief: Decimal,
    bruto_schuld: Decimal,
    slotkoers: Decimal,
    aandelen: Decimal,
) -> Decimal:
    """A.8: herlever de sectorbèta met bruto schuld / beurswaarde, zonder kascorrectie."""
    for begrip, waarde in (
        ("ongeleverde_sectorbeta", beta_ongeleverd),
        ("wettelijk_belastingtarief", tarief),
        ("bruto_schuld_totaal", bruto_schuld),
        ("slotkoers", slotkoers),
        ("aandelen_uitstaand", aandelen),
    ):
        _decimaal(begrip, waarde)
    with localcontext(Context(prec=34)):
        beurswaarde = slotkoers * aandelen
        if beurswaarde <= 0:
            raise ValueError("slotkoers * aandelen_uitstaand: geen positieve beurswaarde")
        if bruto_schuld < 0:
            raise ValueError("bruto_schuld_totaal: negatieve D/E")
        return beta_ongeleverd * (1 + (1 - tarief) * bruto_schuld / beurswaarde)


REKENVALUTA_ONBEKEND = "rekenvaluta onbekend"


@dataclass(frozen=True, slots=True)
class Koersomrekening:
    """Een koers in de rekenvaluta (besluit valuta, punten 3 en 5): koers maal koerseenheid
    maal de wisselkoers van haar handelsdag. Zonder wisselkoers op precies die dag (of zonder
    rekenvaluta) zijn `waarde` en `wisselkoers` None: niet beschikbaar, met `reden`."""

    waarde: Decimal | None
    wisselkoers: Decimal | None
    reden: str | None = None


def koers_in_rekenvaluta[D](  # noqa: PLR0913, PLR0917 — elke factor van de omrekening expliciet
    koers: Decimal,
    koersvaluta: str,
    koerseenheid: Decimal,
    handelsdag: D,
    rekenvaluta: str | None,
    wisselkoersen: Mapping[D, Decimal],
) -> Koersomrekening:
    """De enige omrekening van een koers: voor P0, de bèta-herlevering, de slotkoersen per
    boekjaareinde en (per dag, vóór minimum en maximum) het koersbereik. `wisselkoersen` geeft
    per handelsdag één eenheid koersvaluta in rekenvaluta; een andere dag telt niet."""
    if rekenvaluta is None:
        return Koersomrekening(None, None, REKENVALUTA_ONBEKEND)
    gevonden = EEN if koersvaluta == rekenvaluta else wisselkoersen.get(handelsdag)
    if gevonden is None:
        return Koersomrekening(
            None,
            None,
            f"Wisselkoers {koersvaluta} → {rekenvaluta} ontbreekt op de handelsdag {handelsdag}",
        )
    with localcontext(Context(prec=34)):
        return Koersomrekening(koers * koerseenheid * gevonden, gevonden)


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
    | GroeiInterval
    | EvEbitdaVerkoop
    | EvPosten,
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
        leaseaflossingsratio=jaar.leaseaflossingsratio,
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
    if (
        not isinstance(verkoop, EconomischeVerkoop | Verkoopbedrag | EvEbitdaVerkoop | FcfeVerkoop)
        or not verkoop.naam.strip()
    ):
        raise ValueError(f"{pad}.verkoopaanname vereist een benoemde aanname")
    if isinstance(verkoop, Verkoopbedrag):
        _decimalen(f"{pad}.verkoopaanname", verkoop)
        _niet_negatief(f"{pad}.verkoopaanname", bedrag_per_aandeel=verkoop.bedrag_per_aandeel)
    if isinstance(verkoop, EvEbitdaVerkoop):
        _decimalen(f"{pad}.verkoopaanname", verkoop)
    if isinstance(verkoop, FcfeVerkoop) and verkoop.p_fcfe != "zonder herwaardering":
        raise ValueError(f"{pad}.verkoopaanname.p_fcfe vereist zonder herwaardering")


def _valideer_scenario(scenario: Scenario, n: int, operationele_leases: bool) -> None:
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
        _valideer_jaar(
            f"{pad}.jaren[{tijd}]",
            replace(jaar, leaseaflossingsratio=NUL) if operationele_leases else jaar,
        )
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
    if invoer.opening.cash is None:
        raise ValueError("opening.cash vereist een eindige Decimal")
    _decimaal("opening.cash", invoer.opening.cash)
    _niet_negatief("opening", cash=invoer.opening.cash, bruto_schuld=invoer.opening.bruto_schuld)
    if invoer.opening.omzet <= NUL:
        raise ValueError("opening.omzet moet positief zijn")
    if invoer.opening.aandelen is None and invoer.markt is None:
        return
    if invoer.opening.aandelen is None:
        raise ValueError("opening.aandelen ontbreekt")
    _decimaal("opening.aandelen", invoer.opening.aandelen)
    if invoer.opening.aandelen <= NUL:
        raise ValueError("opening.aandelen moet positief zijn")


def _kapitaalkosten(invoer: Invoer) -> Decimal | None:
    """A.8: valideer de marktbronnen en bepaal k_e uit CAPM."""
    markt = invoer.markt
    if markt is None:
        return None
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


def _valideer_verkoopinvoer(invoer: Invoer) -> None:
    if invoer.ev_posten is not None:
        _decimalen("ev_posten", invoer.ev_posten)
    elif any(isinstance(s.verkoopaanname, EvEbitdaVerkoop) for s in invoer.scenarios):
        raise ValueError("EV/EBITDA-verkoop vereist ev_posten")

    for pad, interval in (
        ("zoekinterval", invoer.zoekinterval),
        ("k_e_zoekinterval", invoer.k_e_zoekinterval),
    ):
        if interval is not None:
            _decimalen(pad, interval)
            if not -EEN < interval.ondergrens <= interval.bovengrens:
                raise ValueError(f"{pad} vereist -100% < ondergrens ≤ bovengrens")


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
        _valideer_scenario(scenario, invoer.n, invoer.methode.leases == "operationeel")
    if invoer.stresspad not in rollen:
        raise ValueError("stresspad vereist een van de vier scenariorollen")
    for veld, waarde in (
        ("verliesbudget", invoer.verliesbudget),
        ("concentratiegrens", invoer.concentratiegrens),
    ):
        if waarde is not None:
            _decimaal(veld, waarde)
            if not NUL <= waarde <= EEN:
                raise ValueError(f"{veld} moet tussen 0 en 1 liggen")
    if not any(scenario.gewicht for scenario in invoer.scenarios):
        raise ValueError("som van gewichten moet positief zijn")
    if invoer.q <= -EEN:
        raise ValueError("q moet groter zijn dan -100%")
    _valideer_verkoopinvoer(invoer)
    for marge in invoer.marges:
        _decimaal("marges", marge)
    if any(not lacune.tekst.strip() for lacune in invoer.beslissende_lacunes):
        raise ValueError("beslissende_lacunes vereist een reden per lacune")


def _projectie(
    invoer: Invoer, scenario: Scenario
) -> tuple[tuple[Jaarbrug, ...], tuple[Liquiditeit, ...]]:
    jaren = projecteer(
        invoer.opening,
        scenario,
        invoer.methode.uitkeringsbasis,
        operationele_leases=invoer.methode.leases == "operationeel",
    )
    return jaren, liquiditeit(jaren, scenario.bufferpad)


def _waardeer_scenario(
    invoer: Invoer, scenario: Scenario, jaren: tuple[Jaarbrug, ...], k_e: Decimal | None
) -> Waardering:
    return fcfe_perpetuiteit(jaren, scenario.terminaal, scenario.bufferpad[-1], invoer.h, k_e)


def _economisch_scenario(
    invoer: Invoer, scenario: Scenario, k_e: Decimal | None
) -> tuple[tuple[Jaarbrug, ...], tuple[Liquiditeit, ...], Waardering]:
    """A.4-A.8: bereken jaarbrug, liquiditeit en economische waardering."""
    jaren, pad = _projectie(invoer, scenario)
    return jaren, pad, _waardeer_scenario(invoer, scenario, jaren, k_e)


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


@dataclass(frozen=True, slots=True)
class _LichtScenario:
    rol: Scenariorol
    gewicht: Decimal
    jaren: tuple[Jaarbrug, ...]
    gekozen_verkoop: Maat
    koopgrens: Maat


@dataclass(frozen=True, slots=True)
class _Scenarioparameters:
    k_e: Decimal | None
    basis: Scenario
    cash_p0: Decimal
    fcfe_multiple: Maat
    totaalgewicht: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class _Scenariobasis:
    gewicht: Decimal
    jaren: tuple[Jaarbrug, ...]
    pad: tuple[Liquiditeit, ...]
    financiering: tuple[Status, tuple[str, ...]]
    waardering: Waardering | None
    brug: Horizonbrug | None
    verkoop: Maat
    poort: Maat
    dividenden: tuple[Decimal, ...]


def _scenariobasis(
    invoer: Invoer,
    scenario: Scenario,
    parameters: _Scenarioparameters,
) -> _Scenariobasis:
    """A.4-A.10: projecteer het pad en bepaal de gekozen verkoop met haar poort."""
    jaren, pad = _projectie(invoer, scenario)
    status, redenen = financieringsstatus(pad)
    aanname = scenario.verkoopaanname
    waardering = None
    brug = None
    if isinstance(aanname, EvEbitdaVerkoop | FcfeVerkoop):
        brug = horizonbrug(jaren[invoer.h - 1], invoer.methode, invoer.ev_posten)
        multiple = (
            Maat(aanname.ev_ebitda, "bruikbaar", ())
            if isinstance(aanname, EvEbitdaVerkoop)
            else parameters.fcfe_multiple
        )
        verkoop = kwalificeer(multipleprijs(brug, aanname, multiple), status, redenen)
        poort = Maat(None, status, redenen)
    else:
        waardering = waarderingsstatus(
            _waardeer_scenario(invoer, scenario, jaren, parameters.k_e), status, redenen
        )
        verkoop = (
            Maat(aanname.bedrag_per_aandeel, status, redenen)
            if isinstance(aanname, Verkoopbedrag)
            else waardering.p_h
        )
        poort = waardering.v0

    if invoer.opening.aandelen is None:
        verkoop = poort = Maat(None, "onbeschikbaar", ("Aandelenstand op de peildatum ontbreekt.",))
    return _Scenariobasis(
        gewicht=scenario.gewicht / parameters.totaalgewicht,
        jaren=jaren,
        pad=pad,
        financiering=(status, redenen),
        waardering=waardering,
        brug=brug,
        verkoop=verkoop,
        poort=poort,
        dividenden=tuple(jaar.dividendbedrag_per_aandeel for jaar in jaren[: invoer.h])
        if invoer.opening.aandelen is not None
        else (),
    )


def _licht_scenario(
    invoer: Invoer, scenario: Scenario, parameters: _Scenarioparameters
) -> _LichtScenario:
    basis = _scenariobasis(invoer, scenario, parameters)
    modelprijs = horizonprijs(invoer.q, basis.dividenden, basis.verkoop)
    return _LichtScenario(
        scenario.rol, basis.gewicht, basis.jaren, basis.verkoop, koopgrens(modelprijs, basis.poort)
    )


def _bereken_scenario(
    invoer: Invoer, scenario: Scenario, parameters: _Scenarioparameters
) -> Scenariouitvoer:
    """A.4-A.10 en A.13: sluit de jaarbrug, waardering en persoonlijke maten op elkaar aan."""
    basis = _scenariobasis(invoer, scenario, parameters)
    jaren, pad, verkoop, dividenden = basis.jaren, basis.pad, basis.verkoop, basis.dividenden
    status, redenen = basis.financiering
    waardering = basis.waardering or waarderingsstatus(
        _waardeer_scenario(invoer, scenario, jaren, parameters.k_e), status, redenen
    )
    brug = basis.brug or horizonbrug(jaren[invoer.h - 1], invoer.methode, invoer.ev_posten)
    horizon, controles = horizonrendement(invoer.p0, invoer.q, dividenden, verkoop)
    langetermijn = langetermijnrendement(
        invoer,
        jaren,
        waardering,
        scenario.terminaal.groei,
    )
    marge, potentieel, prijzen = veiligheidsmaten(invoer.p0, waardering.v0, invoer.marges)
    grens = koopgrens(horizon.modelprijs, basis.poort)
    vereist = benodigde_verkoop(invoer.p0, dividenden, invoer.q) if dividenden else None
    aanname = scenario.verkoopaanname
    omslag = (
        omslagmultiple(brug, aanname, grens, vereist)
        if vereist is not None and isinstance(aanname, EvEbitdaVerkoop | FcfeVerkoop)
        else niet_van_toepassing("Geen multipleverkoop.")
    )
    return Scenariouitvoer(
        rol=scenario.rol,
        gewicht=basis.gewicht,
        methode=invoer.methode,
        jaren=jaren,
        liquiditeit=pad,
        liquiditeitslabel=_LIQUIDITEITSLABEL,
        waardering=waardering,
        verkoopaanname=scenario.verkoopaanname,
        gekozen_verkoop=verkoop,
        horizonbrug=brug,
        omslagmultiple=omslag,
        eindmultiple=eindmultiple(brug, aanname, waardering.p_h),
        horizonrendement=horizon,
        koopgrens=grens,
        langetermijnrendement=langetermijn,
        indexvergelijking=vergelijk_index(langetermijn, invoer),
        benodigde_verkoop_q=Maat(vereist, status, redenen) if dividenden else verkoop,
        benodigde_verkoop_nul=Maat(benodigde_verkoop(invoer.p0, dividenden, NUL), status, redenen)
        if dividenden
        else verkoop,
        veiligheidsmarge=marge,
        opwaarts_potentieel=potentieel,
        margeprijzen=prijzen,
        controles=(
            *brugcontroles(jaren),
            *waarderingscontroles(waardering, jaren, scenario.terminaal, invoer.h, parameters.k_e),
            *controles,
            *_invariantiecontroles(invoer, scenario, jaren, pad, waardering),
            *blokkadecontroles(pad, grens),
        ),
    )


def _zonder_voorbehouden(invoer: Invoer) -> Invoer:
    """Voorbehouden staan alleen in de opgeloste invoer, niet in een uitkomst (spec 32)."""
    return replace(invoer, beslissende_lacunes=())


def _groeivariant(scenario: Scenario, groei: Decimal) -> Scenario:
    """A.11: zet uniforme groei, met behoud van de marge-, capex- en WC-ratio's."""
    return replace(
        scenario,
        jaren=tuple(replace(jaar, omzetgroei=groei) for jaar in scenario.jaren),
    )


def _omgekeerde_toets(invoer: Invoer, basis: Scenario, k_e: Decimal) -> OmgekeerdeToets:
    """A.11 en A.13: doorloop het rooster, halveer elke tekenwissel en bevestig elke kandidaat."""
    interval = invoer.zoekinterval

    def punt(groei: Decimal) -> _Punt:
        # Elk punt gebruikt de gewone waardering van bereken; zonder geldige eindfase (A.7)
        # is er geen V0 en dus geen verschil.
        _, pad, waarde = _economisch_scenario(invoer, _groeivariant(basis, groei), k_e)
        v0 = waarde.v0.waarde
        if v0 is None:
            return _Punt(groei, None, pad, None)
        terugrekening = controle("V0 bij opgeloste groei", invoer.p0, v0, "bedrag per aandeel")
        return _Punt(groei, v0 - invoer.p0, pad, terugrekening)

    oplossingen, laag, hoog = _roosteroplossingen(interval, punt)

    if not oplossingen:
        return OmgekeerdeToets(
            interval=interval,
            vaste_invoer=_zonder_voorbehouden(invoer),
            aantal_oplossingen=0,
            omzetgroei=_groei_buiten_interval(laag, hoog, invoer.p0),
            terugrekening=None,
        )
    gevonden = sorted(oplossingen)
    oplossing = oplossingen[gevonden[0]]
    # Kandidaten binnen één roosterstap van elkaar zijn één oplossing; de groep meldt haar
    # kleinste groei, en de eerste groep levert de gemelde oplossing.
    aantal = 1 + sum(
        1 for i in range(1, len(gevonden)) if gevonden[i] - gevonden[i - 1] > _ROOSTERSTAP
    )
    status, redenen = financieringsstatus(oplossing.pad)
    return OmgekeerdeToets(
        interval=interval,
        vaste_invoer=_zonder_voorbehouden(invoer),
        aantal_oplossingen=aantal,
        omzetgroei=kwalificeer(Maat(oplossing.groei, "bruikbaar", ()), status, redenen),
        terugrekening=oplossing.terugrekening,
    )


@dataclass(frozen=True, slots=True)
class _Punt:
    """A.11: de gewone waardering bij één uniforme groei."""

    groei: Decimal
    verschil: Decimal | None
    pad: tuple[Liquiditeit, ...]
    terugrekening: Controle | None

    @property
    def bevestigd(self) -> bool:
        """A.7 en A.13: geldige eindfase en |V0 - P0| binnen de tolerantie."""
        return self.terugrekening is not None and self.terugrekening.status == "geslaagd"


def _groei_buiten_interval(laag: _Punt, hoog: _Punt, p0: Decimal) -> Maat:
    v0_laag = laag.terugrekening.berekend if laag.terugrekening is not None else None
    v0_hoog = hoog.terugrekening.berekend if hoog.terugrekening is not None else None
    if v0_laag is None or v0_hoog is None or v0_laag >= v0_hoog:
        return GEEN_OPLOSSING
    if v0_hoog < p0:
        grens, richting = hoog.groei, "boven"
    elif v0_laag > p0:
        grens, richting = laag.groei, "onder"
    else:
        return GEEN_OPLOSSING
    percentage = f"{grens:.1%}".replace(".", ",").replace("-", "\N{MINUS SIGN}")
    reden = f"ingeprijsde groei {richting} {percentage} p.j. ({richting}grens zoekinterval)"
    return Maat(None, "onbeschikbaar", (reden,))


def _tekenwissel(laag: _Punt, hoog: _Punt) -> bool:
    """A.11: beide eindfasen geldig en V0 - P0 wisselt strikt van teken."""
    if not laag.verschil or not hoog.verschil:
        return False
    return laag.verschil.is_signed() != hoog.verschil.is_signed()


def _halveer(laag: _Punt, hoog: _Punt, punt: Callable[[Decimal], _Punt]) -> _Punt | None:
    """A.11: halveer een tekenwissel van V0 - P0 tot op rekenprecisie."""
    beste: _Punt | None = None
    while True:
        groei = laag.groei + (hoog.groei - laag.groei) / 2
        if groei in (laag.groei, hoog.groei):
            return beste
        midden = punt(groei)
        if midden.verschil is None:
            # Zonder geldige eindfase op het midden is hier geen kandidaat.
            return None
        if beste is None or abs(midden.verschil) <= abs(beste.verschil or NUL):
            beste = midden
        if not midden.verschil:
            return beste
        if _tekenwissel(laag, midden):
            hoog = midden
        else:
            laag = midden


def _roosteroplossingen(
    interval: GroeiInterval, punt: Callable[[Decimal], _Punt], *, open_grens: _Punt | None = None
) -> tuple[dict[Decimal, _Punt], _Punt, _Punt]:
    rooster = [open_grens] if open_grens is not None else []
    waarde = interval.ondergrens
    while waarde < interval.bovengrens:
        if open_grens is None or waarde > open_grens.groei:
            rooster.append(punt(waarde))
        waarde += _ROOSTERSTAP
    rooster.append(punt(interval.bovengrens))

    oplossingen = {p.groei: p for p in rooster if p.bevestigd}
    for index in range(1, len(rooster)):
        laag, hoog = rooster[index - 1], rooster[index]
        if _tekenwissel(laag, hoog):
            kandidaat = _halveer(laag, hoog, punt)
            if kandidaat is not None and kandidaat.bevestigd:
                oplossingen[kandidaat.groei] = kandidaat
    return oplossingen, rooster[0], rooster[-1]


def _omslag_k_e(invoer: Invoer, scenarios: tuple[Scenariouitvoer, ...]) -> Maat:
    if invoer.opening.aandelen is None:
        return scenarios[0].gekozen_verkoop
    interval = invoer.k_e_zoekinterval
    if interval is None:
        return niet_van_toepassing("Geen k_e-zoekinterval opgegeven.")
    paden = tuple(zip(invoer.scenarios, scenarios, strict=True))
    groei = max(aanname.terminaal.groei for aanname, scenario in paden if scenario.gewicht)
    if interval.bovengrens <= groei:
        return GEEN_OPLOSSING
    dividenden = tuple(
        sum((s.gewicht * s.jaren[t].dividendbedrag_per_aandeel for s in scenarios), NUL)
        for t in range(invoer.h)
    )

    def economische_waarde(
        aanname: Scenario, scenario: Scenariouitvoer, k_e: Decimal
    ) -> Waardering:
        return fcfe_perpetuiteit(
            scenario.jaren, aanname.terminaal, aanname.bufferpad[-1], invoer.h, k_e
        )

    def punt(k_e: Decimal) -> _Punt:
        verkoop = NUL
        for aanname, scenario in paden:
            if not scenario.gewicht:
                continue
            waarde = economische_waarde(aanname, scenario, k_e).p_h.waarde
            if waarde is None:
                return _Punt(k_e, None, (), None)
            verkoop += scenario.gewicht * waarde
        prijs = economische_pv(dividenden, verkoop, invoer.q)
        return _Punt(
            k_e,
            prijs - invoer.p0,
            (),
            controle("K(q) bij opgeloste k_e", invoer.p0, prijs, "bedrag per aandeel"),
        )

    # Bij een geldige eindfase gaat K(q) naar +oneindig wanneer k_e van boven naar g gaat.
    # Gebruik alleen dat teken voor de halvering: op g zelf bestaat geen waardering.
    open_grens = _Punt(groei, EEN, (), None) if interval.ondergrens <= groei else None
    oplossingen, _, _ = _roosteroplossingen(interval, punt, open_grens=open_grens)
    if not oplossingen:
        return GEEN_OPLOSSING
    beste = min(oplossingen.values(), key=lambda p: abs(p.verschil or NUL))
    economische_scenarios = []
    for aanname, scenario in paden:
        status, redenen = financieringsstatus(scenario.liquiditeit)
        waarde = waarderingsstatus(
            economische_waarde(aanname, scenario, beste.groei), status, redenen
        )
        grens = koopgrens(waarde.p_h, waarde.v0)
        economische_scenarios.append(replace(scenario, gekozen_verkoop=waarde.p_h, koopgrens=grens))
    gewogen_grens = weeg_scenarios(invoer, tuple(economische_scenarios)).koopgrens
    return Maat(beste.groei, gewogen_grens.status, gewogen_grens.redenen)


def _scenarioparameters(invoer: Invoer, verkoopmultiple_factor: Decimal) -> _Scenarioparameters:
    _valideer_invoer(invoer)
    k_e = _kapitaalkosten(invoer)
    totaalgewicht = sum((scenario.gewicht for scenario in invoer.scenarios), NUL)
    basis = next(scenario for scenario in invoer.scenarios if scenario.rol == "basis")
    if invoer.opening.cash is None:
        raise ValueError("opening.cash ontbreekt")
    cash_p0 = max(invoer.opening.cash - basis.bufferpad[0], NUL)
    fcfe_multiple = huidige_fcfe_multiple(invoer, cash_p0)
    if fcfe_multiple.waarde is not None:
        fcfe_multiple = replace(fcfe_multiple, waarde=fcfe_multiple.waarde * verkoopmultiple_factor)
    return _Scenarioparameters(k_e, basis, cash_p0, fcfe_multiple, totaalgewicht)


def _scenarios(
    invoer: Invoer, verkoopmultiple_factor: Decimal
) -> tuple[Decimal | None, Scenario, Decimal, Maat, tuple[Scenariouitvoer, ...]]:
    """A.1-A.10: reken de vier scenario's door, zonder gewogen toetsen."""
    parameters = _scenarioparameters(invoer, verkoopmultiple_factor)
    scenarios = tuple(
        _bereken_scenario(invoer, scenario, parameters) for scenario in invoer.scenarios
    )
    return parameters.k_e, parameters.basis, parameters.cash_p0, parameters.fcfe_multiple, scenarios


def weeg_licht(
    invoer: Invoer, *, verkoopmultiple_factor: Decimal = EEN
) -> tuple[tuple[ScenarioVoorWeging, ...], GewogenUitvoer]:
    """Bereken de velden voor de weging en het raster. De factor schaalt de P/FCFE-multiple."""
    with localcontext(Context(prec=34)):
        parameters = _scenarioparameters(invoer, verkoopmultiple_factor)
        scenarios = tuple(
            _licht_scenario(invoer, scenario, parameters) for scenario in invoer.scenarios
        )
        return scenarios, weeg_scenarios(invoer, scenarios)


def weeg(invoer: Invoer) -> GewogenUitvoer:
    """Voor de modelzone volstaan de gewogen ontvangsten, IRR en koopgrens."""
    _, gewogen = weeg_licht(invoer)
    return gewogen


def bereken(
    invoer: Invoer, *, verkoopmultiple_factor: Decimal = EEN, rekenversie: int = CALCULATION_VERSION
) -> Uitvoer:
    """A.1-A.13: reken vier expliciete scenario's en de omgekeerde toets zuiver door."""
    with localcontext(Context(prec=34)):
        k_e, basis, cash_p0, fcfe_multiple, scenarios = _scenarios(invoer, verkoopmultiple_factor)
        basisuitvoer = next(scenario for scenario in scenarios if scenario.rol == "basis")
        stress = next(scenario for scenario in scenarios if scenario.rol == invoer.stresspad)
        gewogen = weeg_scenarios(invoer, scenarios)
        label = (
            "capaciteitswaardering"
            if invoer.methode.uitkeringsbasis == "capaciteit"
            else "waardering op dividendbeleid"
        )
        return Uitvoer(
            methode=invoer.methode,
            waarderingslabel=label,
            calculation_version=rekenversie,
            contractversie=CONTRACTVERSIE,
            eigenvermogenskosten=k_e,
            scenarios=scenarios,
            gewogen=gewogen,
            stress=stresstoets(invoer, stress, gewogen.koopgrens),
            p_fcfe_toets=fcfe_toets(invoer, cash_p0, fcfe_multiple, basisuitvoer),
            gewogen_omslagmultiple=gewogen_omslagmultiple(
                invoer, scenarios, gewogen.koopgrens, gewogen.dividenden
            ),
            omslag_k_e=_omslag_k_e(invoer, scenarios),
            omgekeerde_toets=_omgekeerde_toets(invoer, basis, k_e)
            if k_e is not None
            else OmgekeerdeToets(
                interval=invoer.zoekinterval,
                vaste_invoer=_zonder_voorbehouden(invoer),
                aantal_oplossingen=0,
                omzetgroei=basisuitvoer.waardering.v0,
                terugrekening=None,
            ),
        )


def horizonmultiples(
    koers: Decimal | None,
    waarden: dict[str, Decimal],
    *,
    nettowinst: Decimal | None,
    operationele_leases: bool,
    wpa: bool = False,
) -> Multiples:
    """`wpa`: zoals `historische_multiples`, met de winst per aandeel uit nettowinst en
    aandelen zoals rekenversie 12 en eerder."""
    if wpa:
        aandelen = waarden.get("aandelen_uitstaand")
        if nettowinst is not None and aandelen:
            with localcontext(Context(prec=34)):
                waarden = {**waarden, "wpa_verwaterd_underlying": nettowinst / aandelen}
    elif nettowinst is not None:
        waarden = {**waarden, "nettowinst_gewone_aandeelhouders": nettowinst}
    multiples = historische_multiples(koers, waarden, wpa=wpa)
    if not operationele_leases:
        return multiples
    ev = multiples.ev_ebitda
    return replace(
        multiples,
        ev_ebitda=Maat(
            ev.waarde,
            "conditioneel" if ev.waarde is not None else ev.status,
            (*ev.redenen, LEASE_REDEN),
        ),
    )
