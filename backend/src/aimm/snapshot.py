"""Vastgelegde betekenis en de leesregels van snapshots van vóór spec 60."""

from collections.abc import Collection
from dataclasses import replace
from datetime import timedelta

from aimm.evidence.contracts import (
    CONTRACT_NOTICE,
    CombinationResult,
    InputDefinition,
    SelectedValues,
    SelectionMeaning,
    Snapshot,
    SnapshotValue,
    snapshot_boekjaren,
)


def readiness_for_selection(
    selection: SelectedValues, markets: Collection[str], opening_key: str, margin: timedelta
) -> tuple[dict[str, str], str | None]:
    usable = selection.analysis_values
    origins = {(v.concept, v.period, v.on_date): v.origin for v in usable}
    readiness = {}
    for row in selection.completeness.combinations:
        if row.obligation != "V":
            continue
        origin = origins.get((row.concept, row.period, row.on_date))
        readiness[row.concept] = (
            "ontbrekend"
            if row.status != "beschikbaar" or origin is None
            else "berekening"
            if origin == "afgeleid"
            else "feit"
        )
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
    years = snapshot_boekjaren(selection)
    opening = next(
        (
            v.sources[0].on_date
            for v in usable
            if v.concept == opening_key and v.on_date == day and v.sources
        ),
        None,
    ) or (years[-1].end if years else None)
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
    readiness, stale = readiness_for_selection(
        snapshot, _MARKETS, "liquide_middelen", timedelta(days=31)
    )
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
