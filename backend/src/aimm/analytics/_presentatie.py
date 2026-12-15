"""Financiële afleidingen die scherm en rapport met de run delen."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from uuid import UUID

from aimm.analytics._aannames_beeld import aannames_in_beeld
from aimm.analytics._snapshot import WISSELKOERS_ONTBREEKT, koers_omgerekend
from aimm.analytics._uitkomsten import _scenarios, kans_onder_eis, variant_effect
from aimm.analytics.decision import koersdrempel
from aimm.analytics.run_contracts import Document, Json, Presentatie, Run
from aimm.evidence.api import blocking_split, close_extremes
from aimm.evidence.contracts import (
    CloseRange,
    FiscalPeriod,
    PriceObservation,
    Snapshot,
    SnapshotValue,
)
from aimm.normalization.api import due_in_window, periods_until


def _object(waarde: Json, pad: str) -> Document:
    if not isinstance(waarde, dict):
        raise ValueError(f"{pad} ontbreekt in de run")
    return waarde


def _lijst(waarde: Json, pad: str) -> list[Json]:
    if not isinstance(waarde, list):
        raise ValueError(f"{pad} ontbreekt in de run")
    return waarde


def _decimaal(waarde: Json) -> Decimal | None:
    """Een opgeslagen getal op zijn opgeslagen precisie; None blijft None."""
    if waarde is None:
        return None
    if isinstance(waarde, bool) or not isinstance(waarde, int | Decimal | str):
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}")
    try:
        decimaal = Decimal(waarde)
    except InvalidOperation:
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}") from None
    if not decimaal.is_finite():
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}")
    return decimaal


def _koersdatum(waarden: Document) -> date:
    dag = _object(waarden.get("peildatum"), "peildatum")
    delen = [dag.get(veld) for veld in ("jaar", "maand", "dag")]
    if any(deel is None for deel in delen):
        raise ValueError("peildatum (jaar, maand, dag) ontbreekt in de run")
    try:
        # Toets op de opgeslagen precisie dat elk deel een geheel getal is: een float rondt
        # 20.0000000000000001 af tot 20 en int() kapt een fractie af.
        getallen = [_decimaal(deel) for deel in delen]
        if not all(g is not None and g == g.to_integral_value() for g in getallen):
            raise ValueError
        return date(*(int(g) for g in getallen if g is not None))
    except ValueError:
        raise ValueError(f"peildatum in de run is geen geldige datum: {dag}") from None


def _volgprijzen(gewogen: Document, waarden: Document, houdmaat: Json) -> dict[str, Decimal]:
    p0 = _decimaal(waarden.get("p0"))
    q = _decimaal(waarden.get("q"))
    houdgrens = _decimaal(_object(houdmaat, "houdgrens").get("waarde"))
    verkoop = _decimaal(_object(gewogen.get("verkoop"), "gewogen.verkoop").get("waarde"))
    dividenden = tuple(
        _decimaal(d) for d in _lijst(gewogen.get("dividenden"), "gewogen.dividenden")
    )
    if p0 is None or q is None or houdgrens is None or verkoop is None or None in dividenden:
        raise ValueError("De koers, normen of gewogen kasstromen voor de volgdrempels ontbreken")
    decimalen = max(2, len(format(p0, "f").partition(".")[2].rstrip("0")))
    kasstromen = tuple(d for d in dividenden if d is not None)
    return {
        "koopgrens": koersdrempel(kasstromen, verkoop, q, decimalen),
        "houdprijs": koersdrempel(kasstromen, verkoop, houdgrens, decimalen),
    }


def p0_waarde(run: Run, snapshot: Snapshot) -> SnapshotValue | None:
    """De snapshotwaarde waarnaar de vastgelegde herkomst van P0 verwijst (ook bij een latere
    snapshotpeildatum); None bij analistinvoer. ValueError bij een verwijzing buiten het
    runsnapshot."""
    herkomst = _object(run.opgeloste_invoer.get("herkomst"), "herkomst")
    bron = _object(herkomst.get("p0", {}), "herkomst.p0")
    verwijzing = bron.get("verwijzing")
    if verwijzing is None:
        return None
    verwezen = _object(verwijzing, "herkomst.p0.verwijzing")
    periode = verwezen.get("periode")
    label = periode.get("label") if isinstance(periode, dict) else periode
    for waarde in snapshot.values:
        if waarde.concept == verwezen.get("snapshot") and (
            str(waarde.on_date) == verwezen.get("datum")
            if "datum" in verwezen
            else waarde.period is not None and waarde.period.label == label
        ):
            return waarde
    raise ValueError(f"herkomst.p0 verwijst naar {verwezen} buiten het runsnapshot")


def koersvenster(run: Run) -> tuple[date, date]:
    """Het venster van het koersbereik: de 12 maanden tot en met de koersdatum van de run
    (de begindag zelf valt erbuiten)."""
    eind = _koersdatum(_object(run.opgeloste_invoer.get("waarden"), "waarden"))
    jaar = eind.year - 1
    # 29 februari: een jaar eerder bestaat de dag niet; 28 februari is dan de begindag.
    return date(jaar, eind.month, min(eind.day, 28 if eind.month == 2 else eind.day)), eind


def bericht(run: Run, kalender: tuple[FiscalPeriod, ...]) -> tuple[date, str] | None:
    if run.presentatie is not None:
        return run.presentatie.bericht
    koersdatum = koersvenster(run)[1]
    if kalender:
        # Point-in-time: een bericht over een periode tot en met de opening kent de analyse al.
        opening = run.opgeloste_invoer.get("openingsdatum")
        open_dag = opening.get("datum") if isinstance(opening, dict) else None
        geopend = date.fromisoformat(open_dag) if isinstance(open_dag, str) else date.min
        kandidaten = []
        for periode in periods_until(kalender, koersdatum + timedelta(days=366)):
            publicatiegrens = periode.end + timedelta(
                days=60 if periode.kind == "kwartaal" else 120
            )
            if (
                periode.end > geopend
                and publicatiegrens > koersdatum
                and due_in_window(periode, publicatiegrens)
            ):
                kandidaten.append((publicatiegrens, periode.kind != "kwartaal", periode.label))
        if kandidaten:
            dag, _, label = min(kandidaten)
            return dag, label
    return None


def volgprijzen(run: Run) -> dict[str, Decimal]:
    if run.presentatie is not None:
        return run.presentatie.volgprijzen
    return _volgprijzen(
        _object(run.uitvoer.get("gewogen"), "gewogen"),
        _object(run.opgeloste_invoer.get("waarden"), "waarden"),
        run.uitvoer.get("houdgrens"),
    )


def dagkoers(snapshot: Snapshot, prijs: PriceObservation, redenen: list[str]) -> Decimal | None:
    if prijs.close is None:
        return None
    gevonden = koers_omgerekend(snapshot, prijs.close, prijs.currency, prijs.trade_date)
    if gevonden is None:
        return prijs.close
    if gevonden[0].waarde is None:
        redenen.append(gevonden[0].reden or WISSELKOERS_ONTBREEKT)
    return gevonden[0].waarde


def koersbereik(run: Run, snapshot: Snapshot) -> tuple[CloseRange | None, str | None]:
    context = snapshot.analysis
    if context is None or context.security_id != run.effect_id or not context.prices:
        return None, None
    waarde = p0_waarde(run, snapshot)
    if waarde is None or waarde.concept != "slotkoers" or len(waarde.sources) != 1:
        return None, None
    bron = waarde.sources[0]
    begin, eind = koersvenster(run)
    if bron.source != "eodhd" or bron.on_date != eind or waarde.on_date != snapshot.reference_date:
        return None, None
    if split := blocking_split(begin, eind, context.splits):
        return None, f"Splitsing van {split.ex_date} in het koersvenster."
    redenen: list[str] = []
    punten = close_extremes(
        context.prices, begin, eind, lambda prijs: dagkoers(snapshot, prijs, redenen)
    )
    if punten is None:
        return None, redenen[0] if redenen else None
    return CloseRange(UUID(bron.origin), context.listing_id, *punten), None


@dataclass(frozen=True, slots=True)
class ScenarioKans:
    rol: str
    gewicht: Decimal | None
    irr: Document


def volggrenzen(
    run: Run, zone: str | None, prijzen: dict[str, Decimal]
) -> tuple[tuple[str, str, str], ...]:
    if run.presentatie is not None:
        return run.presentatie.grenzen
    koop = ("koopgrens", "op of onder", "KOPEN")
    houd = ("houdprijs", "boven", "VERKOPEN")
    if zone is None:
        return koop, houd
    koopprijs, houdprijs = prijzen["koopgrens"], prijzen["houdprijs"]
    gelijk = koopprijs == houdprijs
    if zone == "HOUDEN":
        return (koop, houd) if koopprijs > 0 else (houd,)
    if zone == "VERKOPEN":
        if houdprijs == 0:
            return ()
        return (("houdprijs", "op of onder", "KOPEN" if gelijk else "HOUDEN"),)
    return (("koopgrens", "boven", "VERKOPEN" if gelijk else "HOUDEN"),)


def dichtstbij(run: Run) -> tuple[str, ...]:
    if run.presentatie is not None:
        return run.presentatie.dichtstbij
    afstanden = run.uitvoer.get("grensafstanden")
    if not isinstance(afstanden, dict):
        return ()
    gewogen = _object(run.uitvoer["gewogen"], "gewogen")
    bruikbaar = {}
    for veld, grens in (
        ("koopgrens", gewogen.get("koopgrens")),
        ("houdprijs", run.uitvoer.get("houdprijs")),
    ):
        afstand = afstanden.get(veld)
        if all(
            isinstance(m, dict) and m.get("status") == "bruikbaar" and m.get("waarde") is not None
            for m in (grens, afstand)
        ):
            getal = _decimaal(_object(afstand, veld)["waarde"])
            if getal is not None:
                bruikbaar[veld] = getal.copy_abs()
    kleinste = min(bruikbaar.values(), default=None)
    return tuple(k for k, v in bruikbaar.items() if v == kleinste)


def presentatie(run: Run, snapshot: Snapshot, ouder: Run | None = None) -> Presentatie:
    zone = _object(run.uitvoer["modelzone"], "modelzone")
    label = zone.get("waarde")
    keuze = label if isinstance(label, str) else None
    prijzen = volgprijzen(run) if keuze else {}
    paden = {
        pad
        for pad, info in _object(run.opgeloste_invoer["herkomst"], "herkomst").items()
        if pad.startswith("scenarios[")
        and isinstance(info, dict)
        and info.get("bron") == "basislijn"
    }
    bereik, reden = koersbereik(run, snapshot)
    scenarios = tuple(
        ScenarioKans(
            str(s["rol"]),
            _decimaal(s.get("gewicht")),
            _object(_object(s["horizonrendement"], "horizonrendement")["irr"], "irr"),
        )
        for s in _scenarios(run)
    )
    q = _decimaal(_object(run.opgeloste_invoer["waarden"], "waarden")["q"])
    if q is None:
        raise ValueError("q ontbreekt")
    return Presentatie(
        prijzen,
        bericht(run, snapshot.calendar or ()),
        bereik,
        reden,
        kans_onder_eis(scenarios, q),
        aannames_in_beeld(run, snapshot, paden),
        volggrenzen(run, keuze, prijzen),
        dichtstbij(run) if keuze is None else (),
        variant_effect(ouder, run) if ouder else None,
    )
