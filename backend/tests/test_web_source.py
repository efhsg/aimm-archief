"""De webbron zonder database: adrescontrole, omleidingen en grenzen.

Risico's: een request naar een intern adres (ook via een naam, een omleiding of een
tweede DNS-antwoord), een URL met inloggegevens of een ander schema, en een antwoord dat
de grenzen van type, grootte, omleidingen of tijd overschrijdt. Echte requests gaan alleen
naar een lokale testserver, met een testregel die alleen dat adres toestaat.
"""

import ipaddress
import socket
import threading
import time
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version

import pytest

from aimm.evidence.adapters.web import HttpWebSource
from aimm.evidence.contracts import WebSourceRefusedError

_LOCAL = ipaddress.ip_address("127.0.0.1")
_PDF = b"%PDF-1.7\nsynthetisch\n%%EOF\n"
_HTML = "<html><head><title>Café</title></head><body><p>café €</p></body></html>"


def _only_local(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return address == _LOCAL


class _Handler(BaseHTTPRequestHandler):
    # (status, headers, body) per pad; een omleiding verwijst met Location. Een eigen
    # Content-Length vervangt de echte lengte, zodat een afwijkend antwoord kan.
    routes: dict[str, tuple[int, dict[str, str], bytes]] = {}  # noqa: RUF012 — per test gezet
    seen: list[str] = []  # noqa: RUF012 — per test gezet
    agents: list[str | None] = []  # noqa: RUF012 — per test gezet

    def do_GET(self) -> None:
        self.seen.append(self.path)
        self.agents.append(self.headers.get("User-Agent"))
        if self.path == "/traag":
            time.sleep(2)
        if self.path == "/verslag.pdf" and self.headers.get("Accept") != "*/*":
            self.send_response(406)
            self.end_headers()
            return
        if self.path == "/druppel":
            # HTTP/1.0 zonder lengte, en dan regelmatig een byte: geen enkele leespoging
            # wacht lang, maar het geheel duurt seconden.
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            try:
                for _ in range(60):
                    self.wfile.write(b"x")
                    self.wfile.flush()
                    time.sleep(0.05)
            except OSError:
                pass
            return
        status, headers, body = self.routes.get(self.path, (404, {}, b"niet gevonden"))
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        if "Content-Length" not in headers:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def server() -> Iterator[str]:
    _Handler.routes = {}
    _Handler.seen = []
    _Handler.agents = []
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    httpd.daemon_threads = True
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.fixture
def connections(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int]]:
    """Elke verbinding die de adapter opent, met adres en poort."""
    made: list[tuple[str, int]] = []
    original = socket.create_connection

    def record(address: tuple[str, int], *args: object, **kwargs: object) -> socket.socket:
        made.append(address)
        return original(address, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(socket, "create_connection", record)
    return made


def _resolver(names: dict[str, list[list[str]]]) -> Callable[[str, int], list[str]]:
    """Een nepresolver: per naam de antwoorden op volgorde; het laatste blijft gelden."""
    calls: dict[str, int] = {}

    def resolve(host: str, port: int) -> list[str]:
        if host not in names:
            return [host]
        answers = names[host]
        index = calls.get(host, 0)
        calls[host] = index + 1
        return answers[min(index, len(answers) - 1)]

    return resolve


@pytest.mark.parametrize(
    "url",
    ["http://169.254.169.254/latest/meta-data/", "http://intern.test/"],
)
def test_internal_addresses_are_refused_without_a_connection(
    url: str, connections: list[tuple[str, int]]
) -> None:
    source = HttpWebSource(
        resolver=_resolver(
            {"intern.test": [["192.168.1.1"]], "gemengd.test": [["93.184.215.14", "fd00::1"]]}
        )
    )

    with pytest.raises(WebSourceRefusedError, match="adres"):
        source.fetch(url)
    assert connections == []


@pytest.mark.parametrize(
    ("url", "reason"),
    [
        ("ftp://example.com/bestand.pdf", "https"),
        ("https://gebruiker:geheim@example.com/", "inloggegevens"),
    ],
)
def test_url_outside_the_rules_is_refused_without_a_connection(
    url: str, reason: str, connections: list[tuple[str, int]]
) -> None:
    with pytest.raises(WebSourceRefusedError, match=reason):
        HttpWebSource().fetch(url)
    assert connections == []


def test_user_agent_names_the_contact_address_only_when_set(server: str) -> None:
    _Handler.routes = {"/notulen.txt": (200, {"Content-Type": "text/plain"}, b"Notulen")}
    product = f"AIMM/{version('aimm')}"

    HttpWebSource(allowed=_only_local, contact="admin@example.org").fetch(f"{server}/notulen.txt")
    HttpWebSource(allowed=_only_local).fetch(f"{server}/notulen.txt")

    assert _Handler.agents == [f"{product} (admin@example.org)", product]


def test_pdf_html_and_text_come_back_with_media_type_and_charset(server: str) -> None:
    _Handler.routes = {
        "/verslag.pdf": (200, {"Content-Type": "application/pdf"}, _PDF),
        "/pagina": (
            200,
            {"Content-Type": "text/html; charset=windows-1252"},
            _HTML.encode("windows-1252"),
        ),
        "/notulen.txt": (200, {"Content-Type": "text/plain; charset=utf-8"}, b"Notulen"),
        # Het ESEF-jaarverslag van filings.xbrl.org is XHTML en telt als HTML.
        "/jaarverslag.xhtml": (200, {"Content-Type": "application/xhtml+xml"}, b"<html/>"),
    }
    source = HttpWebSource(allowed=_only_local)

    pdf = source.fetch(f"{server}/verslag.pdf")
    html = source.fetch(f"{server}/pagina")
    text = source.fetch(f"{server}/notulen.txt")
    assert source.fetch(f"{server}/jaarverslag.xhtml").media_type == "text/html"

    assert (pdf.media_type, pdf.charset, pdf.content) == ("application/pdf", None, _PDF)
    assert (html.media_type, html.charset) == ("text/html", "windows-1252")
    assert html.content == _HTML.encode("windows-1252")
    assert (text.media_type, text.charset, text.content) == ("text/plain", "utf-8", b"Notulen")
    assert pdf.requested_url == pdf.final_url == f"{server}/verslag.pdf"


def test_a_redirect_is_followed_and_checked_again(
    server: str, connections: list[tuple[str, int]]
) -> None:
    port = int(server.rsplit(":", 1)[1])
    _Handler.routes = {
        "/oud": (302, {"Location": "/nieuw"}, b""),
        "/nieuw": (200, {"Content-Type": "text/plain"}, b"hier"),
        "/naar-binnen": (302, {"Location": f"http://intern.test:{port}/geheim"}, b""),
    }
    source = HttpWebSource(allowed=_only_local, resolver=_resolver({"intern.test": [["10.0.0.1"]]}))

    page = source.fetch(f"{server}/oud")
    assert (page.requested_url, page.final_url) == (f"{server}/oud", f"{server}/nieuw")
    with pytest.raises(WebSourceRefusedError, match="adres"):
        source.fetch(f"{server}/naar-binnen")
    assert {address for address, _ in connections} == {"127.0.0.1"}
    assert "/geheim" not in _Handler.seen


def test_a_second_dns_answer_never_receives_the_connection(
    server: str, connections: list[tuple[str, int]]
) -> None:
    port = int(server.rsplit(":", 1)[1])
    _Handler.routes = {"/pagina": (200, {"Content-Type": "text/plain"}, b"openbaar")}
    resolver = _resolver({"wisselend.test": [["127.0.0.1"], ["10.0.0.1"]]})
    source = HttpWebSource(allowed=_only_local, resolver=resolver)

    page = source.fetch(f"http://wisselend.test:{port}/pagina")

    assert page.content == b"openbaar"
    assert connections == [("127.0.0.1", port)]
    # Het tweede antwoord (privé) is daarna nog steeds wat de naam oplevert.
    assert resolver("wisselend.test", port) == ["10.0.0.1"]
