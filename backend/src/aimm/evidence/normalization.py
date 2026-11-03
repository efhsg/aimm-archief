"""Normalisatie van een opgeslagen EODHD-levering naar feiten; pure functies.

Getallen worden direct als decimaal gelezen, nooit via float; leeg (`null` of `""`) blijft
leeg. Een afwijkende vorm is een `InvalidDeliveryError` met de plek in de levering.
"""

import json
import re
from collections.abc import Callable, Mapping
from datetime import date
from decimal import Decimal, InvalidOperation

from aimm.evidence.contracts import (
    CapitalAction,
    Dataset,
    InvalidDeliveryError,
    NormalizedFacts,
    PriceObservation,
)

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_CURRENCY = re.compile(r"[A-Z]{3}")


def _reject_constant(name: str) -> object:
    raise InvalidDeliveryError(f"ongeldig getal {name}")


def parse_payload(text: str) -> object:
    """JSON met decimale getallen; NaN en Infinity zijn ongeldig."""
    try:
        return json.loads(text, parse_float=Decimal, parse_constant=_reject_constant)
    except json.JSONDecodeError:
        raise InvalidDeliveryError("geen JSON") from None


def normalize(dataset: Dataset, payload_text: str, listing_currency: str) -> NormalizedFacts:
    """Feiten uit de opgeslagen payload; `fundamentals` levert in F2.6 nog geen feiten."""
    payload = parse_payload(payload_text)
    normalizers: dict[Dataset, Callable[[object, str], NormalizedFacts]] = {
        "eod": _eod,
        "div": _dividends,
        "splits": _splits,
        "fundamentals": _fundamentals,
    }
    return normalizers[dataset](payload, listing_currency)


def _rows(payload: object, dataset: str, *, allow_empty: bool) -> list[dict[str, object]]:
    if not isinstance(payload, list):
        raise InvalidDeliveryError(f"{dataset}: verwacht een JSON-lijst")
    if not payload and not allow_empty:
        raise InvalidDeliveryError(f"{dataset}: lege lijst")
    rows: list[dict[str, object]] = []
    for index, row in enumerate(payload):
        if not isinstance(row, dict):
            raise InvalidDeliveryError(f"{dataset}[{index}]: verwacht een object")
        rows.append(row)
    return rows


def _decimal(row: Mapping[str, object], field: str, where: str) -> Decimal | None:
    value = row.get(field)
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise InvalidDeliveryError(f"{where}.{field}: geen getal")
    try:
        number = Decimal(value.strip()) if isinstance(value, str) else value
    except InvalidOperation:
        raise InvalidDeliveryError(f"{where}.{field}: geen getal") from None
    if isinstance(number, int):
        number = Decimal(number)
    if not isinstance(number, Decimal) or not number.is_finite():
        raise InvalidDeliveryError(f"{where}.{field}: geen eindig getal")
    return number


def _date_value(row: dict[str, object], field: str, where: str) -> date | None:
    value = row.get(field)
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise InvalidDeliveryError(f"{where}.{field}: verwacht een datum JJJJ-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise InvalidDeliveryError(f"{where}.{field}: ongeldige datum") from None


def _required_date(row: dict[str, object], field: str, where: str) -> date:
    value = _date_value(row, field, where)
    if value is None:
        raise InvalidDeliveryError(f"{where}.{field}: ontbreekt")
    return value


def _eod(payload: object, currency: str) -> NormalizedFacts:
    prices: list[PriceObservation] = []
    seen: set[date] = set()
    for index, row in enumerate(_rows(payload, "eod", allow_empty=False)):
        where = f"eod[{index}]"
        trade_date = _required_date(row, "date", where)
        if trade_date in seen:
            raise InvalidDeliveryError(f"{where}.date: dubbele handelsdag {trade_date}")
        seen.add(trade_date)
        prices.append(
            PriceObservation(
                trade_date=trade_date,
                open=_decimal(row, "open", where),
                high=_decimal(row, "high", where),
                low=_decimal(row, "low", where),
                close=_decimal(row, "close", where),
                adjusted_close=_decimal(row, "adjusted_close", where),
                volume=_decimal(row, "volume", where),
                currency=currency,
            )
        )
    return NormalizedFacts(prices=tuple(sorted(prices, key=lambda price: price.trade_date)))


def _dividends(payload: object, listing_currency: str) -> NormalizedFacts:
    # Een lege dividendlijst betekent bij EODHD meestal "niet gevonden" of een verkeerde
    # from-datum, niet "geen dividend" (canonical-validatie §3).
    actions: list[CapitalAction] = []
    for index, row in enumerate(_rows(payload, "div", allow_empty=False)):
        where = f"div[{index}]"
        currency = row.get("currency")
        if currency is None or currency == "":
            # Geen valuta in de levering: die van de notering, nooit een standaardwaarde.
            currency = listing_currency
        if not isinstance(currency, str) or not _CURRENCY.fullmatch(currency):
            raise InvalidDeliveryError(f"{where}.currency: verwacht een ISO 4217-code")
        period = row.get("period")
        if period is not None and not isinstance(period, str):
            raise InvalidDeliveryError(f"{where}.period: verwacht tekst")
        actions.append(
            CapitalAction(
                kind="dividend",
                ex_date=_required_date(row, "date", where),
                declaration_date=_date_value(row, "declarationDate", where),
                record_date=_date_value(row, "recordDate", where),
                payment_date=_date_value(row, "paymentDate", where),
                dividend_period=period or None,
                # `value` is door de leverancier herrekend; het ontvangen bedrag is
                # `unadjustedValue` (canonical-validatie §3).
                amount=_decimal(row, "unadjustedValue", where),
                currency=currency,
            )
        )
    return NormalizedFacts(capital_actions=tuple(actions))


def _splits(payload: object, _: str) -> NormalizedFacts:
    # Een lege splitsingenlijst betekent: geen splitsingen.
    actions: list[CapitalAction] = []
    for index, row in enumerate(_rows(payload, "splits", allow_empty=True)):
        where = f"splits[{index}]"
        ratio = row.get("split")
        parts = ratio.split("/") if isinstance(ratio, str) else []
        if len(parts) != 2:
            raise InvalidDeliveryError(f"{where}.split: verwacht teller/noemer")
        terms = {"numerator": parts[0], "denominator": parts[1]}
        numerator = _decimal(terms, "numerator", where)
        denominator = _decimal(terms, "denominator", where)
        if numerator is None or denominator is None or numerator <= 0 or denominator <= 0:
            raise InvalidDeliveryError(f"{where}.split: teller en noemer moeten positief zijn")
        actions.append(
            CapitalAction(
                kind="split",
                ex_date=_required_date(row, "date", where),
                numerator=numerator,
                denominator=denominator,
            )
        )
    return NormalizedFacts(capital_actions=tuple(actions))


def _fundamentals(payload: object, _: str) -> NormalizedFacts:
    # F2.6 bewaart alleen de ruwe levering; de normalisatie volgt in F2.7.
    if not isinstance(payload, dict) or not isinstance(payload.get("General"), dict):
        raise InvalidDeliveryError("fundamentals: verwacht een object met General")
    return NormalizedFacts()
