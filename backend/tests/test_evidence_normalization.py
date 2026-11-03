"""Normalisatie en EODHD-adapter zonder database: stille rekenfouten en sleutellekken."""

from datetime import date
from decimal import Decimal

import pytest

from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.api import provider_request
from aimm.evidence.contracts import Dataset, InvalidDeliveryError
from aimm.evidence.normalization import normalize


def test_prices_are_parsed_as_exact_decimals_and_empty_stays_empty() -> None:
    payload = (
        '[{"date":"2024-01-03","open":10.1,"high":"10.20","low":null,'
        '"close":58.784000000000006,"adjusted_close":19.2959,"volume":2564000000},'
        '{"date":"2024-01-02","open":"","close":"7","adjusted_close":0.1,"volume":0}]'
    )

    prices = normalize("eod", payload, "EUR").prices

    assert [p.trade_date.isoformat() for p in prices] == ["2024-01-02", "2024-01-03"]
    later = prices[1]
    assert later.close == Decimal("58.784000000000006")  # via float: 58.784000000000006 of ruis
    assert later.adjusted_close == Decimal("19.2959")
    assert later.high == Decimal("10.20")
    assert later.volume == Decimal(2564000000)
    assert later.low is None
    assert prices[0].open is None
    assert prices[0].adjusted_close == Decimal("0.1")  # float(0.1) is niet exact 0.1
    assert {p.currency for p in prices} == {"EUR"}


def test_dividend_uses_unadjusted_value_and_listing_currency_only_when_missing() -> None:
    payload = (
        '[{"date":"2016-07-18","value":1.21411,"unadjustedValue":1.14269,"currency":"USD",'
        '"period":"Special","declarationDate":null,"recordDate":null,"paymentDate":"2016-07-21"},'
        '{"date":"2017-04-18","value":0.57,"unadjustedValue":null,"currency":null}]'
    )

    special, final = normalize("div", payload, "EUR").capital_actions

    assert special.amount == Decimal("1.14269")
    assert special.currency == "USD"
    assert special.dividend_period == "Special"
    assert special.payment_date is not None
    assert special.record_date is None
    assert final.amount is None  # leeg blijft leeg, geen nul
    assert final.currency == "EUR"


def test_split_ratio_is_decimal_numerator_and_denominator() -> None:
    (split,) = normalize(
        "splits", '[{"date":"2016-07-18","split":"16.000000/17.000000"}]', "EUR"
    ).capital_actions
    assert (split.numerator, split.denominator) == (Decimal(16), Decimal(17))
    assert normalize("splits", "[]", "EUR").count == 0


@pytest.mark.parametrize(
    ("dataset", "payload", "message"),
    [
        ("eod", '[{"date":"2024-01-02","close":NaN}]', "ongeldig getal"),
        ("eod", '[{"date":"2024-01-02","close":"1,5"}]', r"eod\[0\]\.close: geen getal"),
        ("eod", '[{"date":"2024-01-02"},{"date":"2024-01-02"}]', "dubbele handelsdag"),
        ("eod", "[]", "lege lijst"),
        ("eod", '{"errors":"Ticker Not Found."}', "JSON-lijst"),
        ("div", "[]", "lege lijst"),
        ("div", '[{"date":"2024-02-30","unadjustedValue":1}]', "ongeldige datum"),
        ("splits", '[{"date":"2016-07-18","split":"0/17"}]', "positief"),
        ("fundamentals", "[]", "General"),
    ],
)
def test_invalid_delivery_is_refused_with_location(
    dataset: Dataset, payload: str, message: str
) -> None:
    with pytest.raises(InvalidDeliveryError, match=message):
        normalize(dataset, payload, "EUR")


def test_eodhd_client_sends_key_only_in_the_url_and_hides_it_in_the_answer() -> None:
    key = "geheime-sleutel-123"
    urls: list[str] = []

    def transport(url: str) -> tuple[int, bytes]:
        urls.append(url)
        return 401, f'{{"error":"onbekende sleutel {key}"}}'.encode()

    request = provider_request("div", "AD.AS", date(2026, 11, 3))
    response = EodhdClient(key, "https://eodhd.test/api/", transport).fetch(request)

    assert urls == [
        "https://eodhd.test/api/div/AD.AS?from=2016-01-01&fmt=json&api_token=geheime-sleutel-123"
    ]
    assert "api_token" not in request.parameters
    assert response.request_count == 1
    assert response.http_status == 401
    assert response.body is not None
    assert key.encode() not in response.body


def test_eodhd_client_network_error_does_not_echo_the_url() -> None:
    def transport(url: str) -> tuple[int, bytes]:
        raise OSError(f"kan {url} niet bereiken")

    request = provider_request("splits", "AD.AS", date(2026, 11, 3))
    response = EodhdClient("geheim", "https://eodhd.test/api", transport).fetch(request)

    assert response.body is None
    assert response.error == "leverancier niet bereikbaar (OSError)"
