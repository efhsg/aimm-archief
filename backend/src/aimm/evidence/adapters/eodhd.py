"""EODHD-adapter achter `EodhdPort` en `SearchPort`: één HTTP-request per aanroep, met hooguit
één herhaling bij een transportfout (`Attempts`).

De sleutel gaat alleen als `api_token` in de request-URL. De URL wordt nergens gelogd of
teruggegeven; fouten krijgen een vaste melding, en de sleutel wordt uit de ontvangen
inhoud verwijderd voordat iemand anders die ziet.
"""

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from http.client import HTTPException, IncompleteRead
from time import sleep
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from aimm.evidence.contracts import ProviderRequest, ProviderResponse

# Ruim boven fundamentals (circa 600 kB); een groter antwoord wordt niet bewaard.
MAX_BODY_BYTES = 20 * 1024 * 1024
# Twee time-outs plus de wachttijd vóór de herhaling blijven binnen 120 s.
_TIMEOUT_SECONDS = 55
RETRY_SECONDS = 2
_HIDDEN = b"<verborgen>"
# Alle beurzen van een aandeel in één antwoord; de standaardlimiet van EODHD is 15.
_SEARCH_PARAMETERS = {"type": "stock", "limit": "50", "fmt": "json"}

# (url) -> (HTTP-status, inhoud); vervangbaar door een nep-transport in tests.
type Transport = Callable[[str], tuple[int, bytes]]


class ResponseTooLargeError(OSError):
    pass


class _Readable(Protocol):
    def read(self, amount: int, /) -> bytes: ...


def _read_limited(stream: _Readable, max_bytes: int) -> bytes:
    body = stream.read(max_bytes + 1)
    if len(body) > max_bytes:
        raise ResponseTooLargeError
    return body


def raise_if_cut_off(response: object, body: bytes) -> None:
    """Een antwoord dat vóór de aangekondigde Content-Length eindigt: `read(n)` van
    http.client geeft dan stil een kort antwoord, maar houdt de nog verwachte bytes bij."""
    if remaining := getattr(response, "length", None):
        raise IncompleteRead(body, remaining)


def urllib_transport(
    url: str, max_bytes: int = MAX_BODY_BYTES, timeout: float = _TIMEOUT_SECONDS
) -> tuple[int, bytes]:
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "aimm"})  # noqa: S310 — schema gecontroleerd in de configuratie
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310 — idem
            body = _read_limited(response, max_bytes)
            raise_if_cut_off(response, body)
            return int(response.status), body
    except HTTPError as error:
        with error:
            try:
                return error.code, _read_limited(error, max_bytes)
            except ResponseTooLargeError:
                raise
            except OSError, HTTPException:
                # De foutstatus staat vast en gaat niet opnieuw, ook als de inhoud onleesbaar is.
                return error.code, b""


class Attempts:
    """Eén request met hooguit één herhaling: na 2 s bij een transportfout vóór het antwoord
    of tijdens het lezen ervan. Een HTTP-foutstatus, een te groot antwoord en ongeldige
    inhoud gaan niet opnieuw. `count` telt elke poging."""

    def __init__(self) -> None:
        self.count = 0

    def __call__[T](self, request: Callable[[], T]) -> T:
        while True:
            self.count += 1
            try:
                return request()
            except HTTPError, ResponseTooLargeError:
                raise
            except OSError, HTTPException:
                if self.count > 1:
                    raise
                sleep(RETRY_SECONDS)


def error_kind(error: BaseException) -> str:
    """De soort fout zonder fouttekst, want die kan de request-URL bevatten; bij een
    URL-fout ook de soort van de oorzaak, zoals `URLError: gaierror`."""
    kind = type(error).__name__
    if isinstance(error, URLError) and isinstance(error.reason, BaseException):
        return f"{kind}: {type(error.reason).__name__}"
    return kind


class EodhdClient:
    def __init__(
        self, api_key: str, base_url: str, transport: Transport = urllib_transport
    ) -> None:
        if not api_key:
            raise ValueError("EODHD-sleutel ontbreekt")
        self._key = api_key
        self._base_url = base_url.rstrip("/")
        self._transport = transport

    def fetch(self, request: ProviderRequest) -> ProviderResponse:
        path = request.endpoint.format(code=quote(request.code, safe=""))
        return self._get(path, request.parameters)

    def search(self, query: str, exchange: str | None = None) -> ProviderResponse:
        """Gewone aandelen en andere effecten op naam, ticker of ISIN; de aanroeper filtert."""
        parameters = (
            _SEARCH_PARAMETERS if exchange is None else {**_SEARCH_PARAMETERS, "exchange": exchange}
        )
        return self._get(f"search/{quote(query, safe='')}", parameters)

    def _get(self, path: str, parameters: Mapping[str, str]) -> ProviderResponse:
        url = f"{self._base_url}/{path}?{urlencode({**parameters, 'api_token': self._key})}"
        fetched_at = datetime.now(UTC)
        attempts = Attempts()
        try:
            status, body = attempts(lambda: self._transport(url))
        except ResponseTooLargeError:
            return ProviderResponse(
                fetched_at, None, None, attempts.count, "antwoord groter dan 20 MB"
            )
        except (URLError, OSError, HTTPException) as error:
            return ProviderResponse(
                fetched_at,
                None,
                None,
                attempts.count,
                f"leverancier niet bereikbaar ({error_kind(error)})",
            )
        for secret in {self._key, quote(self._key, safe="")}:
            body = body.replace(secret.encode(), _HIDDEN)
        return ProviderResponse(fetched_at, status, body, request_count=attempts.count)
