"""Koers en dividend voor het overzicht zonder database: stille rekenfouten in de som per jaar."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from aimm.evidence.api import delivered_currency, dividend_years, latest_dividend, price_summary
from aimm.evidence.contracts import (
    CapitalAction,
    ClosingPrice,
    DatasetStatus,
    DividendYear,
    LastClose,
    PriceObservation,
)
from aimm.evidence.normalization import normalize

_TODAY = date(2026, 11, 14)


def _dividend(ex_date: str, amount: str | None, currency: str | None = "EUR") -> CapitalAction:
    value = None if amount is None else Decimal(amount)
    return CapitalAction("dividend", date.fromisoformat(ex_date), amount=value, currency=currency)


def test_the_year_is_the_calendar_year_of_the_ex_date() -> None:
    actions = [_dividend("2024-12-31", "0.50"), _dividend("2025-01-01", "0.25")]

    assert dividend_years(actions, _TODAY) == (
        DividendYear(2024, "EUR", Decimal("0.50")),
        DividendYear(2025, "EUR", Decimal("0.25")),
    )


def test_two_currencies_in_one_year_give_two_sums() -> None:
    actions = [
        _dividend("2023-04-01", "0.40", "USD"),
        _dividend("2023-08-01", "0.30"),
        _dividend("2023-11-01", "0.20"),
    ]

    assert dividend_years(actions, _TODAY) == (
        DividendYear(2023, "EUR", Decimal("0.50")),
        DividendYear(2023, "USD", Decimal("0.40")),
    )


def test_a_dividend_without_amount_or_currency_makes_the_sum_unknown() -> None:
    actions = [
        _dividend("2022-04-01", "0.40"),
        _dividend("2022-08-01", None),
        _dividend("2023-04-01", "0.40"),
        _dividend("2023-08-01", "0.30", None),
        _dividend("2024-08-01", "0.30", None),
    ]

    assert dividend_years(actions, _TODAY) == (
        DividendYear(2022, "EUR", None),
        DividendYear(2023, "EUR", None),
        DividendYear(2024, None, None),
    )


def test_a_delivered_dividend_without_currency_makes_its_year_unknown() -> None:
    # De normalisatie vult de valuta van de notering in; de som gebruikt die aanname niet.
    payload = (
        '[{"date": "2024-04-01", "unadjustedValue": 0.40, "currency": "EUR"},'
        ' {"date": "2024-08-01", "unadjustedValue": 0.30},'
        ' {"date": "2025-08-01", "unadjustedValue": 0.50, "currency": ""}]'
    )
    stored = normalize("div", payload, "EUR").capital_actions

    actions = delivered_currency(stored, payload)

    assert dividend_years(actions, _TODAY) == (
        DividendYear(2024, "EUR", None),
        DividendYear(2025, None, None),
    )
    latest = latest_dividend(actions)
    assert latest is not None
    assert latest.currency is None


def test_a_delivered_currency_stays_next_to_a_row_without_currency_on_the_same_date() -> None:
    payload = (
        '[{"date": "2024-08-01", "unadjustedValue": 0.40, "currency": "EUR"},'
        ' {"date": "2024-08-01", "unadjustedValue": 0.30}]'
    )
    stored = normalize("div", payload, "EUR").capital_actions

    actions = delivered_currency(stored, payload)

    assert [action.currency for action in actions] == ["EUR", None]
    assert dividend_years(actions, _TODAY) == (DividendYear(2024, "EUR", None),)


def test_splits_do_not_count_and_only_the_five_full_years_before_today() -> None:
    split = CapitalAction("split", date(2024, 5, 1), numerator=Decimal(2), denominator=Decimal(1))
    actions = [
        _dividend("2020-12-31", "9"),  # zes jaar terug
        _dividend("2021-01-01", "0.10"),
        split,
        _dividend("2026-04-01", "0.60"),  # lopend jaar
        _dividend("2027-01-01", "0.70"),  # aangekondigd
    ]

    assert dividend_years(actions, _TODAY) == (DividendYear(2021, "EUR", Decimal("0.10")),)
    latest = latest_dividend(actions)
    assert latest is not None
    assert (latest.ex_date, latest.amount) == (date(2027, 1, 1), Decimal("0.70"))
    assert latest_dividend([split]) is None


def test_prices_give_the_last_close_and_five_years_up_to_it() -> None:
    def price(day: str, close: str | None) -> PriceObservation:
        value = None if close is None else Decimal(close)
        return PriceObservation(date.fromisoformat(day), None, None, None, value, None, None, "EUR")

    status = DatasetStatus(uuid4(), "eod", "stale", None, None, None)
    prices = [
        price("2026-11-13", None),  # zonder slotkoers telt niet
        price("2026-11-12", "35.91"),
        price("2021-11-11", "20"),  # vóór de vijf jaar
        price("2021-11-12", "21"),
    ]

    summary = price_summary(status, prices)

    assert summary.last == LastClose(date(2026, 11, 12), Decimal("35.91"), "EUR")
    assert summary.closes == (
        ClosingPrice(date(2021, 11, 12), Decimal(21)),
        ClosingPrice(date(2026, 11, 12), Decimal("35.91")),
    )
    assert price_summary(status, [price("2026-11-13", None)]).last is None
