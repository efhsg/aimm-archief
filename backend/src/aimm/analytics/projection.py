"""Interne jaarbrug, liquiditeit en aansluitcontroles."""

from dataclasses import replace
from decimal import Decimal

from aimm.analytics.contracts import (
    Aandelentransactie,
    Beloningsbudget,
    Cashbeloning,
    Controle,
    Eenheid,
    Jaarbrug,
    Jaarinvoer,
    Liquiditeit,
    Maat,
    Scenario,
    Stand,
    Status,
    Uitkeringsbasis,
)

NUL = Decimal(0)
EEN = Decimal(1)
REL_TOLERANTIE = Decimal("1e-8")
ABS_TOLERANTIE = Decimal("1e-9")


def _transactie(transactie: Aandelentransactie | None) -> tuple[Decimal, Decimal]:
    """A.5: splits een aandelenstroom in cash en aantal aandelen."""
    if transactie is None:
        return NUL, NUL
    return transactie.bedrag, transactie.bedrag / transactie.prijs


def _sbc(jaar: Jaarinvoer, begin: Stand, kosten: Decimal) -> tuple[Decimal, Decimal | None]:
    """A.5: verwerk precies één expliciete SBC-afwikkeling."""
    if isinstance(jaar.sbc, Cashbeloning):
        return NUL, NUL
    if isinstance(jaar.sbc, Beloningsbudget):
        return kosten, jaar.sbc.afwikkelingswaarde / jaar.sbc.referentieprijs
    return (
        kosten,
        None if begin.aandelen is None else begin.aandelen * jaar.sbc.fractie_openingsaandelen,
    )


def _inkoop(
    jaar: Jaarinvoer, sbc_aandelen: Decimal | None
) -> tuple[Decimal | None, Decimal | None]:
    cash, aantal = _transactie(jaar.vrijwillige_inkoop)
    if jaar.compensatie_inkoopprijs is None:
        return cash, aantal
    if sbc_aandelen is None:
        return None, None
    return cash + sbc_aandelen * jaar.compensatie_inkoopprijs, aantal + sbc_aandelen


def _jaarbrug(
    begin: Stand,
    jaar: Jaarinvoer,
    buffer: Decimal,
    basis: Uitkeringsbasis,
    pad: str,
) -> Jaarbrug:
    """A.4-A.5: rente over opening, transacties en uitkeringen op jaarultimo."""
    omzet = begin.omzet * (EEN + jaar.omzetgroei)
    ebit = omzet * jaar.ebitmarge
    schuldrente = begin.bruto_schuld * jaar.schuldrentevoet
    cashrente = ebt = belasting = nettowinst = None
    if begin.cash is not None or not jaar.cashrentevoet:
        cashrente = begin.cash * jaar.cashrentevoet if begin.cash is not None else NUL
        ebt = ebit - schuldrente + cashrente
        belasting = max(ebt, NUL) * jaar.belastingtarief
        nettowinst = ebt - belasting
    afschrijvingen = omzet * jaar.afschrijvingsratio
    sbc_kosten = omzet * jaar.sbc_ratio
    sbc_addback, sbc_aandelen = _sbc(jaar, begin, sbc_kosten)
    werkkapitaal = omzet * jaar.werkkapitaalratio
    delta_wc = werkkapitaal - begin.werkkapitaal
    cfo = cash_fcf = cash_fcfe = None
    capex = omzet * jaar.capexratio
    leaseaflossing = omzet * jaar.leaseaflossingsratio
    if nettowinst is not None:
        cfo = nettowinst + afschrijvingen + sbc_addback + jaar.overige_nietkas - delta_wc
        cfo += jaar.cashcorrectie
        cash_fcf = cfo - capex - leaseaflossing
        cash_fcfe = cash_fcf + jaar.nieuwe_schuld - jaar.aflossing
    if jaar.aflossing > begin.bruto_schuld:
        raise ValueError(f"{pad}.aflossing overschrijdt de openingsschuld")
    bruto_schuld = begin.bruto_schuld + jaar.nieuwe_schuld - jaar.aflossing

    emissieopbrengst, externe_aandelen = _transactie(jaar.emissie)
    inkoopcash, ingekochte_aandelen = _inkoop(jaar, sbc_aandelen)
    aandelen = gewoon_dividend = dividend = cash_voor_sweep = eindcash = extra_dividend = None
    beleid = "dividend boven de buffer" if basis == "capaciteit" else jaar.cashbeleid
    if begin.aandelen is not None and sbc_aandelen is not None and ingekochte_aandelen is not None:
        aandelen = begin.aandelen + sbc_aandelen + externe_aandelen - ingekochte_aandelen
        if aandelen <= NUL:
            raise ValueError(f"{pad}.aandelen op jaarultimo moeten positief zijn")

    # Zonder stand blijft de kasbrug bruikbaar zolang geen bedrag van het aantal afhangt.
    if cash_fcfe is not None and (aandelen is not None or not jaar.dividendvloer):
        vloer = jaar.dividendvloer * aandelen if aandelen is not None else NUL
        gewoon_dividend = max(vloer, jaar.payout * max(cash_fcfe, NUL))
        if begin.cash is not None and inkoopcash is not None:
            cash_voor_sweep = (
                begin.cash + cash_fcfe + emissieopbrengst - inkoopcash - gewoon_dividend
            )
            sweep = beleid == "dividend boven de buffer"
            extra_dividend = max(cash_voor_sweep - buffer, NUL) if sweep else NUL
            eindcash = min(cash_voor_sweep, buffer) if sweep else cash_voor_sweep
            dividend = gewoon_dividend + extra_dividend

    return Jaarbrug(
        begin=begin,
        eind=Stand(
            omzet=omzet,
            cash=eindcash,
            bruto_schuld=bruto_schuld,
            aandelen=aandelen,
            werkkapitaal=werkkapitaal,
        ),
        ebit=ebit,
        schuldrentevoet=jaar.schuldrentevoet,
        belastingtarief=jaar.belastingtarief,
        schuldrente=schuldrente,
        cashrente=cashrente,
        ebt=ebt,
        belasting=belasting,
        nettowinst=nettowinst,
        afschrijvingen=afschrijvingen,
        sbc_kosten=sbc_kosten,
        sbc_addback=sbc_addback,
        sbc_aandelen=sbc_aandelen,
        delta_werkkapitaal=delta_wc,
        overige_nietkas=jaar.overige_nietkas,
        cashcorrectie=jaar.cashcorrectie,
        cfo=cfo,
        capex=capex,
        leaseaflossing=leaseaflossing,
        cash_fcf=cash_fcf,
        cash_fcfe=cash_fcfe,
        nieuwe_schuld=jaar.nieuwe_schuld,
        aflossing=jaar.aflossing,
        emissieopbrengst=emissieopbrengst,
        externe_aandelen=externe_aandelen,
        inkoopcash=inkoopcash,
        ingekochte_aandelen=ingekochte_aandelen,
        gewoon_dividend=gewoon_dividend,
        cash_voor_sweep=cash_voor_sweep,
        extra_dividend=extra_dividend,
        dividend=dividend,
        dividend_per_aandeel=dividend / aandelen
        if dividend is not None and aandelen is not None
        else None,
        cashbeleid=beleid,
        buffer=buffer,
    )


def projecteer(
    opening: Stand, scenario: Scenario, basis: Uitkeringsbasis, *, operationele_leases: bool = False
) -> tuple[Jaarbrug, ...]:
    """A.4: sluit ieder jaar aan op de eindstand van het voorafgaande jaar."""
    jaren = []
    begin = opening
    for tijd, (jaar, buffer) in enumerate(
        zip(scenario.jaren, scenario.bufferpad[1:], strict=True), 1
    ):
        brug = _jaarbrug(
            begin,
            replace(jaar, leaseaflossingsratio=NUL) if operationele_leases else jaar,
            buffer,
            basis,
            f"{scenario.rol}.jaren[{tijd}]",
        )
        jaren.append(brug)
        begin = brug.eind
    return tuple(jaren)


def _liquide(jaar: int, cash: Decimal, buffer: Decimal) -> Liquiditeit:
    """A.6: toets financiering vóór bufferruimte, zonder afrondingsmarge."""
    ruimte = cash - buffer
    if cash < NUL:
        return Liquiditeit(
            jaar=jaar,
            cash=cash,
            buffer=buffer,
            ruimte=ruimte,
            soort="financieringstekort",
            tekort=-cash,
        )
    return Liquiditeit(
        jaar=jaar,
        cash=cash,
        buffer=buffer,
        ruimte=ruimte,
        soort="buffertekort" if ruimte < NUL else "toereikend",
        tekort=max(-ruimte, NUL),
    )


def liquiditeit(
    jaren: tuple[Jaarbrug, ...], buffers: tuple[Decimal, ...]
) -> tuple[Liquiditeit, ...]:
    """A.6: toets de opening en alle jaarultimo's, ook na H."""
    cashstanden = (jaren[0].begin.cash, *(jaar.eind.cash for jaar in jaren))
    return tuple(
        _liquide(tijd, cash, buffer)
        for tijd, (cash, buffer) in enumerate(zip(cashstanden, buffers, strict=True))
        if cash is not None
    )


def controle(
    naam: str,
    verwacht: Decimal,
    berekend: Decimal,
    eenheid: Eenheid,
) -> Controle:
    """A.13: aansluitverschil met absolute en relatieve rekentolerantie."""
    tolerantie = max(ABS_TOLERANTIE, REL_TOLERANTIE * max(abs(verwacht), abs(berekend)))
    verschil = berekend - verwacht
    return Controle(
        naam=naam,
        verwacht=verwacht,
        berekend=berekend,
        verschil=verschil,
        eenheid=eenheid,
        tolerantie=tolerantie,
        status="geslaagd" if abs(verschil) <= tolerantie else "afwijking",
        reden=None,
    )


def brugcontroles(jaren: tuple[Jaarbrug, ...]) -> tuple[Controle, ...]:
    """A.13: herleid de eindstanden rechtstreeks uit de fysieke jaarstromen."""
    controles: list[Controle] = []
    for tijd, jaar in enumerate(jaren, 1):
        if jaar.eind.cash is not None and (
            jaar.begin.cash is not None
            and jaar.cfo is not None
            and jaar.inkoopcash is not None
            and jaar.dividend is not None
        ):
            cash = (
                jaar.begin.cash
                + jaar.cfo
                - jaar.capex
                - jaar.leaseaflossing
                + jaar.nieuwe_schuld
                - jaar.aflossing
                + jaar.emissieopbrengst
                - jaar.inkoopcash
                - jaar.dividend
            )
            controles.append(controle(f"jaar {tijd} cash", cash, jaar.eind.cash, "bedrag"))
        schuld = jaar.begin.bruto_schuld + jaar.nieuwe_schuld - jaar.aflossing
        controles.append(controle(f"jaar {tijd} schuld", schuld, jaar.eind.bruto_schuld, "bedrag"))
        if jaar.eind.aandelen is not None and (
            jaar.begin.aandelen is not None
            and jaar.sbc_aandelen is not None
            and jaar.ingekochte_aandelen is not None
        ):
            aandelen = (
                jaar.begin.aandelen
                + jaar.sbc_aandelen
                + jaar.externe_aandelen
                - jaar.ingekochte_aandelen
            )
            controles.append(
                controle(f"jaar {tijd} aandelen", aandelen, jaar.eind.aandelen, "aandelen")
            )
    return tuple(controles)


def kwalificeer(maat: Maat, status: Status, redenen: tuple[str, ...]) -> Maat:
    """A.6: houd een diagnose zichtbaar met de reden waarom zij niet vrij bruikbaar is."""
    return Maat(
        maat.waarde, status if maat.waarde is not None else maat.status, maat.redenen + redenen
    )
