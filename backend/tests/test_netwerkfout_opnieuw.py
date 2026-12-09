"""Eén herhaling op de transportgrens van EODHD, SEC en ESEF, met vervangen `urlopen` en
`opener.open`: `request_count` telt elke poging en de melding noemt de soort oorzaak."""

import io
import socket
import urllib.request
from collections.abc import Callable
from datetime import UTC, date, datetime
from email.message import Message
from http.client import HTTPResponse
from urllib.error import HTTPError, URLError

import pytest

from aimm.evidence.adapters import eodhd
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.adapters.sec import SecCompanyFacts, SecReportFinder
from aimm.evidence.api import provider_request
from aimm.evidence.contracts import (
    ProviderRequest,
    ReportingSourceUnavailableError,
    ReportReference,
    ReportSearchRequest,
)

_KEY = "geheime-sleutel"

# Per bron: (request_count, foutmelding).
type Source = Callable[[], tuple[int, str | None]]


_BODY = b'{"documentInfo": {}, "facts": {}}'


class _Socket:
    def __init__(self, raw: bytes) -> None:
        self.raw = raw

    def makefile(self, mode: str) -> io.BytesIO:
        return io.BytesIO(self.raw)


def _http(length: int, body: bytes) -> HTTPResponse:
    """De echte HTTP-lezer over vaste bytes: status 200 met een Content-Length."""
    raw = b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n%s" % (length, body)
    response = HTTPResponse(_Socket(raw))  # type: ignore[arg-type]
    response.begin()
    return response


class _Stuck(io.BytesIO):
    def read(self, size: int | None = -1, /) -> bytes:
        raise TimeoutError


def _fake(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> list[str]:
    """Vervang `urlopen` (EODHD, ESEF) en `opener.open` (SEC) door vaste antwoorden."""
    urls: list[str] = []

    def answer(request: urllib.request.Request) -> HTTPResponse:
        url = request.full_url
        urls.append(url)
        match answers[len(urls) - 1]:
            case "200":
                return _http(len(_BODY), _BODY)
            case "afgebroken":
                return _http(len(_BODY) + 10, _BODY)
            case "503":
                raise HTTPError(url, 503, "storing", Message(), io.BytesIO(b"storing"))
            case "503-vast":
                raise HTTPError(url, 503, "storing", Message(), _Stuck())
            case "gaierror":
                raise URLError(socket.gaierror(-3, f"geen naam voor {url}"))
            case _:
                raise TimeoutError(f"time-out bij {url}")

    monkeypatch.setattr(eodhd, "sleep", lambda _: None)
    monkeypatch.setattr(eodhd, "urlopen", lambda request, timeout: answer(request))
    monkeypatch.setattr(
        urllib.request.OpenerDirector, "open", lambda _, request, timeout: answer(request)
    )
    return urls


def _eodhd() -> tuple[int, str | None]:
    request = provider_request("eod", "GOOGL.US", date(2026, 12, 9))
    response = EodhdClient(_KEY, "https://eodhd.test/api").fetch(request)
    return response.request_count, response.error


def _sec() -> tuple[int, str | None]:
    request = ProviderRequest("sec", "0001652044", "companyfacts", None, {}, None, None)
    response = SecCompanyFacts("aimm@example.test").fetch(request)
    return response.request_count, response.error


def _esef() -> tuple[int, str | None]:
    reference = ReportReference(
        "1", date(2025, 12, 31), datetime(2026, 3, 1, tzinfo=UTC), "x", "https://filings.test/r"
    )
    try:
        return EsefSource().fetch_report(reference).request_count, None
    except ReportingSourceUnavailableError as error:
        assert error.request_count is not None
        return error.request_count, str(error)


@pytest.mark.parametrize("source", [_eodhd, _sec, _esef])
@pytest.mark.parametrize(
    ("answers", "count"),
    [
        (["200"], 1),
        (["503"], 1),
        (["503-vast", "200"], 1),
        (["gaierror", "200"], 2),
        (["afgebroken", "200"], 2),
    ],
)
def test_a_transport_error_is_tried_once_more(
    monkeypatch: pytest.MonkeyPatch, source: Source, answers: list[str], count: int
) -> None:
    urls = _fake(monkeypatch, answers)

    request_count, _ = source()

    assert request_count == count == len(urls)


@pytest.mark.parametrize("source", [_eodhd, _sec, _esef])
@pytest.mark.parametrize(
    ("cause", "kind"), [("timeout", "TimeoutError"), ("gaierror", "URLError: gaierror")]
)
def test_two_transport_errors_fail_with_the_kind_of_cause_and_no_url_or_key(
    monkeypatch: pytest.MonkeyPatch, source: Source, cause: str, kind: str
) -> None:
    _fake(monkeypatch, [cause, cause])

    request_count, error = source()

    assert request_count == 2
    assert error is not None
    assert error.endswith(f"({kind})")
    assert _KEY not in error
    assert "http" not in error


def test_the_sec_report_finder_names_only_the_kind_of_cause(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    urls = _fake(monkeypatch, ["gaierror", "gaierror"])

    finding = SecReportFinder("aimm@example.test").find(
        ReportSearchRequest("Alphabet", None, (), cik="1652044")
    )

    assert finding.reason == "SEC-index niet gelezen (URLError: gaierror)"
    assert len(urls) == 2
