"""Interne FCFE-waardering per blijvend aandeel."""

from dataclasses import replace
from decimal import Context, Decimal, localcontext

from aimm.analytics.contracts import (
    Controle,
    Eenheid,
    EvPosten,
    Horizonbrug,
    Jaarbrug,
    Maat,
    Methode,
    Multiples,
    Status,
    Terminaal,
    Waardering,
)
from aimm.analytics.projection import EEN, NUL, controle, kwalificeer


def economische_pv(ontvangsten: tuple[Decimal, ...], slot: Decimal, voet: Decimal) -> Decimal:
    """A.8: contante waarde van jaarlijkse ontvangsten en een slotwaarde na de uitkering."""
    factor = EEN + voet
    return sum(
        (bedrag / factor**jaar for jaar, bedrag in enumerate(ontvangsten, 1)), NUL
    ) + slot / factor ** len(ontvangsten)


def _eindfase_redenen(ni_norm: Decimal, terminaal: Terminaal, k_e: Decimal) -> tuple[str, ...]:
    """A.7: verzamel alle geschonden voorwaarden van de FCFE-perpetuïteit."""
    voorwaarden = (
        (ni_norm > NUL, "NI_norm moet positief zijn."),
        (terminaal.groei >= NUL, "terminale groei moet minstens nul zijn."),
        (k_e > terminaal.groei, "k_e terminaal moet groter zijn dan g."),
        (terminaal.rendement_nieuw_eigen_vermogen > terminaal.groei, "R_E moet groter zijn dan g."),
    )
    return tuple(reden for geldig, reden in voorwaarden if not geldig)


def fcfe_perpetuiteit(
    jaren: tuple[Jaarbrug, ...],
    terminaal: Terminaal,
    buffer_n: Decimal,
    h: int,
    k_e: Decimal | None,
) -> Waardering:
    """A.7-A.8: normaliseer winst, waardeer de perpetuïteit en leid P[N], P[H] en V0 af,
    alles met één k_e: die van de run (scenario-DCF, risico in kasstromen en gewichten)."""
    laatste = jaren[-1]
    cashbeloning = laatste.eind.omzet * terminaal.cashbeloningsratio
    schuldrente = laatste.eind.bruto_schuld * laatste.schuldrentevoet
    ebit_norm = laatste.ebit + laatste.sbc_kosten - cashbeloning
    ebt_norm = ebit_norm - schuldrente
    ni_norm = ebt_norm - max(ebt_norm, NUL) * laatste.belastingtarief
    overtollig = max(laatste.eind.cash - buffer_n, NUL) if laatste.eind.cash is not None else None
    redenen = (
        ("Marktgegevens voor k_e ontbreken.",)
        if k_e is None
        else _eindfase_redenen(ni_norm, terminaal, k_e)
    )
    herinvestering = fcfe = None
    if k_e is None or redenen or laatste.eind.aandelen is None or overtollig is None:
        tv = p_n = v0 = p_h = Maat(None, "onbeschikbaar", redenen)
    else:
        groei = terminaal.groei
        herinvestering = groei / terminaal.rendement_nieuw_eigen_vermogen
        fcfe = ni_norm * (EEN + groei) * (EEN - herinvestering)
        tv_waarde = fcfe / (k_e - groei)
        p_n_waarde = (tv_waarde + overtollig) / laatste.eind.aandelen
        dividenden = tuple(jaar.dividendbedrag_per_aandeel for jaar in jaren)
        tv = Maat(tv_waarde, "bruikbaar", ())
        p_n = Maat(p_n_waarde, "bruikbaar", ())
        v0 = Maat(economische_pv(dividenden, p_n_waarde, k_e), "bruikbaar", ())
        p_h = Maat(economische_pv(dividenden[h:], p_n_waarde, k_e), "bruikbaar", ())
    return Waardering(
        ebit_norm=ebit_norm,
        ebt_norm=ebt_norm,
        ni_norm=ni_norm,
        cashbeloning_norm=cashbeloning,
        schuldrente_norm=schuldrente,
        overtollige_cash=overtollig,
        herinvesteringsfractie=herinvestering,
        fcfe_n_plus_1=fcfe,
        tv=tv,
        p_n=p_n,
        v0=v0,
        p_h=p_h,
    )


def waarderingsstatus(
    waardering: Waardering, status: Status, redenen: tuple[str, ...]
) -> Waardering:
    """A.6: label de economische getallen met de financieringsstatus van het hele pad."""
    if not redenen:
        return waardering
    return replace(
        waardering,
        tv=kwalificeer(waardering.tv, status, redenen),
        p_n=kwalificeer(waardering.p_n, status, redenen),
        v0=kwalificeer(waardering.v0, status, redenen),
        p_h=kwalificeer(waardering.p_h, status, redenen),
    )


def waarderingscontroles(
    waarde: Waardering,
    jaren: tuple[Jaarbrug, ...],
    terminaal: Terminaal,
    h: int,
    k_e: Decimal | None,
) -> tuple[Controle, ...]:
    """A.13: sluit de eindfase en de opsplitsing van de contante waarde op H aan."""
    if (
        k_e is None
        or jaren[-1].eind.aandelen is None
        or waarde.overtollige_cash is None
        or waarde.fcfe_n_plus_1 is None
        or waarde.tv.waarde is None
        or waarde.p_n.waarde is None
        or waarde.v0.waarde is None
        or waarde.p_h.waarde is None
    ):
        reden = " ".join(waarde.v0.redenen)
        aansluitingen: tuple[tuple[str, Eenheid], ...] = (
            ("FCFE N+1", "bedrag"),
            ("eindwaarde op N", "bedrag"),
            ("prijs op N", "bedrag per aandeel"),
            ("horizonidentiteit", "bedrag per aandeel"),
        )
        return tuple(
            Controle(
                naam=naam,
                verwacht=None,
                berekend=None,
                verschil=None,
                eenheid=eenheid,
                tolerantie=None,
                status="n.v.t.",
                reden=reden,
            )
            for naam, eenheid in aansluitingen
        )
    dividenden = tuple(jaar.dividendbedrag_per_aandeel for jaar in jaren[:h])
    winst_volgend_jaar = waarde.ni_norm * (EEN + terminaal.groei)
    herinvestering = winst_volgend_jaar * terminaal.groei / terminaal.rendement_nieuw_eigen_vermogen
    return (
        controle("FCFE N+1", winst_volgend_jaar - herinvestering, waarde.fcfe_n_plus_1, "bedrag"),
        controle(
            "eindwaarde op N",
            waarde.fcfe_n_plus_1,
            waarde.tv.waarde * (k_e - terminaal.groei),
            "bedrag",
        ),
        controle(
            "prijs op N",
            waarde.tv.waarde + waarde.overtollige_cash,
            waarde.p_n.waarde * jaren[-1].eind.aandelen,
            "bedrag",
        ),
        controle(
            "horizonidentiteit",
            waarde.v0.waarde,
            economische_pv(dividenden, waarde.p_h.waarde, k_e),
            "bedrag per aandeel",
        ),
    )


_EV_POSTEN = (
    "aandelen_uitstaand",
    "bruto_schuld_totaal",
    "liquide_middelen",
    "kortlopende_beleggingen",
    "minderheidsbelangen",
    "bedrijfsresultaat_ifrs",
    "afschrijvingen_amortisatie",
)


EBITDA_REDEN = "EBITDA niet positief"
LEASE_REDEN = "Beperkt vergelijkbaar: historie met leaseschuld, model na leasekosten."


def terugkerende_fcfe(jaar: Jaarbrug) -> Decimal | None:
    """FCFE op H na schuldrente op eindschuld, belasting en economische SBC, zonder kasrente
    of schuldmutaties (Damodaran, consistentie van multiples)."""
    ebt = jaar.ebit - jaar.eind.bruto_schuld * jaar.schuldrentevoet
    nettowinst = ebt - max(ebt, NUL) * jaar.belastingtarief
    if jaar.cash_fcf is None or jaar.nettowinst is None:
        return None
    return jaar.cash_fcf - jaar.sbc_addback - jaar.nettowinst + nettowinst


def horizonbrug(jaar: Jaarbrug, methode: Methode, ev_posten: EvPosten | None) -> Horizonbrug:
    return Horizonbrug(
        aandelen=jaar.eind.aandelen,
        bruto_schuld=jaar.eind.bruto_schuld,
        cash=jaar.eind.cash,
        ebit=jaar.ebit,
        afschrijvingen=jaar.afschrijvingen,
        nettowinst=jaar.nettowinst,
        fcfe=terugkerende_fcfe(jaar),
        overtollige_cash=max(jaar.eind.cash - jaar.buffer, NUL)
        if jaar.eind.cash is not None
        else None,
        ev_posten=ev_posten,
        operationele_leases=methode.leases == "operationeel",
    )


def _kw(koers: Decimal, waarden: dict[str, Decimal]) -> Maat:
    winst = "nettowinst_gewone_aandeelhouders"
    ontbreekt = tuple(
        f"{post} ontbreekt" for post in (winst, "aandelen_uitstaand") if post not in waarden
    )
    if ontbreekt:
        return Maat(None, "onbeschikbaar", ontbreekt)
    if waarden[winst] <= NUL:
        return Maat(None, "onbeschikbaar", (f"{winst} is niet positief",))
    return Maat(koers * waarden["aandelen_uitstaand"] / waarden[winst], "bruikbaar", ())


def _kw_uit_wpa(koers: Decimal, waarden: dict[str, Decimal]) -> Maat:
    wpa = waarden.get("wpa_verwaterd_underlying")
    if wpa is None:
        return Maat(None, "onbeschikbaar", ("wpa_verwaterd_underlying ontbreekt",))
    if wpa <= NUL:
        return Maat(None, "onbeschikbaar", ("wpa_verwaterd_underlying is niet positief",))
    return Maat(koers / wpa, "bruikbaar", ())


def ev_correctie(schuld: Decimal, cash: Decimal, posten: EvPosten) -> Decimal:
    """Brug van beurswaarde naar EV, met financieringsleases in de bruto schuld."""
    return schuld - cash - posten.kortlopende_beleggingen + posten.minderheidsbelangen


def historische_multiples(
    koers: Decimal | None,
    waarden: dict[str, Decimal],
    *,
    wpa: bool = False,
    aandelen_reden: str | None = None,
) -> Multiples:
    """A.7: prijswinst en EV inclusief leases per afgesloten boekjaar. De K/W is de beurswaarde
    (koers maal aandelen) gedeeld door de nettowinst, zoals op de horizon. `wpa`: de K/W van
    rekenversie 12 en eerder, koers gedeeld door `wpa_verwaterd_underlying`; alleen voor een
    run zonder opgeslagen historie, zodat haar weergave gelijk blijft."""
    if aandelen_reden is not None or koers is None:
        ontbreekt = Maat(None, "onbeschikbaar", (aandelen_reden or "slotkoers ontbreekt",))
        return Multiples(ontbreekt, ontbreekt)

    with localcontext(Context(prec=34)):
        kw = _kw_uit_wpa(koers, waarden) if wpa else _kw(koers, waarden)
        ontbrekende_posten = tuple(
            f"{post} ontbreekt" for post in _EV_POSTEN if post not in waarden
        )
        if ontbrekende_posten:
            return Multiples(kw, Maat(None, "onbeschikbaar", ontbrekende_posten))
        aandelen, schuld, cash, beleggingen, belangen, ebit, afschrijvingen = (
            waarden[post] for post in _EV_POSTEN
        )
        ebitda = ebit + afschrijvingen
        if ebitda <= NUL:
            return Multiples(kw, Maat(None, "onbeschikbaar", (EBITDA_REDEN,)))
        ev = koers * aandelen + ev_correctie(
            schuld,
            cash,
            EvPosten(kortlopende_beleggingen=beleggingen, minderheidsbelangen=belangen),
        )
        return Multiples(kw, Maat(ev / ebitda, "bruikbaar", ()))
