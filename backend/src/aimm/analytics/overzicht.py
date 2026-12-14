"""Overzicht: jaarcijfers, waarderingsbanden en grenssignalen uit lokale gegevens, zonder run.

Hergebruikt de maatstaven van de runhistorie (`run_output`), de multiples (`valuation`), de
kasbrug (`kasbrug`) en de grensafstand (`decision`); alleen de mediaan, de EV/EBIT, het
FCF- en dividendrendement en de splitsingsvergelijking zijn hier nieuw (design.md, Rekenbasis).
"""

from calendar import monthrange
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Context, Decimal, localcontext
from statistics import median
from typing import cast

from aimm.analytics._run_input import _decimaal, _ev_bij_p0, document_van
from aimm.analytics.basislijn import openingsdatum
from aimm.analytics.contracts import EvPosten, Maat
from aimm.analytics.decision import grensafstand
from aimm.analytics.leesbehoefte import Jaarwaarden
from aimm.analytics.projection import EEN, NUL
from aimm.analytics.returns import niet_van_toepassing
from aimm.analytics.run_contracts import Document, Json, SnapshotInvoer
from aimm.analytics.run_output import (
    _jaarmaatstaven,
    _quotient,
    cyclus,
    multipleband,
    rendement_op_kapitaal,
)
from aimm.analytics.valuation import ev_correctie, historische_multiples

# De laatste vijf afgesloten boekjaren vormen de historische band (design.md, Rekenbasis).
BANDJAREN = 5
# Financiële ontwikkeling en kwaliteit tonen hoogstens zeven afgesloten boekjaren.
REEKSJAREN = 7
MATEN = ("kw", "ev_ebit", "ev_ebitda", "fcf_rendement", "dividendrendement")


def waarderingsband(reeks: list[tuple[str, Decimal]]) -> Document:
    """Laag en hoog volgens `multipleband`, met de mediaan (middelste waarde, of het gemiddelde
    van de twee middelste) en het aantal geldige waarnemingen."""
    band = multipleband(reeks)
    band["aantal"] = len(reeks)
    if reeks:
        band["mediaan"] = median(waarde for _, waarde in reeks)
    return band


@dataclass(frozen=True, slots=True)
class Jaarbasis:
    """Wat een multiple op één koers nodig heeft: posten, gerealiseerde FCF en dividend."""

    waarden: dict[str, Decimal]
    fcf: Decimal | None
    fcf_reden: str


def _maat(waarde: Decimal | None, reden: str) -> Maat:
    return Maat(waarde, "bruikbaar", ()) if waarde is not None else niet_van_toepassing(reden)


# De standen van de ondernemingswaarde, zoals `historische_multiples` ze vraagt.
EV_STANDEN = (
    "aandelen_uitstaand",
    "bruto_schuld_totaal",
    "liquide_middelen",
    "kortlopende_beleggingen",
    "minderheidsbelangen",
)


def ondernemingswaarde(koers: Decimal | None, waarden: dict[str, Decimal]) -> Maat:
    """Beurswaarde plus `ev_correctie`, met dezelfde verplichte posten als EV/EBITDA in
    `historische_multiples`: een ontbrekende post (ook minderheidsbelangen) is geen nul."""
    if koers is None:
        return Maat(None, "onbeschikbaar", ("slotkoers ontbreekt",))
    ontbreekt = tuple(f"{post} ontbreekt" for post in EV_STANDEN if post not in waarden)
    if ontbreekt:
        return Maat(None, "onbeschikbaar", ontbreekt)
    with localcontext(Context(prec=34)):
        ev = koers * waarden["aandelen_uitstaand"] + ev_correctie(
            waarden["bruto_schuld_totaal"],
            waarden["liquide_middelen"],
            EvPosten(
                kortlopende_beleggingen=waarden["kortlopende_beleggingen"],
                minderheidsbelangen=waarden["minderheidsbelangen"],
            ),
        )
    return Maat(ev, "bruikbaar", ())


def ttm_grondslag(invoer: SnapshotInvoer) -> tuple[dict[str, Decimal], Document] | None:
    """Operationeel resultaat over de twaalf maanden tot de kwartaalopening met de
    kwartaalbalans, zoals de multiples bij P0 van een run (`_ev_bij_p0`), en die periode;
    None zonder bewezen aansluitende kwartalen (dan geldt het laatste boekjaar)."""
    grond = _ev_bij_p0(invoer, openingsdatum(invoer))
    waarden = grond.get("waarden")
    if not isinstance(waarden, dict):
        return None
    return {k: _decimaal(v, k) for k, v in waarden.items()}, cast(Document, grond["periode"])


def multiples_op_koers(koers: Decimal | None, basis: Jaarbasis) -> dict[str, Maat]:
    """K/W en EV/EBITDA uit `historische_multiples`; EV/EBIT deelt dezelfde
    `ondernemingswaarde` door het IFRS-bedrijfsresultaat; FCF-rendement = gerealiseerde vrije
    kasstroom / beurswaarde. Bij een niet-positieve winst geen multiple."""
    waarden = basis.waarden
    multiples = historische_multiples(koers, Jaarwaarden(waarden))
    aandelen = waarden.get("aandelen_uitstaand")
    ev = ondernemingswaarde(koers, waarden)
    with localcontext(Context(prec=34)):
        beurswaarde = koers * aandelen if koers is not None and aandelen is not None else None
        ev_ebit = (
            ev
            if ev.waarde is None
            else _quotient(
                ev.waarde,
                waarden.get("bedrijfsresultaat_ifrs"),
                "bedrijfsresultaat_ifrs ontbreekt",
                "EBIT is niet positief.",
            )
        )
        fcf_rendement = _quotient(
            basis.fcf,
            beurswaarde,
            basis.fcf_reden if basis.fcf is None else "Koers of aandelen ontbreken.",
            "Beurswaarde is niet positief.",
        )
    return {
        "kw": multiples.kw,
        "ev_ebit": ev_ebit,
        "ev_ebitda": multiples.ev_ebitda,
        "fcf_rendement": fcf_rendement,
    }


def _jaarwaarden(rij: Document) -> dict[str, Decimal]:
    return {pad: _decimaal(getal, pad) for pad, getal in cast(Document, rij["waarden"]).items()}


def _slotkoers(rij: Document) -> Decimal | None:
    koers = rij.get("koers")
    waarde = koers.get("slotkoers") if isinstance(koers, dict) else None
    return Decimal(waarde) if isinstance(waarde, int | Decimal) else None


def jaarbasis(rij: Document, kasbasis: Json) -> Jaarbasis:
    waarden = _jaarwaarden(rij)
    basis = kasbasis.get(str(rij["jaar"])) if isinstance(kasbasis, dict) else None
    maatstaven = _jaarmaatstaven(Jaarwaarden(waarden), None, basis)
    cash = cast(Document, maatstaven["cash_fcf"])
    redenen = cast(list[str], cash.get("redenen", []))
    return Jaarbasis(
        waarden,
        cast(Decimal | None, cash.get("waarde")),
        "Gerealiseerde vrije kasstroom ontbreekt: " + "; ".join(redenen),
    )


# Tellers en noemers van de jaarmaatstaven, ongerond in de jaargegevens (design.md).
GRONDSLAGBEGRIPPEN = (
    "netto_omzet",
    "brutomarge",
    "bedrijfsresultaat_ifrs",
    "afschrijvingen_amortisatie",
    "nettowinst_gewone_aandeelhouders",
    "operationele_kasstroom",
    "capex_totaal",
    "aandelen_uitstaand",
    "bruto_schuld_totaal",
    "liquide_middelen",
    "eigen_vermogen",
)

# Mutatie = nieuw / vorig - 1 bij een positieve basis; marges en rendementen in procentpunt.
GROEIBEGRIPPEN = (
    "netto_omzet",
    "bedrijfsresultaat",
    "nettowinst",
    "wpa_jaareinde",
    "cash_fcf",
    "fcf_per_aandeel",
)
MARGEBEGRIPPEN = ("ebitmarge", "brutomarge", "roic", "kasconversie", "nettoschuld_ebitda")
VENSTERS = (3, 5, 7)


def _waarde(document: Json) -> Decimal | None:
    if not isinstance(document, dict) or document.get("status") != "bruikbaar":
        return None
    waarde = document.get("waarde")
    return Decimal(waarde) if isinstance(waarde, int | Decimal) else None


def mutatie(nieuw: Json, vorig: Json, *, verschil: bool) -> Document:
    """De verandering tegenover het direct voorafgaande boekjaar: een verhouding bij een
    positieve basis, de omslag van verlies naar winst in woorden, of een verschil."""
    a, b = _waarde(vorig), _waarde(nieuw)
    if a is None or b is None:
        return document_van(niet_van_toepassing("Waarde van dit of het vorige jaar ontbreekt."))
    if verschil:
        return {"waarde": b - a, "status": "bruikbaar", "redenen": [], "soort": "verschil"}
    if a <= NUL:
        reden = "Van verlies naar winst." if b > NUL else "Vorig jaar niet positief."
        return document_van(niet_van_toepassing(reden))
    return {"waarde": b / a - EEN, "status": "bruikbaar", "redenen": [], "soort": "groei"}


def gemiddelden(rijen: Sequence[Document]) -> Document:
    """Per kwaliteitsmaat en venster (laatste 3, 5 of 7 boekjaren) het rekenkundig gemiddelde
    van de bruikbare waarden en hun aantal; een ontbrekend jaar telt niet mee."""
    uitkomst: Document = {}
    for begrip in ("roic", "kasconversie", "nettoschuld_ebitda", "brutomarge"):
        per_venster: Document = {}
        for venster in VENSTERS:
            waarden = [w for r in rijen[-venster:] if (w := _waarde(r.get(begrip))) is not None]
            per_venster[str(venster)] = {
                "waarde": sum(waarden, NUL) / len(waarden) if waarden else None,
                "aantal": len(waarden),
            }
        uitkomst[begrip] = per_venster
    return uitkomst


def jaarcijfers(historie: Sequence[Document], kasbasis: Json) -> list[Document]:
    """Per afgesloten boekjaar (oudste eerst, hoogstens zeven) de bestaande maatstaven van de
    runhistorie, ROIC, winst per aandeel op jaareinde en brutomarge, met de mutatie tegenover
    het direct voorafgaande boekjaar."""
    rijen: list[Document] = []
    vorige: dict[str, Decimal] | None = None
    vorig_einde: date | None = None
    for rij in historie:
        waarden = _jaarwaarden(rij)
        begin = date.fromisoformat(str(rij["begin"]))
        direct = vorig_einde is not None and vorig_einde + timedelta(days=1) == begin
        jaar = str(rij["jaar"])
        kas = kasbasis.get(jaar) if isinstance(kasbasis, dict) else None
        maatstaven = _jaarmaatstaven(Jaarwaarden(waarden), vorige if direct else None, kas)
        omzet = waarden.get("netto_omzet")
        winst = waarden.get("nettowinst_gewone_aandeelhouders")
        rijen.append(
            {
                "jaar": jaar,
                "begin": rij["begin"],
                "einde": rij["einde"],
                "netto_omzet": document_van(_maat(omzet, "Netto-omzet ontbreekt.")),
                "bedrijfsresultaat": document_van(
                    _maat(waarden.get("bedrijfsresultaat_ifrs"), "EBIT ontbreekt.")
                ),
                "nettowinst": document_van(_maat(winst, "Nettowinst ontbreekt.")),
                # Winst per aandeel op jaareinde: geen gemiddelde verwaterde aantallen.
                "wpa_jaareinde": document_van(
                    _quotient(
                        winst,
                        waarden.get("aandelen_uitstaand"),
                        "Nettowinst of aandelen op jaareinde ontbreken.",
                        "Aandelen op jaareinde zijn niet positief.",
                    )
                ),
                "brutomarge": document_van(
                    _quotient(
                        waarden.get("brutomarge"),
                        omzet,
                        "Brutomarge of netto-omzet ontbreekt.",
                        "Netto-omzet is niet positief.",
                    )
                ),
                "roic": rendement_op_kapitaal(Jaarwaarden(waarden)),
                **maatstaven,
                # De ongeronde snapshotwaarden waarop de maatstaven van dit jaar rusten.
                "grondslag": {b: waarden[b] for b in GRONDSLAGBEGRIPPEN if b in waarden},
            }
        )
        vorig = rijen[-2] if direct and len(rijen) > 1 else {}
        rijen[-1]["mutatie"] = {
            begrip: mutatie(
                rijen[-1].get(begrip), vorig.get(begrip), verschil=begrip in MARGEBEGRIPPEN
            )
            for begrip in (*GROEIBEGRIPPEN, *MARGEBEGRIPPEN)
        }
        vorige = waarden
        vorig_einde = date.fromisoformat(str(rij["einde"]))
    return rijen[-REEKSJAREN:]


def jaarcyclus(historie: Sequence[Document]) -> Document:
    """De bestaande cyclusberekening over alle boekjaren van het snapshot."""
    reeks: list[tuple[str, Decimal | None, Decimal | None]] = []
    for rij in historie:
        waarden = _jaarwaarden(rij)
        reeks.append(
            (
                str(rij["jaar"]),
                waarden.get("netto_omzet"),
                waarden.get("bedrijfsresultaat_ifrs"),
            )
        )
    return cyclus(reeks)


@dataclass(frozen=True, slots=True)
class Dividendjaar:
    """Dividend per aandeel van één kalenderjaar en de laatste slotkoers van dat jaar, beide
    op de aandelenbasis van de laatste slotkoers en in de valuta van de notering."""

    jaar: int
    dividend: Decimal | None
    koers: Decimal | None


def waardering(  # noqa: PLR0913, PLR0917 — historie, kasbasis, koers en dividend expliciet
    historie: Sequence[Document],
    kasbasis: Json,
    slot: Decimal | None,
    actueel: Jaarbasis | None,
    dividend: Sequence[Dividendjaar],
    slot_reden: str | None = None,
    dividendjaar: int | None = None,
) -> Document:
    """Per maat de band over de laatste vijf boekjaren (jaareindekoers) en de waarde bij de
    laatste slotkoers op `actueel`. Dividendrendement per kalenderjaar op ex-datum; bij het
    slot alleen over `dividendjaar`, het laatste volledige kalenderjaar vóór het slot, en de
    band alleen over volledige jaren tot en met dat jaar. Een ontbrekend jaar is geen nul en
    geen eerder jaar."""
    reeksen: dict[str, list[tuple[str, Decimal]]] = {maat: [] for maat in MATEN}
    for rij in list(historie)[-BANDJAREN:]:
        maten = multiples_op_koers(_slotkoers(rij), jaarbasis(rij, kasbasis))
        for maat, uitkomst in maten.items():
            if uitkomst.status == "bruikbaar" and uitkomst.waarde is not None:
                reeksen[maat].append((str(rij["jaar"]), uitkomst.waarde))
    bij_slot: dict[str, Maat] = (
        multiples_op_koers(slot, actueel)
        if actueel is not None and slot_reden is None
        else dict.fromkeys(MATEN[:4], niet_van_toepassing(slot_reden or "Geen boekjaar."))
    )
    with localcontext(Context(prec=34)):
        volledig = [d for d in dividend if dividendjaar is not None and d.jaar <= dividendjaar]
        for item in volledig[-BANDJAREN:]:
            if item.dividend is not None and item.koers is not None and item.koers > NUL:
                reeksen["dividendrendement"].append((str(item.jaar), item.dividend / item.koers))
        laatste = next((d for d in volledig if d.jaar == dividendjaar), None)
        grond = _grondslag(slot, actueel) if actueel is not None and slot_reden is None else {}
        grond["dividendrendement"] = {
            "teller": None if laatste is None else laatste.dividend,
            "noemer": slot,
            "jaar": dividendjaar,
        }
        bij_slot["dividendrendement"] = _quotient(
            None if laatste is None else laatste.dividend,
            slot,
            "Geen slotkoers."
            if dividendjaar is None
            else f"Geen bekend dividend over kalenderjaar {dividendjaar}.",
            "Slotkoers is niet positief.",
        )
    return {
        maat: {
            "band": waarderingsband(reeksen[maat]),
            "bij_slot": document_van(bij_slot[maat]),
            "grondslag": grond.get(maat),
        }
        for maat in MATEN
    }


def _grondslag(koers: Decimal | None, actueel: Jaarbasis) -> dict[str, Document]:
    """Teller en noemer van elke maat bij het slot, zoals `multiples_op_koers` ze deelt."""
    w = actueel.waarden
    aandelen = w.get("aandelen_uitstaand")
    ebit, afschrijvingen = w.get("bedrijfsresultaat_ifrs"), w.get("afschrijvingen_amortisatie")
    with localcontext(Context(prec=34)):
        beurswaarde = koers * aandelen if koers is not None and aandelen is not None else None
        ev = ondernemingswaarde(koers, w).waarde
        ebitda = ebit + afschrijvingen if ebit is not None and afschrijvingen is not None else None
    beurs: Document = {"waarde": beurswaarde, "koers": koers, "aandelen": aandelen}
    return {
        "kw": {"teller": beurs, "noemer": w.get("nettowinst_gewone_aandeelhouders")},
        "ev_ebit": {"teller": ev, "noemer": ebit},
        "ev_ebitda": {"teller": ev, "noemer": ebitda},
        "fcf_rendement": {"teller": actueel.fcf, "noemer": beurs},
    }


@dataclass(frozen=True, slots=True)
class Splitsing:
    ex_datum: date
    teller: Decimal | None
    noemer: Decimal | None


@dataclass(frozen=True, slots=True)
class Splitsingen:
    """De geleverde splitsingen van een notering, bewezen tot en met `bekend_tot`; None als er
    geen splitsingslevering is."""

    bekend_tot: date | None
    items: tuple[Splitsing, ...] = ()


def splitsingsfactor(splitsingen: Splitsingen, van: date, tot: date) -> Decimal | None:
    """De factor die een koers van `van` op de aandelenbasis van `tot` zet (noemer / teller
    van elke splitsing na `van` tot en met `tot`); None als dat venster niet door een
    splitsingslevering gedekt is of een splitsing erin geen bewezen verhouding heeft."""
    if van >= tot:
        return EEN
    if splitsingen.bekend_tot is None or tot > splitsingen.bekend_tot:
        return None
    factor = EEN
    for splitsing in splitsingen.items:
        if not van < splitsing.ex_datum <= tot:
            continue
        if not splitsing.teller or not splitsing.noemer:
            return None
        factor = factor * splitsing.noemer / splitsing.teller
    return factor


def grenssignaal(  # noqa: PLR0913 — slot, analyse en splitsingen blijven expliciet
    *,
    slot: Decimal,
    slotdatum: date,
    slotvaluta: str,
    koersdatum: date,
    valuta: str | None,
    p0: Decimal,
    koopgrens: Maat,
    houdprijs: Maat,
    houdgrens_actief: bool,
    splitsingen: Splitsingen,
) -> Document:
    """De laatste slotkoers tegenover de grenzen van één analyse, op dezelfde notering, valuta
    en aandelenbasis. Een passage vraagt een vergelijkbare analysekoers aan de andere kant
    van de grens; een slot precies op de houdprijs is geen overschrijding."""
    if valuta is not None and valuta != slotvaluta:
        return {
            "vergelijkbaar": False,
            "reden": f"Slot in {slotvaluta}, analyse in {valuta}: omrekening ontbreekt.",
        }
    factor = splitsingsfactor(splitsingen, koersdatum, slotdatum)
    if factor is None:
        return {
            "vergelijkbaar": False,
            "reden": "Aandelenbasis tussen analyse en slot onbewezen: splitsingslevering "
            "ontbreekt of een splitsing heeft geen verhouding.",
        }

    def basis(maat: Maat) -> Maat:
        return Maat(
            maat.waarde * factor if maat.waarde is not None else None, maat.status, maat.redenen
        )

    with localcontext(Context(prec=34)):
        p0_nu = p0 * factor
        koop = basis(koopgrens)
        houd = (
            basis(houdprijs)
            if houdgrens_actief
            else niet_van_toepassing("Houdgrens uitgeschakeld.")
        )
        positie: str | None = None
        passage = False
        if koop.status == "bruikbaar" and koop.waarde is not None and slot <= koop.waarde:
            positie = "op_of_onder_koopgrens"
            passage = p0_nu > koop.waarde
        elif houd.status == "bruikbaar" and houd.waarde is not None and slot > houd.waarde:
            positie = "boven_houdprijs"
            passage = p0_nu <= houd.waarde
        return {
            "vergelijkbaar": True,
            "factor": factor,
            "p0": p0_nu,
            "koopgrens": document_van(koop),
            "houdprijs": document_van(houd),
            "afstand_koopgrens": document_van(grensafstand(koop, slot)),
            "afstand_houdprijs": document_van(grensafstand(houd, slot)),
            "positie": positie,
            "passage": passage,
        }


def op_basis_van(  # noqa: PLR0913 — twee analyses en splitsingen blijven expliciet
    *,
    p0: Decimal,
    koopgrens: Maat,
    van: date,
    tot: date,
    valuta_van: str | None,
    valuta_tot: str | None,
    splitsingen: Splitsingen,
) -> Document:
    """P0 en koopgrens van een eerdere analyse (koersdatum `van`) op de aandelenbasis en in de
    valuta van een latere (koersdatum `tot`), zodat beide op dezelfde basis te vergelijken zijn;
    niet vergelijkbaar bij een andere valuta of een splitsing zonder bewezen verhouding."""
    if valuta_van != valuta_tot:
        return {
            "vergelijkbaar": False,
            "reden": f"Vorige analyse in {valuta_van or 'onbekende valuta'}, "
            f"deze in {valuta_tot or 'onbekende valuta'}: omrekening ontbreekt.",
        }
    factor = splitsingsfactor(splitsingen, van, tot)
    if factor is None:
        return {
            "vergelijkbaar": False,
            "reden": "Aandelenbasis tussen beide analyses onbewezen: splitsingslevering "
            "ontbreekt of een splitsing heeft geen verhouding.",
        }
    with localcontext(Context(prec=34)):
        koop = Maat(
            koopgrens.waarde * factor if koopgrens.waarde is not None else None,
            koopgrens.status,
            koopgrens.redenen,
        )
        return {
            "vergelijkbaar": True,
            "factor": factor,
            "p0": p0 * factor,
            "koopgrens": document_van(koop),
        }


def ingeprijsde_groei(scenario: Json, n: int, vereist: Json) -> Document:
    """De eigen omzetgroei per jaar van Basis over dezelfde N jaar als de omgekeerde toets
    (samengestelde groei uit opening- en eindomzet) naast de groei die de koers vraagt; het
    verschil in procentpunt alleen als beide bruikbaar zijn."""
    jaren = scenario.get("jaren") if isinstance(scenario, dict) else None
    begin = eind = None
    if isinstance(jaren, list) and len(jaren) >= n >= 1:
        eerste, laatste = jaren[0], jaren[n - 1]
        if isinstance(eerste, dict) and isinstance(laatste, dict):
            begin = _waarde({"status": "bruikbaar", "waarde": _veld(eerste, "begin", "omzet")})
            eind = _waarde({"status": "bruikbaar", "waarde": _veld(laatste, "eind", "omzet")})
    with localcontext(Context(prec=34)):
        eigen = (
            Maat((eind / begin) ** (EEN / n) - EEN, "bruikbaar", ())
            if begin is not None and eind is not None and begin > NUL and eind > NUL
            else niet_van_toepassing("Omzet van Basis aan begin of eind ontbreekt.")
        )
        prijs = _waarde(vereist)
        return {
            "jaren": n,
            "eigen": document_van(eigen),
            "vereist": vereist,
            "verschil": eigen.waarde - prijs
            if eigen.waarde is not None and prijs is not None
            else None,
        }


def _veld(document: Document, *pad: str) -> Json:
    waarde: Json = document
    for veld in pad:
        waarde = waarde.get(veld) if isinstance(waarde, dict) else None
    return waarde


KOERSPERIODEN = (1, 3, 5, 10)


def koersreeks(
    ruwe_koersen: Sequence[tuple[date, Decimal]], splitsingen: Splitsingen
) -> tuple[list[tuple[date, Decimal]], tuple[date, ...]]:
    """Loop terug vanaf de laatste gedekte koers. Vóór een onbewezen overgang
    wordt de vorige handelsdag de einddag van een eigen reeks."""
    dekking = splitsingen.bekend_tot
    if not ruwe_koersen or dekking is None:
        return [], ()
    breuken = tuple(
        sorted(
            {
                s.ex_datum
                for s in splitsingen.items
                if ruwe_koersen[0][0] < s.ex_datum <= min(dekking, ruwe_koersen[-1][0])
                and (not s.teller or not s.noemer)
            }
        )
    )
    reeks: list[tuple[date, Decimal]] = []
    einde = None
    for dag, koers in reversed(ruwe_koersen):
        if dag > dekking:
            continue
        factor = splitsingsfactor(splitsingen, dag, einde) if einde else None
        if factor is None:
            einde = dag
            factor = EEN
        reeks.append((dag, koers * factor))
    reeks.reverse()
    return reeks, breuken


def _kalendergrens(dag: date, jaren: int) -> date:
    jaar = dag.year - jaren
    return date(jaar, dag.month, min(dag.day, monthrange(jaar, dag.month)[1]))


def koersverandering(
    slotkoersen: Sequence[tuple[date, Decimal]],
    slotdatum: date | None = None,
    breuken: tuple[date, ...] = (),
) -> Document:
    """Het venster eindigt bij het actuele slot, ook bij achterlopende dekking.
    Alleen een venster op één bewezen aandelenbasis krijgt een verandering."""
    if not slotkoersen:
        return {}
    einddag, laatste = slotkoersen[-1]
    laatste_dag = slotdatum or einddag

    def verandering(dag: date, eerste: Decimal, volledig: bool) -> Document:
        if einddag != laatste_dag or (breuken and dag < breuken[-1]):
            return {"van": dag.isoformat()}
        with localcontext(Context(prec=34)):
            maat = (
                Maat(laatste / eerste - EEN, "bruikbaar", ())
                if eerste > NUL
                else niet_van_toepassing("Eerste slotkoers is niet positief.")
            )
        return {**document_van(maat), "van": dag.isoformat(), "volledig": volledig}

    uitkomst: Document = {}
    grenzen = {
        jaren: laatste_dag - timedelta(days=round(365.25 * jaren))
        for jaren in KOERSPERIODEN
        if jaren != 10
    }
    grenzen[10] = _kalendergrens(laatste_dag, 10)
    langste_van = laatste_dag
    for jaren, grens in grenzen.items():
        start = next(((d, k) for d, k in slotkoersen if d >= grens), None)
        # Bij achterlopende dekking telt alleen het bereik van de getekende koersen.
        if jaren == 10 and (
            start is None or start[0] >= min(grenzen[5], _kalendergrens(einddag, 5))
        ):
            continue
        langste_van = start[0] if start else grens
        if start is None:
            uitkomst[str(jaren)] = {"van": grens.isoformat()}
            continue
        dag, eerste = start
        volledig = dag == grens if jaren == 10 else (einddag - dag).days >= jaren * 365.25 - 7
        uitkomst[str(jaren)] = verandering(dag, eerste, volledig)

    oudste, koers = slotkoersen[0]
    if oudste < langste_van:
        uitkomst["alles"] = verandering(oudste, koers, volledig=False)
    return uitkomst
