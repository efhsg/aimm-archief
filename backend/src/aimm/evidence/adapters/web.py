"""Webbron achter de poort `WebSource`: één URL veilig ophalen (document-url).

De adresbeveiliging zit hier, op één plek, en geldt voor elke omleiding: de host wordt
opgelost en elk adres gecontroleerd (`address_allowed`); de verbinding gaat daarna naar
dat gecontroleerde adres, zodat een tweede DNS-antwoord de controle niet omzeilt. HTTPS
controleert het certificaat op de hostnaam. Een geweigerd adres doet geen request.

Grenzen: `http` en `https` zonder inloggegevens, hooguit 2048 tekens; hooguit vijf
omleidingen; één tijdlimiet voor het geheel; hooguit `DOCUMENT_MAX_BYTES`, waarna het
lezen stopt. Geen cookies, geen inloggegevens, geen JavaScript, geen proxy uit de
omgeving. De User-Agent is `AIMM/<versie>`. Een fout heeft een korte eigen reden, nooit
inhoud van de pagina.
"""

import http.client
import ipaddress
import socket
import ssl
import string
import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.message import Message
from importlib.metadata import PackageNotFoundError, version
from typing import Final
from urllib.parse import SplitResult, quote, urljoin, urlsplit

from aimm.evidence.contracts import (
    DOCUMENT_MAX_BYTES,
    DOCUMENT_MEDIA_TYPES,
    WEB_URL_MAX_LENGTH,
    DocumentMediaType,
    WebPage,
    WebSourceRefusedError,
    WebSourceUnavailableError,
)

type IpAddress = ipaddress.IPv4Address | ipaddress.IPv6Address
# (host, poort) -> de adressen van de host; vervangbaar door een nepresolver in tests.
type Resolver = Callable[[str, int], list[str]]
# Is een verbinding naar dit adres toegestaan? Standaard `address_allowed`.
type AddressRule = Callable[[IpAddress], bool]

MAX_REDIRECTS: Final = 5
TIMEOUT_SECONDS: Final = 30.0
_REDIRECTS = frozenset({301, 302, 303, 307, 308})
_HTTP_OK = 200
_CHUNK_BYTES = 64 * 1024
_ACCEPT = ", ".join(DOCUMENT_MEDIA_TYPES)
_DEFAULT_PORTS = {"http": 80, "https": 443}


def _user_agent() -> str:
    try:
        return f"AIMM/{version('aimm')}"
    except PackageNotFoundError:
        return "AIMM"


def address_allowed(address: IpAddress) -> bool:
    """Alleen een openbaar adres: geen loopback-, privé-, link-local-, multicast-,
    gereserveerd of niet-gespecificeerd adres, ook niet als IPv4 binnen IPv6."""
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return address.is_global and not address.is_multicast


def resolve(host: str, port: int) -> list[str]:
    """Alle adressen van de host, in de volgorde van het systeem."""
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return list(dict.fromkeys(str(info[4][0]) for info in infos))


def check_url(url: str) -> SplitResult:
    """De URL als die is toegestaan; anders WebSourceRefusedError met de reden."""
    if len(url) > WEB_URL_MAX_LENGTH:
        raise WebSourceRefusedError(f"de URL is langer dan {WEB_URL_MAX_LENGTH} tekens")
    if any(ord(ch) < 0x21 or ord(ch) == 0x7F for ch in url):
        raise WebSourceRefusedError("de URL bevat spaties of besturingstekens")
    try:
        parts = urlsplit(url)
        parts.port  # noqa: B018 — valideert de poort
    except ValueError:
        raise WebSourceRefusedError("ongeldige URL") from None
    if parts.scheme not in _DEFAULT_PORTS:
        raise WebSourceRefusedError("alleen http en https zijn toegestaan")
    if parts.username is not None or parts.password is not None:
        raise WebSourceRefusedError("inloggegevens in de URL zijn niet toegestaan")
    if not parts.hostname:
        raise WebSourceRefusedError("de URL noemt geen host")
    try:
        _host(parts)
    except UnicodeError:
        raise WebSourceRefusedError("ongeldige hostnaam") from None
    return parts


def _host(parts: SplitResult) -> str:
    """De hostnaam in ASCII (IDNA), zoals in de Host-header en het certificaat."""
    return (parts.hostname or "").encode("idna").decode("ascii")


class _PinnedHTTPConnection(http.client.HTTPConnection):
    """Verbindt met het gecontroleerde adres; de hostnaam blijft in de Host-header."""

    def __init__(self, host: str, port: int, address: str, timeout: float) -> None:
        super().__init__(host, port, timeout=timeout)
        self._address = address

    def connect(self) -> None:
        self.sock = socket.create_connection((self._address, self.port), self.timeout)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """Zoals `_PinnedHTTPConnection`, met TLS en certificaatcontrole op de hostnaam."""

    def __init__(
        self, host: str, port: int, address: str, timeout: float, context: ssl.SSLContext
    ) -> None:
        super().__init__(host, port, timeout=timeout, context=context)
        self._address = address
        self._tls = context

    def connect(self) -> None:
        sock = socket.create_connection((self._address, self.port), self.timeout)
        try:
            self.sock = self._tls.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise


def _media_type(headers: Message) -> tuple[DocumentMediaType, str | None]:
    if headers.get("Content-Type") is None:
        raise WebSourceRefusedError("de bron noemt geen mediatype")
    found = headers.get_content_type()
    media_type = next((item for item in DOCUMENT_MEDIA_TYPES if item == found), None)
    if media_type is None:
        shown = "".join(ch for ch in found if ch.isprintable())[:100]
        raise WebSourceRefusedError(
            f"mediatype {shown} wordt niet ondersteund; alleen PDF, HTML of platte tekst"
        )
    charset = headers.get_param("charset")
    return media_type, charset if isinstance(charset, str) and charset else None


class HttpWebSource:
    """De standaardwaarden staan in de README; tests zetten een eigen resolver en regel."""

    def __init__(
        self,
        *,
        resolver: Resolver = resolve,
        allowed: AddressRule = address_allowed,
        timeout_seconds: float = TIMEOUT_SECONDS,
        max_bytes: int = DOCUMENT_MAX_BYTES,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._resolve = resolver
        self._allowed = allowed
        self._timeout = timeout_seconds
        self._max_bytes = max_bytes
        self._clock = clock
        self._user_agent = _user_agent()
        self._tls = ssl.create_default_context()

    def fetch(self, url: str) -> WebPage:
        fetched_at = self._clock()
        deadline = time.monotonic() + self._timeout
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            parts = check_url(current)
            address = self._checked_address(parts)
            try:
                result = self._get(parts, address, deadline)
            except TimeoutError:
                raise WebSourceUnavailableError(
                    f"tijdlimiet van {self._timeout:g} seconden overschreden"
                ) from None
            except ssl.SSLError as error:
                raise WebSourceUnavailableError(
                    f"beveiligde verbinding mislukt ({type(error).__name__})"
                ) from None
            except (OSError, http.client.HTTPException) as error:
                raise WebSourceUnavailableError(
                    f"bron niet bereikbaar ({type(error).__name__})"
                ) from None
            if isinstance(result, str):
                current = urljoin(current, result)
                continue
            media_type, charset, content = result
            return WebPage(url, current, media_type, charset, content, fetched_at)
        raise WebSourceUnavailableError(f"meer dan {MAX_REDIRECTS} omleidingen")

    def _checked_address(self, parts: SplitResult) -> str:
        """Het eerste adres van de host, als elk adres is toegestaan."""
        host = _host(parts)
        port = parts.port or _DEFAULT_PORTS[parts.scheme]
        try:
            found = self._resolve(host, port)
        except OSError, UnicodeError:
            raise WebSourceUnavailableError("host niet gevonden") from None
        addresses = [ipaddress.ip_address(item.split("%", 1)[0]) for item in found]
        if not addresses:
            raise WebSourceUnavailableError("host niet gevonden")
        if not all(self._allowed(address) for address in addresses):
            raise WebSourceRefusedError("het adres van de host is niet toegestaan")
        return str(addresses[0])

    def _get(
        self, parts: SplitResult, address: str, deadline: float
    ) -> str | tuple[DocumentMediaType, str | None, bytes]:
        """Eén GET: de Location bij een omleiding, anders mediatype, charset en inhoud."""
        host = _host(parts)
        port = parts.port or _DEFAULT_PORTS[parts.scheme]
        remaining = self._remaining(deadline)
        connection: http.client.HTTPConnection = (
            _PinnedHTTPSConnection(host, port, address, remaining, self._tls)
            if parts.scheme == "https"
            else _PinnedHTTPConnection(host, port, address, remaining)
        )
        try:
            target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
            # Alleen niet-ASCII wordt procentgecodeerd; bestaande codering blijft staan.
            target = quote(target, safe=string.punctuation)
            connection.request(
                "GET",
                target,
                headers={"User-Agent": self._user_agent, "Accept": _ACCEPT},
            )
            response = connection.getresponse()
            if response.status in _REDIRECTS:
                location = response.getheader("Location")
                if not location:
                    raise WebSourceUnavailableError(
                        f"HTTP {response.status} zonder omleidingsadres"
                    )
                return location
            if response.status != _HTTP_OK:
                raise WebSourceUnavailableError(f"HTTP {response.status}")
            media_type, charset = _media_type(response.msg)
            length = response.getheader("Content-Length", "")
            if length.isdigit() and int(length) > self._max_bytes:
                raise WebSourceRefusedError(self._too_large())
            return media_type, charset, self._read(connection, response, deadline)
        finally:
            connection.close()

    def _read(
        self,
        connection: http.client.HTTPConnection,
        response: http.client.HTTPResponse,
        deadline: float,
    ) -> bytes:
        body = bytearray()
        while True:
            if connection.sock is not None:
                connection.sock.settimeout(self._remaining(deadline))
            chunk = response.read1(_CHUNK_BYTES)
            if not chunk:
                return bytes(body)
            body += chunk
            if len(body) > self._max_bytes:
                raise WebSourceRefusedError(self._too_large())

    def _remaining(self, deadline: float) -> float:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError
        return remaining

    def _too_large(self) -> str:
        return f"het antwoord is groter dan {self._max_bytes / (1024 * 1024):g} MB"
