"""Interne jaarbrug, liquiditeit en aansluitcontroles."""

from dataclasses import dataclass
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


def _sbc(jaar: Jaarinvoer, begin: Stand, kosten: Decimal) -> tuple[Decimal, Decimal]:
    """A.5: verwerk precies één expliciete SBC-afwikkeling."""
    if isinstance(jaar.sbc, Cashbeloning):
        return NUL, NUL
    if isinstance(jaar.sbc, Beloningsbudget):
        return kosten, jaar.sbc.afwikkelingswaarde / jaar.sbc.referentieprijs
    return kosten, begin.aandelen * jaar.sbc.fractie_openingsaandelen


def _jaarbrug(
    begin: Stand, jaar: Jaarinvoer, buffer: Decimal, basis: Uitkeringsbasis, pad: str
) -> Jaarbrug:
    """A.4-A.5: rente over opening, transacties en uitkeringen op jaarultimo."""
    omzet = begin.omzet * (EEN + jaar.omzetgroei)
    ebit = omzet * jaar.ebitmarge
    schuldrente = begin.bruto_schuld * jaar.schuldrentevoet
    cashrente = begin.cash * jaar.cashrentevoet
    ebt = ebit - schuldrente + cashrente
    belasting = max(ebt, NUL) * jaar.belastingtarief
    nettowinst = ebt - belasting
    afschrijvingen = omzet * jaar.afschrijvingsratio
    sbc_kosten = omzet * jaar.sbc_ratio
    sbc_addback, sbc_aandelen = _sbc(jaar, begin, sbc_kosten)
    werkkapitaal = omzet * jaar.werkkapitaalratio
    delta_wc = werkkapitaal - begin.werkkapitaal
    cfo = nettowinst + afschrijvingen + sbc_addback + jaar.overige_nietkas - delta_wc
    cfo += jaar.cashcorrectie
    capex = omzet * jaar.capexratio
    cash_fcf = cfo - capex
    cash_fcfe = cash_fcf + jaar.nieuwe_schuld - jaar.aflossing
    if jaar.aflossing > begin.bruto_schuld:
        raise ValueError(f"{pad}.aflossing overschrijdt de openingsschuld")
    bruto_schuld = begin.bruto_schuld + jaar.nieuwe_schuld - jaar.aflossing

    emissieopbrengst, externe_aandelen = _transactie(jaar.emissie)
    inkoopcash, ingekochte_aandelen = _transactie(jaar.vrijwillige_inkoop)
    if jaar.compensatie_inkoopprijs is not None:
        inkoopcash += sbc_aandelen * jaar.compensatie_inkoopprijs
        ingekochte_aandelen += sbc_aandelen
    aandelen = begin.aandelen + sbc_aandelen + externe_aandelen - ingekochte_aandelen
    if aandelen <= NUL:
        raise ValueError(f"{pad}.aandelen op jaarultimo moeten positief zijn")

    gewoon_dividend = max(jaar.dividendvloer * aandelen, jaar.payout * max(cash_fcfe, NUL))
    cash_voor_sweep = begin.cash + cash_fcfe + emissieopbrengst - inkoopcash - gewoon_dividend
    beleid = "dividend boven de buffer" if basis == "capaciteit" else jaar.cashbeleid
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
        dividend_per_aandeel=dividend / aandelen,
        cashbeleid=beleid,
        buffer=buffer,
    )


def projecteer(opening: Stand, scenario: Scenario, basis: Uitkeringsbasis) -> tuple[Jaarbrug, ...]:
    """A.4: sluit ieder jaar aan op de eindstand van het voorafgaande jaar."""
    jaren = []
    begin = opening
    for tijd, (jaar, buffer) in enumerate(
        zip(scenario.jaren, scenario.bufferpad[1:], strict=True), 1
    ):
        brug = _jaarbrug(begin, jaar, buffer, basis, f"{scenario.rol}.jaren[{tijd}]")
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
        cash = (
            jaar.begin.cash
            + jaar.cfo
            - jaar.capex
            + jaar.nieuwe_schuld
            - jaar.aflossing
            + jaar.emissieopbrengst
            - jaar.inkoopcash
            - jaar.dividend
        )
        schuld = jaar.begin.bruto_schuld + jaar.nieuwe_schuld - jaar.aflossing
        aandelen = (
            jaar.begin.aandelen
            + jaar.sbc_aandelen
            + jaar.externe_aandelen
            - jaar.ingekochte_aandelen
        )
        controles.extend(
            (
                controle(f"jaar {tijd} cash", cash, jaar.eind.cash, "bedrag"),
                controle(f"jaar {tijd} schuld", schuld, jaar.eind.bruto_schuld, "bedrag"),
                controle(f"jaar {tijd} aandelen", aandelen, jaar.eind.aandelen, "aandelen"),
            )
        )
    return tuple(controles)


def kwalificeer(maat: Maat, status: Status, redenen: tuple[str, ...]) -> Maat:
    """A.6: houd een diagnose zichtbaar met de reden waarom zij niet vrij bruikbaar is."""
    return Maat(
        maat.waarde, status if maat.waarde is not None else maat.status, maat.redenen + redenen
    )


@dataclass(frozen=True, slots=True)
class Helling:
    """A.11: onder- en bovengrens van de afgeleide naar uniforme omzetgroei."""

    laag: Decimal
    hoog: Decimal

    def __add__(self, ander: Helling) -> Helling:
        """A.11: tel hellingen van gecombineerde kasstromen op."""
        return Helling(self.laag + ander.laag, self.hoog + ander.hoog)

    def maal(self, factor: Decimal) -> Helling:
        """A.11: schaal hellingen, met omkering bij een negatief teken."""
        laag, hoog = self.laag * factor, self.hoog * factor
        return Helling(min(laag, hoog), max(laag, hoog))

    def bereik(self, straal: Decimal) -> Decimal:
        """A.11: maximale waardeverandering vanaf het midden van het interval."""
        return max(abs(self.laag), abs(self.hoog)) * straal

    def bij_positief(
        self,
        waarde: Decimal,
        straal: Decimal,
        positief: Helling,
        overige: Helling,
    ) -> Helling:
        """A.11: begrens beide takken als een schakelgrens binnen het interval kan liggen."""
        bereik = self.bereik(straal)
        if waarde >= bereik:
            return positief
        if waarde <= -bereik:
            return overige
        return Helling(min(positief.laag, overige.laag), max(positief.hoog, overige.hoog))


def _cash_fcfe_helling(
    jaar: Jaarinvoer,
    brug: Jaarbrug,
    omzet: Helling,
    begin: tuple[Helling, Helling],
    straal: Decimal,
) -> Helling:
    """A.4 en A.11: leid de gevoeligheid voor omzetgroei af inclusief de belastingschijf."""
    begincash, begin_wc = begin
    ebt = omzet.maal(jaar.ebitmarge) + begincash.maal(jaar.cashrentevoet)
    winst = ebt.bij_positief(brug.ebt, straal, ebt.maal(EEN - jaar.belastingtarief), ebt)
    sbc_ratio = NUL if isinstance(jaar.sbc, Cashbeloning) else jaar.sbc_ratio
    ratio = jaar.afschrijvingsratio + sbc_ratio - jaar.capexratio - jaar.werkkapitaalratio
    return winst + omzet.maal(ratio) + begin_wc


def _cashbeleid_hellingen(
    jaar: Jaarinvoer,
    brug: Jaarbrug,
    vrij: Helling,
    begincash: Helling,
    straal: Decimal,
) -> tuple[Helling, Helling]:
    """A.5 en A.11: begrens dividend en eindcash aan weerszijden van vloer en sweep."""
    nul = Helling(NUL, NUL)
    payout = vrij.maal(jaar.payout)
    vloer = jaar.dividendvloer * brug.eind.aandelen
    gewoon = payout.bij_positief(jaar.payout * brug.cash_fcfe - vloer, straal, payout, nul)
    beschikbaar = begincash + vrij
    cash = beschikbaar + gewoon.maal(-EEN)
    if brug.cashbeleid != "dividend boven de buffer":
        return gewoon, cash
    ruimte = brug.cash_voor_sweep - brug.buffer
    return (
        cash.bij_positief(ruimte, straal, beschikbaar, gewoon),
        cash.bij_positief(ruimte, straal, nul, cash),
    )


def groeihellingen(
    scenario: Scenario,
    jaren: tuple[Jaarbrug, ...],
    onder: Decimal,
    boven: Decimal,
) -> tuple[tuple[Helling, ...], Helling, Helling]:
    """A.11: begrens de afgeleiden van D[t], overtollige cash en omzet op N."""
    straal = (boven - onder) / 2
    opening = jaren[0].begin
    cash = wc = omzet = Helling(NUL, NUL)
    dividenden: list[Helling] = []
    waarden = zip(scenario.jaren, jaren, strict=True)
    for tijd, (jaar, brug) in enumerate(waarden, 1):
        omzet = Helling(
            tijd * opening.omzet * (EEN + onder) ** (tijd - 1),
            tijd * opening.omzet * (EEN + boven) ** (tijd - 1),
        )
        vrij = _cash_fcfe_helling(jaar, brug, omzet, (cash, wc), straal)
        dividend, cash = _cashbeleid_hellingen(jaar, brug, vrij, cash, straal)
        dividenden.append(dividend.maal(EEN / brug.eind.aandelen))
        wc = omzet.maal(jaar.werkkapitaalratio)
    ruimte = jaren[-1].eind.cash - scenario.bufferpad[-1]
    overtollig = cash.bij_positief(ruimte, straal, cash, Helling(NUL, NUL))
    return tuple(dividenden), overtollig, omzet
