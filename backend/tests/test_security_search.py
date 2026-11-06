"""Zoeken bij het aanmaken (F2.1), zonder PostgreSQL: een nep-transport telt de requests.

Risico's: een verkeerd voorstel (verkeerde groep, MIC of valuta), een request zonder
bruikbare zoekterm, de sleutel in een antwoord of log, en zoeken zonder sessie. De
database is onbereikbaar: een geslaagde zoekopdracht raakt hem dus niet en slaat niets op.
"""

import json
import logging
from decimal import Decimal
from urllib.error import URLError

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from aimm.application.bootstrap import Runtime
from aimm.application.config import (
    AuthSettings,
    ConfigurationError,
    Settings,
    load_eodhd_settings,
    load_search_settings,
)
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.api import search_instruments
from aimm.evidence.contracts import InvalidSearchQueryError, ListingProposal

_LEVERANCIERSSLEUTEL = "synthetische-zoeksleutel"
_KEY = "d" * 64
_UNREACHABLE = Settings(database_url="postgresql+psycopg://aimm:x@127.0.0.1:1/aimm")
_SEARCH = "/api/v1/securities/search"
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
    search = None if fake is None else _provider(fake)
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost:8504")
    return TestClient(build_app(Runtime(_UNREACHABLE, search=search), auth))


def _bearer() -> dict[str, str]:
    return {"Authorization": f"Bearer {_KEY}"}


def test_common_stocks_are_grouped_per_isin_with_the_primary_listing_first() -> None:
    fake = FakeSearch()

    matches = search_instruments(_provider(fake), " Ahold ")

    assert len(fake.urls) == 1
    assert fake.urls[0].startswith("http://eodhd.test/api/search/Ahold?")
    assert [(m.isin, m.name) for m in matches] == [
        ("NL0000000001", "Voorbeeld NV"),
        ("US0000000002", "Voorbeeld NV ADR"),
    ]
    # Elke notering één keer: één gekozen leverancierscode vult één notering in.
    amsterdam, london, unknown = matches[0].listings
    assert amsterdam == ListingProposal(
        "VBD", "AS", "XAMS", "EUR", Decimal(1), "eodhd", "VBD.AS", primary=True
    )
    # GBX is geen ISO 4217-code: valuta en koerseenheid leeg; LSE is wel een bekende MIC.
    assert (london.mic, london.currency, london.quote_unit) == ("XLON", None, None)
    assert (unknown.provider_code, unknown.mic) == ("VBD.XYZ", None)
    # US wijst niet op één beurs.
    assert matches[1].listings[0].mic is None


@pytest.mark.parametrize("query", ["", "   ", " a ", "x" * 101])
def test_invalid_query_is_refused_without_a_request(query: str) -> None:
    fake = FakeSearch()

    with pytest.raises(InvalidSearchQueryError):
        search_instruments(_provider(fake), query)
    response = _client(fake).get(_SEARCH, params={"q": query}, headers=_bearer())

    assert response.status_code == 422
    assert fake.urls == []


def test_route_gives_one_request_per_search_and_stores_nothing() -> None:
    fake = FakeSearch()
    client = _client(fake)

    response = client.get(_SEARCH, params={"q": "NL0000000001"}, headers=_bearer())

    assert response.status_code == 200
    assert len(fake.urls) == 1
    groups = response.json()["matches"]
    assert [group["isin"] for group in groups] == ["NL0000000001", "US0000000002"]
    assert groups[0]["listings"][0]["provider_code"] == "VBD.AS"
    assert groups[0]["listings"][0]["quote_unit"] == "1"


def test_search_needs_a_session() -> None:
    fake = FakeSearch()

    assert _client(fake).get(_SEARCH, params={"q": "Ahold"}).status_code == 401
    assert fake.urls == []


def test_without_key_the_route_reports_that_search_is_not_configured() -> None:
    response = _client(None).get(_SEARCH, params={"q": "Ahold"}, headers=_bearer())

    assert response.status_code == 503
    assert response.json()["detail"] == "Zoeken is niet ingesteld: er is geen leverancierssleutel."


@pytest.mark.parametrize(
    ("status", "body", "error"),
    [
        (500, b"interne fout " + _LEVERANCIERSSLEUTEL.encode(), None),
        (200, b"<html>geen json</html>", None),
        (200, b'{"error": "geen lijst"}', None),
        (200, b"", URLError(f"http://eodhd.test/api/search/x?api_token={_LEVERANCIERSSLEUTEL}")),
    ],
)
def test_provider_failure_gives_a_clear_message_without_key_or_stacktrace(
    status: int, body: bytes, error: Exception | None, caplog: pytest.LogCaptureFixture
) -> None:
    fake = FakeSearch(status, body)
    fake.error = error

    with caplog.at_level(logging.DEBUG, logger="aimm"):
        response = _client(fake).get(_SEARCH, params={"q": "Ahold"}, headers=_bearer())

    assert response.status_code == 502
    assert response.json()["detail"].startswith("Zoeken bij de leverancier mislukt: ")
    assert len(fake.urls) == 1
    for text in (response.text, caplog.text):
        assert _LEVERANCIERSSLEUTEL not in text
        assert "Traceback" not in text


def test_search_settings_are_optional_and_never_reveal_the_key() -> None:
    assert load_search_settings({}) is None
    assert load_search_settings({"EODHD_API_KEY": ""}) is None
    settings = load_search_settings({"EODHD_API_KEY": _LEVERANCIERSSLEUTEL, "EODHD_BASE_URL": ""})
    assert settings is not None
    assert settings.base_url == "https://eodhd.com/api"
    assert _LEVERANCIERSSLEUTEL not in repr(settings)


def test_import_settings_treat_empty_base_url_as_default() -> None:
    # docker/eodhd-search.env geeft zonder EODHD_BASE_URL een lege waarde door aan `api`;
    # de CLI-import (`aimm import eodhd`) moet dan de standaard gebruiken (A1-F1).
    key = {"EODHD_API_KEY": _LEVERANCIERSSLEUTEL}
    assert load_eodhd_settings({**key, "EODHD_BASE_URL": ""}).base_url == "https://eodhd.com/api"
    explicit = load_eodhd_settings({**key, "EODHD_BASE_URL": "http://nep:8080/api"})
    assert explicit.base_url == "http://nep:8080/api"
    with pytest.raises(ConfigurationError):
        load_eodhd_settings({"EODHD_BASE_URL": ""})
