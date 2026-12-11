"""Webbron achter de poort `WebSource`: één URL veilig ophalen (document-url).

De adresbeveiliging zit hier, op één plek, en geldt voor elke omleiding: de host wordt
opgelost en elk adres gecontroleerd (`address_allowed`); de verbinding gaat daarna naar
dat gecontroleerde adres, zodat een tweede DNS-antwoord de controle niet omzeilt. HTTPS
controleert het certificaat op de hostnaam. Een geweigerd adres doet geen request.

Grenzen: `http` en `https` zonder inloggegevens, hooguit 2048 tekens; hooguit vijf
omleidingen; één tijdlimiet voor het geheel, ook voor DNS en een antwoord dat traag
bytes blijft sturen (een wachter sluit de verbinding op de deadline); hooguit
`DOCUMENT_MAX_BYTES`, waarna het lezen stopt. Geen cookies, geen inloggegevens, geen
JavaScript, geen proxy uit de omgeving. De User-Agent is `AIMM/<versie>`, met een
contactadres `AIMM/<versie> (<adres>)`: SEC EDGAR weigert een client zonder. Een fout heeft
een korte eigen reden, nooit inhoud van de pagina.
"""

import contextlib
import http.client
import ipaddress
import socket
import ssl
import string
import threading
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
# Sommige documentendiensten onderhandelen alleen over */*. Het antwoord blijft
# hieronder beperkt tot DOCUMENT_MEDIA_TYPES, vóór de inhoud wordt gelezen.
_ACCEPT = "*/*"
_DEFAULT_PORTS = {"http": 80, "https": 443}


def _user_agent(contact: str) -> str:
    try:
        product = f"AIMM/{version('aimm')}"
    except PackageNotFoundError:
        product = "AIMM"
    return f"{product} ({contact})" if contact else product


def address_allowed(address: IpAddress) -> bool:
    """Alleen een openbaar adres: geen loopback-, privé-, link-local-, multicast-,
    gereserveerd of niet-gespecificeerd adres, ook niet als IPv4 binnen IPv6."""
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    # `is_global` geeft True voor gereserveerde IPv6-blokken zoals 4000::/3 en NAT64
    # (64:ff9b::/96, dat naar elk IPv4-adres kan leiden); `is_reserved` sluit die uit.
    return address.is_global and not address.is_multicast and not address.is_reserved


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
    """Verbindt met het gecontroleerde adres; de hostnaam blijft in de Host-header.

    `abort` breekt de verbinding af vanuit een andere thread, ook als `http.client` de
    socket al aan het antwoord heeft overgedragen (`self.sock` is dan None)."""

    def __init__(self, host: str, port: int, address: str, timeout: float) -> None:
        super().__init__(host, port, timeout=timeout)
        self._address = address
        self._aborted = False
        self._socket: socket.socket | None = None

    def abort(self) -> None:
        self._aborted = True
        if self._socket is not None:
            # De basismethode: werkt ook op een TLS-socket zonder diens toestand te wijzigen.
            with contextlib.suppress(OSError):
                socket.socket.shutdown(self._socket, socket.SHUT_RDWR)

    def _hold(self, sock: socket.socket) -> None:
        """Bewaar de socket voor `abort`; was die al aangeroepen, dan stopt de verbinding."""
        self._socket = sock
        if self._aborted:
            sock.close()
            raise TimeoutError

    def connect(self) -> None:
        sock = socket.create_connection((self._address, self.port), self.timeout)
        self._hold(sock)
        self.sock = sock


class _PinnedHTTPSConnection(_PinnedHTTPConnection):
    """Zoals `_PinnedHTTPConnection`, met TLS en certificaatcontrole op de hostnaam."""

    default_port = http.client.HTTPS_PORT

    def __init__(
        self, host: str, port: int, address: str, timeout: float, context: ssl.SSLContext
    ) -> None:
        super().__init__(host, port, address, timeout)
        self._tls = context

    def connect(self) -> None:
        sock = socket.create_connection((self._address, self.port), self.timeout)
        tls: ssl.SSLSocket | None = None
        try:
            self._hold(sock)
            # Eerst inpakken, dan de handdruk: zo kan `abort` ook de handdruk afbreken.
            tls = self._tls.wrap_socket(
                sock, server_hostname=self.host, do_handshake_on_connect=False
            )
            self._hold(tls)
            tls.do_handshake()
        except BaseException:
            if tls is not None:
                tls.close()
            sock.close()
            raise
        self.sock = tls


def _media_type(headers: Message) -> tuple[DocumentMediaType, str | None]:
    # Zelf lezen: `get_content_type()` maakt van een lege of ongeldige waarde `text/plain`.
    found = str(headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
    if not found:
        raise WebSourceRefusedError("de bron noemt geen mediatype")
    if found == "application/xhtml+xml":  # zoals het ESEF-jaarverslag van filings.xbrl.org
        found = "text/html"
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

    def __init__(  # noqa: PLR0913 — elke grens is in tests vervangbaar
        self,
        *,
        resolver: Resolver = resolve,
        allowed: AddressRule = address_allowed,
        timeout_seconds: float = TIMEOUT_SECONDS,
        max_bytes: int = DOCUMENT_MAX_BYTES,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        contact: str = "",
    ) -> None:
        self._resolve = resolver
        self._allowed = allowed
        self._timeout = timeout_seconds
        self._max_bytes = max_bytes
        self._clock = clock
        self._user_agent = _user_agent(contact)
        self._tls = ssl.create_default_context()

    def fetch(self, url: str) -> WebPage:
        fetched_at = self._clock()
        deadline = time.monotonic() + self._timeout
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            parts = check_url(current)
            try:
                address = self._checked_address(parts, deadline)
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
                try:
                    current = urljoin(current, result)
                except ValueError:
                    raise WebSourceRefusedError("ongeldig omleidingsadres") from None
                continue
            media_type, charset, content = result
            return WebPage(url, current, media_type, charset, content, fetched_at)
        raise WebSourceUnavailableError(f"meer dan {MAX_REDIRECTS} omleidingen")

    def _checked_address(self, parts: SplitResult, deadline: float) -> str:
        """Het eerste adres van de host, als elk adres is toegestaan."""
        host = _host(parts)
        port = parts.port or _DEFAULT_PORTS[parts.scheme]
        try:
            found = self._resolve_within(host, port, deadline)
        except TimeoutError:
            raise
        except OSError, UnicodeError:
            raise WebSourceUnavailableError("host niet gevonden") from None
        addresses = [ipaddress.ip_address(item.split("%", 1)[0]) for item in found]
        if not addresses:
            raise WebSourceUnavailableError("host niet gevonden")
        if not all(self._allowed(address) for address in addresses):
            raise WebSourceRefusedError("het adres van de host is niet toegestaan")
        return str(addresses[0])

    def _resolve_within(self, host: str, port: int, deadline: float) -> list[str]:
        """De resolver binnen de tijdlimiet: `getaddrinfo` kent zelf geen tijdlimiet. Een
        resolver die te lang duurt, loopt in de achtergrond af; het antwoord vervalt."""
        found: list[list[str]] = []
        failed: list[BaseException] = []

        def work() -> None:
            try:
                found.append(self._resolve(host, port))
            except BaseException as error:  # wordt in de aanroepende thread opgeworpen
                failed.append(error)

        thread = threading.Thread(target=work, name="aimm-web-dns", daemon=True)
        thread.start()
        thread.join(self._remaining(deadline))
        if thread.is_alive():
            raise TimeoutError
        if failed:
            raise failed[0]
        return found[0]

    def _get(
        self, parts: SplitResult, address: str, deadline: float
    ) -> str | tuple[DocumentMediaType, str | None, bytes]:
        """Eén GET met een wachter die de verbinding op de deadline afbreekt; een daardoor
        afgebroken of afgekapt antwoord is een time-out, nooit een gedeeltelijke inhoud."""
        host = _host(parts)
        port = parts.port or _DEFAULT_PORTS[parts.scheme]
        remaining = self._remaining(deadline)
        connection = (
            _PinnedHTTPSConnection(host, port, address, remaining, self._tls)
            if parts.scheme == "https"
            else _PinnedHTTPConnection(host, port, address, remaining)
        )
        expired = threading.Event()

        def expire() -> None:
            expired.set()
            connection.abort()

        watchdog = threading.Timer(remaining, expire)
        watchdog.daemon = True
        watchdog.start()
        try:
            result = self._exchange(connection, parts, deadline)
        except OSError, http.client.HTTPException, ValueError:
            if expired.is_set():
                raise TimeoutError from None
            raise
        finally:
            watchdog.cancel()
            # Na `join` loopt `expire` niet meer: de socket wordt pas daarna gesloten.
            watchdog.join()
            connection.close()
        if expired.is_set():
            raise TimeoutError
        return result

    def _exchange(
        self, connection: _PinnedHTTPConnection, parts: SplitResult, deadline: float
    ) -> str | tuple[DocumentMediaType, str | None, bytes]:
        """De GET zelf: de Location bij een omleiding, anders mediatype, charset en inhoud."""
        response: http.client.HTTPResponse | None = None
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
            declared = self._check_length(response.getheader("Content-Length"))
            return media_type, charset, self._read(response, deadline, declared)
        finally:
            # Het antwoord kan de socket bezitten (HTTP/1.0, `Connection: close`).
            if response is not None:
                response.close()

    def _read(
        self, response: http.client.HTTPResponse, deadline: float, declared: int | None
    ) -> bytes:
        body = bytearray()
        while True:
            self._remaining(deadline)
            chunk = response.read1(_CHUNK_BYTES)
            if not chunk:
                # Een opgegeven lengte geldt zelf, niet via `http.client`: dat meldt een te
                # vroeg einde niet en vergeet een lengte die `int` niet leest (veel
                # voorloopnullen). Bij chunked codering telt de lengte niet (RFC 9112).
                if declared is not None and not response.chunked and len(body) != declared:
                    raise WebSourceUnavailableError("het antwoord is onvolledig")
                return bytes(body)
            body += chunk
            if len(body) > self._max_bytes:
                raise WebSourceRefusedError(self._too_large())

    def _check_length(self, length: str | None) -> int | None:
        """Een opgegeven lengte is één getal in ASCII-cijfers en binnen de grens."""
        if length is None:
            return None
        digits = length.strip()
        if not (digits.isascii() and digits.isdigit()):
            raise WebSourceUnavailableError("de bron geeft een ongeldige Content-Length")
        # Zonder voorloopnullen: meer cijfers dan de grens is altijd te groot, en `int`
        # krijgt nooit een getal dat langer is dan zijn limiet.
        digits = digits.lstrip("0") or "0"
        if len(digits) > len(str(self._max_bytes)) or int(digits) > self._max_bytes:
            raise WebSourceRefusedError(self._too_large())
        return int(digits)

    def _remaining(self, deadline: float) -> float:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError
        return remaining

    def _too_large(self) -> str:
        return f"het antwoord is groter dan {self._max_bytes / (1024 * 1024):g} MB"
