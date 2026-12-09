"""Zoeken bij het aanmaken (F2.1), zonder PostgreSQL: een nep-transport telt de requests.

Risico's: een verkeerd voorstel (verkeerde groep, MIC of valuta), een request zonder
bruikbare zoekterm en de sleutel in een antwoord of log.
"""

import json
import logging
from decimal import Decimal
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from aimm.application.bootstrap import Runtime
from aimm.application.config import (
    AuthSettings,
    Settings,
    load_search_settings,
)
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient

_LEVERANCIERSSLEUTEL = "synthetische-zoeksleutel"
_KEY = "d" * 64
_UNREACHABLE = Settings(database_url="postgresql+psycopg://aimm:x@127.0.0.1:1/aimm")
_SEARCH = "/api/v1/securities/search"
_MIC = f"{_SEARCH}/mic"
# Synthetisch, in de vorm van EODHD `search/{query}`; geen leveranciersdata.
_ANSWER = [
    {"Code": "0VBD", "Exchange": "LSE", "Name": "Voorbeeld NV", "Type": "Common Stock",
     "Currency": "GBX", "ISIN": "NL0000000001", "isPrimary": False, "previousClose": 1.0},
    # Dezelfde notering nogmaals, niet-primair en met afwijkende valuta: de primaire blijft.
    {"Code": "VBD", "Exchange": "AS", "Name": "Voorbeeld NV", "Type": "Common Stock",
     "Currency": "USD", "ISIN": "NL0000000001", "isPrimary": False},
    {"Code": "VBD", "Exchange": "AS", "Name": "Voorbeeld NV", "Type": "Common Stock",
     "Currency": "EUR", "ISIN": "NL0000000001", "isPrimary": True},
    {"Code": "VBD", "Exchange": "XYZ", "Name": "Voorbeeld NV", "Type": "Common Stock",
     "Currency": "EUR", "ISIN": "NL0000000001", "isPrimary": False},
    {"Code": "VBDY", "Exchange": "US", "Name": "Voorbeeld NV ADR", "Type": "Common Stock",
     "Currency": "USD", "ISIN": "US0000000002", "isPrimary": True},
    {"Code": "VBDE", "Exchange": "AS", "Name": "Voorbeeld ETF", "Type": "ETF",
     "Currency": "EUR", "ISIN": "NL0000000003", "isPrimary": True},
    {"Code": "VBDX", "Exchange": "AS", "Name": "Zonder ISIN", "Type": "Common Stock",
     "Currency": "EUR", "ISIN": None, "isPrimary": True},
]  # fmt: skip


class FakeSearch:
    """Nep-transport: één vast antwoord of een fout, en elke request geteld."""

    def __init__(self, status: int = 200, body: bytes = json.dumps(_ANSWER).encode()) -> None:
        self.status, self.body = status, body
        self.error: Exception | None = None
        self.urls: list[str] = []

    def __call__(self, url: str) -> tuple[int, bytes]:
        self.urls.append(url)
        if self.error is not None:
            raise self.error
        return self.status, self.body


def _provider(fake: FakeSearch) -> EodhdClient:
    return EodhdClient(_LEVERANCIERSSLEUTEL, "http://eodhd.test/api", fake)


def _client(fake: FakeSearch | None) -> TestClient:
    provider = None if fake is None else _provider(fake)
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost:8504")
    return TestClient(build_app(Runtime(_UNREACHABLE, search=provider, importer=provider), auth))


def _bearer() -> dict[str, str]:
    return {"Authorization": f"Bearer {_KEY}"}


@pytest.mark.parametrize(
    ("status", "body", "error"),
    [(200, b"", URLError(f"http://eodhd.test/api/search/x?api_token={_LEVERANCIERSSLEUTEL}"))],
)
def test_provider_failure_gives_a_clear_message_without_key_or_stacktrace(
    status: int, body: bytes, error: Exception | None, caplog: pytest.LogCaptureFixture
) -> None:
    fake = FakeSearch(status, body)
    fake.error = error

    with caplog.at_level(logging.DEBUG, logger="aimm"):
        response = _client(fake).get(_SEARCH, params={"q": "Ahold"}, headers=_bearer())

    assert response.status_code == 502
    assert response.json()["detail"]
    assert len(fake.urls) == 2  # een transportfout gaat één keer opnieuw
    for text in (response.text, caplog.text):
        assert _LEVERANCIERSSLEUTEL not in text
        assert "Traceback" not in text


def test_search_settings_never_reveal_the_key() -> None:
    settings = load_search_settings({"EODHD_API_KEY": _LEVERANCIERSSLEUTEL})

    assert settings is not None
    assert _LEVERANCIERSSLEUTEL not in repr(settings)


# Synthetisch, in de vorm van EODHD `search/ASML`: de velden voor de keuze van de notering.
_ASML = {"Code": "ASML", "Exchange": "AS", "Name": "ASML Holding NV", "Type": "Common Stock",
         "Currency": "EUR", "ISIN": "NL0010273215", "isPrimary": True,
         "previousClose": 1235, "previousCloseDate": "2026-12-04"}  # fmt: skip


@pytest.mark.parametrize("exchange", [None, "AS"])
def test_search_gives_exchange_name_and_last_close_per_listing(exchange: str | None) -> None:
    fake = FakeSearch(body=json.dumps([_ASML]).encode())
    params = {"q": "ASML"}
    if exchange is not None:
        params["exchange"] = exchange

    response = _client(fake).get(_SEARCH, params=params, headers=_bearer())

    assert response.status_code == 200
    [listing] = response.json()["matches"][0]["listings"]
    assert listing["provider_code"] == "ASML.AS"
    assert listing["exchange_name"] == "Euronext Amsterdam"
    assert Decimal(listing["previous_close"]) == Decimal(1235)
    assert listing["previous_close_date"] == "2026-12-04"
    assert listing["close_currency"] == "EUR"
    [url] = fake.urls
    parsed = urlsplit(url)
    assert parsed.path == "/api/search/ASML"
    expected = {
        "type": ["stock"],
        "limit": ["50"],
        "fmt": ["json"],
        "api_token": [_LEVERANCIERSSLEUTEL],
    }
    if exchange is not None:
        expected["exchange"] = [exchange]
    assert parse_qs(parsed.query) == expected


def test_search_rejects_unknown_exchange_without_request() -> None:
    fake = FakeSearch()
    response = _client(fake).get(
        _SEARCH, params={"q": "Shell", "exchange": "XX"}, headers=_bearer()
    )

    assert response.status_code == 422
    assert not fake.urls


def test_exchange_list_requires_access_and_uses_no_provider_request() -> None:
    fake = FakeSearch()
    client = _client(fake)
    path = f"{_SEARCH}/exchanges"

    assert client.get(path).status_code == 401
    response = client.get(path, headers=_bearer())

    assert response.status_code == 200
    exchanges = response.json()["exchanges"]
    assert [item["code"] for item in exchanges] == [
        "AS",
        "BR",
        "PA",
        "LSE",
        "XETRA",
        "F",
        "STU",
        "US",
    ]
    assert exchanges[0] == {"code": "AS", "name": "Euronext Amsterdam"}
    assert not fake.urls


def test_search_proposes_main_currency_and_single_exchange_mic() -> None:
    shell = {**_ASML, "Code": "SHEL", "Exchange": "LSE", "Currency": "GBX", "ISIN": "GB00BP6MXD84"}
    novo = {**_ASML, "Code": "NOVO-B", "Exchange": "CO", "Currency": "DKK", "ISIN": "DK0062498333"}
    fake = FakeSearch(body=json.dumps([shell, novo]).encode())

    response = _client(fake).get(_SEARCH, params={"q": "Voorbeeld"}, headers=_bearer())

    assert response.status_code == 200
    shell_listing, novo_listing = (match["listings"][0] for match in response.json()["matches"])
    assert shell_listing["mic"] == "XLON"
    assert shell_listing["currency"] == "GBP"
    assert Decimal(shell_listing["quote_unit"]) == Decimal("0.01")
    assert shell_listing["close_currency"] == "GBX"
    assert novo_listing["mic"] == "XCSE"
    assert novo_listing["currency"] == "DKK"
    assert Decimal(novo_listing["quote_unit"]) == Decimal(1)
    assert novo_listing["exchange_name"] is None
    assert len(fake.urls) == 1


def test_search_leaves_ambiguous_mic_and_unknown_currency_open() -> None:
    item = {**_ASML, "Exchange": "US", "Currency": "XYZ"}
    fake = FakeSearch(body=json.dumps([item]).encode())

    response = _client(fake).get(_SEARCH, params={"q": "ASML"}, headers=_bearer())

    assert response.status_code == 200
    [listing] = response.json()["matches"][0]["listings"]
    assert listing["mic"] is None
    assert listing["currency"] is None
    assert listing["quote_unit"] is None
    assert listing["close_currency"] == "XYZ"
    assert len(fake.urls) == 1


def test_listing_mic_uses_one_filtered_fundamentals_request_after_unlock() -> None:
    fake = FakeSearch(body=b'"XNAS"')
    client = _client(fake)

    assert client.get(_MIC, params={"code": "MSFT.US"}).status_code == 401
    assert not fake.urls
    response = client.get(_MIC, params={"code": "MSFT.US"}, headers=_bearer())

    assert response.status_code == 200
    assert response.json() == {"mic": "XNAS"}
    [url] = fake.urls
    parsed = urlsplit(url)
    assert parsed.path == "/api/v1.1/fundamentals/MSFT.US"
    assert parse_qs(parsed.query)["filter"] == ["General::OperatingMIC"]


def test_listing_mic_rejects_invalid_provider_value() -> None:
    fake = FakeSearch(body=b'"NAS"')
    response = _client(fake).get(_MIC, params={"code": "MSFT.US"}, headers=_bearer())

    assert response.status_code == 502
    assert response.json() == {"detail": "de leverancier gaf geen geldige MIC"}
    assert len(fake.urls) == 1


def test_listing_mic_requires_a_provider_key() -> None:
    response = _client(None).get(_MIC, params={"code": "MSFT.US"}, headers=_bearer())

    assert response.status_code == 503


@pytest.mark.parametrize("close", [None, "1235", True, 0])
def test_missing_or_non_numeric_close_is_none_and_keeps_the_listing(close: object) -> None:
    item = {**_ASML, "previousClose": close, "previousCloseDate": "onbekend"}
    if close is None:
        del item["previousClose"]
    fake = FakeSearch(body=json.dumps([item]).encode())

    response = _client(fake).get(_SEARCH, params={"q": "ASML"}, headers=_bearer())

    assert response.status_code == 200
    [listing] = response.json()["matches"][0]["listings"]
    assert listing["provider_code"] == "ASML.AS"
    assert listing["previous_close"] is None
    assert listing["previous_close_date"] is None
