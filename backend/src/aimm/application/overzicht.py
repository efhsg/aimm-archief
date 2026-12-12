"""Overzicht van het dossier: actuele feiten uit het nieuwste toegelaten snapshot en de lokale
koersen, en de grenzen van elke analyse op de aandelenbasis van de laatste slotkoers.

Alleen lezen: geen import, webrequest, LLM of run; de berekeningen komen uit
`aimm.analytics.overzicht`."""

from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from aimm.analytics import overzicht as reken
from aimm.analytics.contracts import Maat
from aimm.analytics.rapportinvoer import kasbasis
from aimm.analytics.run_contracts import Run
from aimm.application.analysis_read import (
    AnalyseDocument,
    _getal,
    _koopgrens,
    _object,
    _valuta,
    analysenummers,
)
from aimm.application.use_cases import Dossier, OpenDossier, slotkoersweigering, snapshot_invoer
from aimm.evidence.contracts import MarketSummary, Snapshot, SplitDelivery
from aimm.securities.contracts import Listing, Security


@dataclass(frozen=True, slots=True)
class Slot:
    notering_id: UUID
    datum: date
    koers: Decimal
    valuta: str


@dataclass(frozen=True, slots=True)
class Slotkoers:
    datum: date
    koers: Decimal


@dataclass(frozen=True, slots=True)
class OverzichtSnapshot:
    id: UUID
    peildatum: date
    vastgelegd: datetime
    valuta: str | None


@dataclass(frozen=True, slots=True)
class Analysepunt:
    """Eén analyse met koers en grenzen op de aandelenbasis van de laatste slotkoers;
    `signaal` vergelijkt die slotkoers met haar grenzen."""

    id: UUID
    nummer: int
    tijdstip: datetime
    koersdatum: date
    valuta: str | None
    signaal: AnalyseDocument
    # Eigen omzetgroei van Basis en de groei die de koers vraagt, over dezelfde N jaar.
    groei: AnalyseDocument
    # P0 en koopgrens van de voorgaande analyse op de aandelenbasis en valuta van deze; None
    # bij de eerste analyse.
    vorige: AnalyseDocument | None = None


@dataclass(frozen=True, slots=True)
class Overzicht:
    slot: Slot | None
    # Slotkoersen op de aandelenbasis van de laatste, oplopend; per periode de verandering.
    koersen: tuple[Slotkoers, ...]
    koersverandering: AnalyseDocument
    snapshot: OverzichtSnapshot | None
    # Per afgesloten boekjaar, oudste eerst, hoogstens zeven: begrippen en maatstaven.
    jaren: tuple[AnalyseDocument, ...]
    cyclus: AnalyseDocument | None
    # Per kwaliteitsmaat en venster (3, 5, 7 jaar): gemiddelde en aantal geldige jaren.
    gemiddelden: AnalyseDocument | None
    # Per maat: band over de laatste vijf boekjaren en de waarde bij de laatste slotkoers.
    waardering: AnalyseDocument | None
    # De periode van de winst en de datum van de aandelenstand bij de laatste slotkoers.
    waarderingsbasis: AnalyseDocument | None
    analyses: tuple[Analysepunt, ...]
    # Waarom de koersreeks ontbreekt terwijl er een slot is: een onbewezen aandelenbasis.
    koersen_reden: str | None = None


def _koersnotering(security: Security) -> Listing | None:
    """De notering met precies één geldige EODHD-identifier, zoals Bedrijfsdata."""
    today = date.today()
    found = [
        listing
        for listing in security.listings
        for item in listing.provider_identifiers
        if item.provider == "eodhd"
        and item.valid_from <= today
        and (item.valid_until is None or today <= item.valid_until)
    ]
    return found[0] if len(found) == 1 else None


def _splitsingen(levering: SplitDelivery | None) -> reken.Splitsingen:
    if levering is None:
        return reken.Splitsingen(None)
    return reken.Splitsingen(
        levering.known_until,
        tuple(reken.Splitsing(a.ex_date, a.numerator, a.denominator) for a in levering.actions),
    )


def _dividendjaren(markt: MarketSummary, valuta: str) -> list[reken.Dividendjaar]:
    """Dividend per kalenderjaar en de laatste slotkoers van dat jaar, beide al op de
    aandelenbasis van de laatste slotkoers; alleen in de valuta van de notering."""
    jaren: list[reken.Dividendjaar] = []
    for rij in markt.dividends.years:
        if rij.currency != valuta:
            continue
        slot = [c.close for c in markt.prices.closes if c.trade_date.year == rij.year]
        jaren.append(reken.Dividendjaar(rij.year, rij.amount, slot[-1] if slot else None))
    return jaren


def _peildatumaandelen(snapshot: Snapshot) -> tuple[Decimal, date] | None:
    waarde = next(
        (
            v
            for v in snapshot.values
            if v.concept == "aandelen_uitstaand" and v.on_date == snapshot.reference_date
        ),
        None,
    )
    if waarde is None or snapshot.p0_shares_reason is not None:
        return None
    return waarde.value, snapshot.reference_date


def _feiten(
    dossier: Dossier,
    security: Security,
    slot: Slot | None,
    markt: MarketSummary | None,
    splitsingen: reken.Splitsingen,
) -> tuple[
    OverzichtSnapshot | None,
    list[AnalyseDocument],
    AnalyseDocument | None,
    AnalyseDocument | None,
    AnalyseDocument | None,
]:
    snapshots = sorted(
        (
            s
            for s in dossier.evidence.snapshots(security.company_id)
            if slotkoersweigering(dossier, security, s) is None
        ),
        key=lambda s: s.recorded_at,
        reverse=True,
    )
    if not snapshots:
        return None, [], None, None, None
    snapshot = snapshots[0]
    invoer = snapshot_invoer(dossier, snapshot)
    historie = invoer.historie
    basis = kasbasis(invoer)
    valuta = snapshot.currency.calculation.currency if snapshot.currency else None
    info = OverzichtSnapshot(snapshot.id, snapshot.reference_date, snapshot.recorded_at, valuta)
    actueel: reken.Jaarbasis | None = None
    reden: str | None = None
    basisdoc: AnalyseDocument | None = None
    if historie:
        laatste = historie[-1]
        actueel = reken.jaarbasis(laatste, basis)
        aandelen = _peildatumaandelen(snapshot)
        stand = aandelen[1] if aandelen else date.fromisoformat(str(laatste["einde"]))
        waarden = dict(actueel.waarden)
        # EV/EBIT en EV/EBITDA op TTM zodra de aansluitende kwartalen bewezen zijn, met de
        # kwartaalbalans; K/W en FCF blijven op het boekjaar (design.md, Rekenbasis).
        ttm = reken.ttm_grondslag(invoer)
        if ttm is not None:
            waarden.update(ttm[0])
        if aandelen is not None:
            waarden["aandelen_uitstaand"] = aandelen[0]
        if slot is None:
            reden = "Geen lokale slotkoers."
        elif valuta is not None and slot.valuta != valuta:
            reden = f"Slot in {slot.valuta}, cijfers in {valuta}: omrekening ontbreekt."
        else:
            factor = reken.splitsingsfactor(splitsingen, stand, slot.datum)
            if factor is None:
                reden = "Splitsing na de aandelenstand zonder bewezen verhouding."
            elif "aandelen_uitstaand" in waarden:
                waarden["aandelen_uitstaand"] = waarden["aandelen_uitstaand"] / factor
        actueel = reken.Jaarbasis(waarden, actueel.fcf, actueel.fcf_reden)
        basisdoc = {
            "periode": str(laatste["jaar"]),
            "ev_periode": ttm[1] if ttm else {"kind": "boekjaar", "label": str(laatste["jaar"])},
            "aandelen_datum": stand.isoformat(),
        }
    dividend = _dividendjaren(markt, slot.valuta) if markt and slot else []
    waardering = reken.waardering(
        historie,
        basis,
        slot.koers if slot else None,
        actueel,
        dividend,
        reden,
        slot.datum.year - 1 if slot else None,
    )
    return (
        info,
        reken.jaarcijfers(historie, basis),
        reken.jaarcyclus(historie) if historie else None,
        waardering,
        basisdoc,
    )


def _koersdatum(run: Run) -> date:
    dag = _object(_object(run.opgeloste_invoer["waarden"])["peildatum"])
    return date(*(int(_getal(dag[veld])) for veld in ("jaar", "maand", "dag")))


def _vorige(run: Run, vorige: Run, splitsingen: reken.Splitsingen) -> AnalyseDocument:
    return reken.op_basis_van(
        p0=_getal(_object(vorige.opgeloste_invoer["waarden"])["p0"]),
        koopgrens=_maat(_koopgrens(_object(vorige.uitvoer["gewogen"])["koopgrens"])),
        van=_koersdatum(vorige),
        tot=_koersdatum(run),
        valuta_van=_valuta(vorige),
        valuta_tot=_valuta(run),
        splitsingen=splitsingen,
    )


def _analysepunten(
    runs: tuple[Run, ...], slot: Slot | None, splitsingen: reken.Splitsingen
) -> tuple[Analysepunt, ...]:
    """Per analyse het punt; `vorige` vergelijkt met de analyse met het voorgaande nummer."""
    nummers = analysenummers(runs)
    op_nummer = sorted(runs, key=lambda run: nummers[run.id])
    return tuple(
        replace(
            _analysepunt(run, nummers[run.id], slot, splitsingen),
            vorige=_vorige(run, op_nummer[i - 1], splitsingen) if i else None,
        )
        for i, run in enumerate(op_nummer)
    )


def _analysepunt(
    run: Run, nummer: int, slot: Slot | None, splitsingen: reken.Splitsingen
) -> Analysepunt:
    waarden = _object(run.opgeloste_invoer["waarden"])
    koersdatum = _koersdatum(run)
    valuta = _valuta(run)
    signaal: AnalyseDocument = {"vergelijkbaar": False, "reden": "Geen lokale slotkoers."}
    if slot is not None:
        koop = _koopgrens(_object(run.uitvoer["gewogen"])["koopgrens"])
        houd = run.uitvoer.get("houdprijs")
        houd_doc: AnalyseDocument = (
            _object(houd) if isinstance(houd, dict) else {"status": "niet in deze versie"}
        )
        signaal = reken.grenssignaal(
            slot=slot.koers,
            slotdatum=slot.datum,
            slotvaluta=slot.valuta,
            koersdatum=koersdatum,
            valuta=valuta,
            p0=_getal(waarden["p0"]),
            koopgrens=_maat(koop),
            houdprijs=_maat(houd_doc),
            houdgrens_actief=waarden.get("houdgrens") is not None,
            splitsingen=splitsingen,
        )
    scenarios = run.uitvoer.get("scenarios")
    basis = next(
        (
            s
            for s in (scenarios if isinstance(scenarios, list) else [])
            if isinstance(s, dict) and s.get("rol") == "basis"
        ),
        None,
    )
    toets = run.uitvoer.get("omgekeerde_toets")
    groei = reken.ingeprijsde_groei(
        basis,
        int(_getal(waarden["n"])),
        toets.get("omzetgroei") if isinstance(toets, dict) else None,
    )
    return Analysepunt(run.id, nummer, run.tijdstip, koersdatum, valuta, signaal, groei)


def _maat(document: AnalyseDocument) -> Maat:
    waarde = document.get("waarde")
    redenen = document.get("redenen")
    return Maat(
        Decimal(waarde) if isinstance(waarde, int | Decimal) else None,
        str(document.get("status")),  # type: ignore[arg-type]
        tuple(str(r) for r in redenen) if isinstance(redenen, list) else (),
    )


def overzicht(open_dossier: OpenDossier, security_id: UUID, now: datetime) -> Overzicht:
    with open_dossier() as dossier:
        security = dossier.securities.get_security(security_id)
        notering = _koersnotering(security)
        markt = dossier.evidence.market_summary(notering.id, now) if notering else None
        splitsingen = _splitsingen(dossier.evidence.splits(notering.id) if notering else None)
        laatste = markt.prices.last if markt else None
        slot = (
            Slot(notering.id, laatste.trade_date, laatste.close, laatste.currency)
            if notering and laatste
            else None
        )
        info, jaren, cyclus, waardering, basis = _feiten(
            dossier, security, slot, markt, splitsingen
        )
        runs = tuple(dossier.analytics.voor_effect(security_id))
        koersen = (
            tuple(Slotkoers(c.trade_date, c.close) for c in markt.prices.closes) if markt else ()
        )
        # De reeks staat op de basis van het slot; zonder bewezen splitsingen over haar hele
        # looptijd geen doorlopende lijn en geen verandering (design.md, Koers).
        koersen_reden = None
        if (
            koersen
            and reken.splitsingsfactor(splitsingen, koersen[0].datum, koersen[-1].datum) is None
        ):
            koersen = ()
            koersen_reden = (
                "Koersreeks niet getoond: de aandelenbasis is onbewezen omdat de "
                "splitsingslevering ontbreekt, ouder is dan de koersen of een splitsing "
                "geen verhouding heeft."
            )
        return Overzicht(
            slot,
            koersen,
            reken.koersverandering([(k.datum, k.koers) for k in koersen]),
            info,
            tuple(jaren),
            cyclus,
            reken.gemiddelden(jaren) if jaren else None,
            waardering,
            basis,
            _analysepunten(runs, slot, splitsingen),
            koersen_reden,
        )
