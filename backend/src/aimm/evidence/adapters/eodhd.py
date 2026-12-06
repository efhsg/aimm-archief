"""EODHD-adapter achter `EodhdPort` en `SearchPort`: precies één HTTP-request per aanroep.

De sleutel gaat alleen als `api_token` in de request-URL. De URL wordt nergens gelogd of
teruggegeven; fouten krijgen een vaste melding, en de sleutel wordt uit de ontvangen
inhoud verwijderd voordat iemand anders die ziet.
"""

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from http.client import HTTPException
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from aimm.evidence.contracts import ProviderRequest, ProviderResponse

# Ruim boven fundamentals (circa 600 kB); een groter antwoord wordt niet bewaard.
MAX_BODY_BYTES = 20 * 1024 * 1024
_TIMEOUT_SECONDS = 60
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


def urllib_transport(url: str, max_bytes: int = MAX_BODY_BYTES) -> tuple[int, bytes]:
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "aimm"})  # noqa: S310 — schema gecontroleerd in de configuratie
    try:
        with urlopen(request, timeout=_TIMEOUT_SECONDS) as response:  # noqa: S310 — idem
            return int(response.status), _read_limited(response, max_bytes)
    except HTTPError as error:
        with error:
            return error.code, _read_limited(error, max_bytes)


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
        query = urlencode({**parameters, "api_token": self._key})
        fetched_at = datetime.now(UTC)
        try:
            status, body = self._transport(f"{self._base_url}/{path}?{query}")
        except ResponseTooLargeError:
            return ProviderResponse(fetched_at, None, None, 1, "antwoord groter dan 20 MB")
        except (URLError, OSError, HTTPException) as error:
            # Alleen de soort fout: de tekst van een URL-fout kan de request-URL bevatten.
            return ProviderResponse(
                fetched_at, None, None, 1, f"leverancier niet bereikbaar ({type(error).__name__})"
            )
        for secret in {self._key, quote(self._key, safe="")}:
            body = body.replace(secret.encode(), _HIDDEN)
        return ProviderResponse(fetched_at, status, body, request_count=1)
