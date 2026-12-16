"""Vastgelegde betekenis en de leesregels van snapshots van vóór spec 60."""

from collections.abc import Collection, Iterator
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from aimm.evidence.contracts import (
    CONTRACT_NOTICE,
    CombinationResult,
    InputDefinition,
    PriceFactor,
    SelectedValues,
    SelectionMeaning,
    Snapshot,
    SnapshotCurrency,
    SnapshotValue,
    fx_code,
    snapshot_boekjaren,
)


def required_availability(selection: SelectedValues) -> Iterator[tuple[CombinationResult, str]]:
    """Beschikbaarheid per verplichte combinatie, met behoud van periode en peildatum."""
    origins = {(v.concept, v.period, v.on_date): v.origin for v in selection.analysis_values}
    for row in selection.completeness.combinations:
        if row.obligation != "V":
            continue
        origin = origins.get((row.concept, row.period, row.on_date))
        if row.status != "beschikbaar" or origin is None:
            yield row, "ontbrekend"
        else:
            yield row, "berekening" if origin == "afgeleid" else "feit"


def readiness_for_selection(
    selection: SelectedValues, markets: Collection[str], opening: date | None, margin: timedelta
) -> tuple[dict[str, str], str | None]:
    usable = selection.analysis_values
    readiness = {row.concept: status for row, status in required_availability(selection)}
    for key in sorted(markets):
        readiness[key] = next(
            (
                "berekening" if v.origin == "afgeleid" else "feit"
                for v in usable
                if v.concept == key
            ),
            "ontbrekend",
        )
    latest = selection.completeness.latest_quarter
    day = selection.reference_date
    if latest and opening and opening + margin < latest <= day:
        readiness["opening"] = "verouderd"
        return readiness, f"opening {opening} verouderd, verslagkwartaal tot {latest} bekend"
    return readiness, None


# De oude rekeninvoer kende deze eenheden en tekenregels. Onbekende begrippen
# blijven zichtbaar als tekort zonder een nieuw bewijsdoel te verzinnen.
_MARKETS = {"ongeleverde_sectorbeta", "risicovrije_rente", "erp", "wettelijk_belastingtarief"}
_AMOUNTS = {
    "netto_omzet",
    "afschrijvingen_amortisatie",
    "aandelengebaseerde_beloning",
    "betaalde_rente_buiten_cfo",
    "capex_totaal",
    "leasebetalingen",
    "liquide_middelen",
    "voorraden",
    "handelsvorderingen",
    "schulden_aan_leveranciers",
    "bruto_schuld_totaal",
    "kortlopende_beleggingen",
}
_FREE = {
    "bedrijfsresultaat_ifrs",
    "resultaat_voor_belasting",
    "belastinglast",
    "nettowinst_gewone_aandeelhouders",
    "operationele_kasstroom",
    "mutatie_werkkapitaal",
    "minderheidsbelangen",
}


def _legacy_value(snapshot: Snapshot, value: SnapshotValue) -> SnapshotValue:
    if (
        value.concept == "netto_omzet"
        and value.period is None
        and value.on_date
        and value.on_date < snapshot.reference_date
    ):
        return replace(value, use="groeivergelijking")
    if snapshot.currency and (
        value.unit == "bedrag" or value.concept in {"wpa_ifrs", "wpa_verwaterd_underlying"}
    ):
        currency = snapshot.currency.calculation.currency
        if value.currency != currency:
            return replace(
                value,
                use="uitgesloten",
                exclusion=f"valuta {value.currency}, rekenvaluta {currency}",
            )
    return value


def _legacy_reason(row: CombinationResult) -> CombinationResult:
    """Vóór spec 60 was alleen de oorspronkelijke toelichting opgeslagen.
    Decodeer die uitsluitend bij het oude formaat. De status blijft ongewijzigd."""
    if row.cause is not None or row.status == "beschikbaar":
        return row
    if row.concept == "aandelen_uitstaand" and any(
        "splitsing" in reason.split() for reason in row.reasons
    ):
        return replace(row, cause="splitsing")
    if row.concept == "contractverplichtingen" and CONTRACT_NOTICE in row.reasons:
        return replace(row, cause="contract")
    if any(reason.startswith("TTM ontbreekt:") for reason in row.reasons):
        return replace(row, cause="ttm")
    return row


def recorded(snapshot: Snapshot) -> Snapshot:
    """Lees een oud formaat als een kopie. Geen actuele catalogus of dossier."""
    if snapshot.meaning is not None:
        return snapshot
    snapshot = replace(
        snapshot,
        values=tuple(_legacy_value(snapshot, v) for v in snapshot.values),
        completeness=replace(
            snapshot.completeness,
            combinations=tuple(_legacy_reason(row) for row in snapshot.completeness.combinations),
        ),
    )
    years = snapshot_boekjaren(snapshot)
    opening = next(
        (
            v.sources[0].on_date
            for v in snapshot.analysis_values
            if v.concept == "liquide_middelen"
            and v.on_date == snapshot.reference_date
            and v.sources
        ),
        None,
    ) or (years[-1].end if years else None)
    readiness, stale = readiness_for_selection(snapshot, _MARKETS, opening, timedelta(days=31))
    definitions = {
        key: InputDefinition("bedrag", "niet-negatief" if key in _AMOUNTS else "vrij", key)
        for key in _AMOUNTS | _FREE
    }
    definitions["aandelen_uitstaand"] = InputDefinition(
        "aantal", "niet-negatief", "aandelen_uitstaand"
    )
    for key in _MARKETS:
        definitions[key] = InputDefinition(
            "verhouding" if key == "ongeleverde_sectorbeta" else "fractie", "vrij", key, True
        )
    return replace(snapshot, meaning=SelectionMeaning(tuple(readiness.items()), stale, definitions))


def price_factor(currency: SnapshotCurrency, quote: str | None, day: date | None) -> PriceFactor:
    """Lees de keuze. Alleen vóór spec 63 was de reeks zelf de rekeninvoer."""
    if currency.factors is not None:
        chosen = currency.factors.close
        if day is not None and (chosen is None or chosen.trade_date != day):
            chosen = currency.factors.days.get(day)
        # Een dagkeuze hoort uitsluitend bij de noteringsvaluta van deze reeks.
        if chosen and chosen.trade_date == day and quote == currency.listing_currency:
            return chosen
        return PriceFactor(day, None, "geen vastgelegde wisselkoers voor deze valuta en handelsdag")
    return _legacy_factor(currency, quote, day)


def _legacy_factor(currency: SnapshotCurrency, quote: str | None, day: date | None) -> PriceFactor:
    if day is None or quote is None:
        return PriceFactor(day, None, "valuta of handelsdag van de koers ontbreekt")
    target = currency.calculation.currency
    if target is None:
        return PriceFactor(day, None, "rekenvaluta onbekend")
    if target == quote:
        return PriceFactor(day, Decimal(1))
    for rate in reversed(currency.rates):
        if rate.on_date == day:
            return PriceFactor(day, rate.rate, source_path=f"{fx_code(quote + target)} {day}.close")
    return PriceFactor(
        day, None, f"Wisselkoers {quote} → {target} ontbreekt op de handelsdag {day}"
    )


def close_factor(snapshot: Snapshot) -> PriceFactor | None:
    currency = snapshot.currency
    if currency is None:
        return None
    for value in snapshot.analysis_values:
        if value.concept == "slotkoers" and value.on_date == snapshot.reference_date:
            if currency.factors and currency.factors.close:
                return price_factor(currency, value.currency, currency.factors.close.trade_date)
            dates = {s.on_date for s in value.sources if s.on_date}
            return price_factor(currency, value.currency, dates.pop() if len(dates) == 1 else None)
    return None


def legacy_opening(
    day: date,
    end: date | None,
    reason: str | None,
    amounts: list[tuple[str, date | None, date | None]],
) -> tuple[date | None, Literal["kwartaal", "boekjaareinde"], str | None, dict[str, date]]:
    """Vóór spec 61 codeerden de brondatums de opening en de bruikbare kwartaalbedragen."""
    quarter = {}
    if end is not None and end < day:
        reason = reason or "het snapshot heeft geen EODHD-kwartaalbalans"
        keys = (
            "liquide_middelen",
            "bruto_schuld_totaal",
            "voorraden",
            "handelsvorderingen",
            "schulden_aan_leveranciers",
        )
        dates: dict[str, list[date]] = {}
        for key, on_date, source in amounts:
            if on_date == day and source is not None:
                dates.setdefault(key, []).append(source)
        cash = dates.get(keys[0], [])
        if (
            len(cash) == 1
            and dates.get(keys[1]) == cash
            and all(dates.get(k) in (cash, [end]) for k in keys[2:])
        ):
            moment = cash[0]
            if moment > end + timedelta(days=31):
                quarter = {k: day for k, sources in dates.items() if sources.count(moment) == 1}
                return moment, "kwartaal", None, quarter
            reason = f"de EODHD-kwartaalsleutel {moment} beschrijft het boekjaareinde {end}"
    elif end is not None:
        reason = "de peildatum is het boekjaareinde"
    return end, "boekjaareinde", reason if end else None, quarter


def legacy_revenue(snapshot: Snapshot) -> tuple[Decimal | None, Decimal | None]:
    """Het oude groeibeeld liet alleen een volledig EODHD-bedrag toe."""
    current = next(
        (
            v.value
            for v in snapshot.analysis_values
            if v.concept == "netto_omzet"
            and v.period is None
            and v.on_date == snapshot.reference_date
            and v.sources
            and all(s.source == "eodhd" for s in v.sources)
        ),
        None,
    )
    prior = next((v.value for v in snapshot.values if v.use == "groeivergelijking"), None)
    return current, prior
