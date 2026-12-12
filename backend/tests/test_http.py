"""Toegangsgrens zonder PostgreSQL: sleutel, cookie en Origin per route; geen geheim in fouten.

Een request dat de toegangscontrole passeert en de database nodig heeft, eindigt in 503.
Zo blijkt dat de controle vóór de use-case zit.
"""

from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import SESSION_COOKIE, build_app
from aimm.securities.contracts import Security

# Poort 1 op localhost weigert direct: een onbereikbare database zonder wachttijd.
_UNREACHABLE = Settings(database_url="postgresql+psycopg://aimm:geheim-wachtwoord@127.0.0.1:1/aimm")
_KEY = "a" * 64
_ORIGIN = "http://aimm-dev.localhost:8504"
_SECURITIES = "/api/v1/securities"


_PRIVATE_ORIGIN = "https://aimm.example.com:8444"


def _app(
    key: str = _KEY, *, local_trust: bool = False, private_origin: str | None = None
) -> FastAPI:
    return build_app(
        Runtime(_UNREACHABLE),
        AuthSettings(
            api_key=SecretStr(key),
            web_origin=_ORIGIN,
            local_trust=local_trust,
            private_origin=private_origin,
        ),
    )


def _client(key: str = _KEY) -> TestClient:
    return TestClient(_app(key))


def _unlock(client: TestClient, key: str = _KEY, origin: str = _ORIGIN) -> int:
    return client.post(
        "/api/v1/auth/unlock", json={"key": key}, headers={"Origin": origin}
    ).status_code


def test_unavailable_database_gives_503_without_internal_details() -> None:
    client = _client()

    response = client.get(_SECURITIES, headers={"Authorization": f"Bearer {_KEY}"})

    assert response.status_code == 503
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert "geheim-wachtwoord" not in response.text
    assert "SELECT" not in response.text
    assert client.get("/health/ready").status_code == 503
    assert client.get("/health/live").status_code == 200


def _valid(schema: dict[str, Any]) -> str:
    """Een geldige parameterwaarde, zodat een request de use-case bereikt (en daar 503 geeft)."""
    if "enum" in schema:
        return str(schema["enum"][0])
    if schema.get("format") == "uuid":
        return str(uuid4())
    if schema.get("type") == "integer":
        return str(schema.get("minimum", 1))
    if "pattern" in schema:  # alleen de back-upnaam heeft een patroon
        return "aimm-20261116T000000Z-manual.dump"
    return "a.pdf"


def _routes() -> list[tuple[str, str, list[str]]]:
    """Elke API-route behalve unlock: (methode, pad met geldige parameters, mediatypen).

    Lock staat achteraan: die beëindigt de sessie waarmee de andere routes worden getoetst.
    """
    routes = []
    for template, operations in _app().openapi()["paths"].items():
        if not template.startswith("/api/v1/") or template == "/api/v1/auth/unlock":
            continue
        for method, operation in operations.items():
            path, query = template, {}
            for parameter in operation.get("parameters", []):
                value = _valid(parameter["schema"])
                if parameter["in"] == "path":
                    path = path.replace("{" + parameter["name"] + "}", value)
                elif parameter["required"]:
                    query[parameter["name"]] = value
            if query:
                path += "?" + urlencode(query)
            content = operation.get("requestBody", {}).get("content", {})
            routes.append((method.upper(), path, list(content)))
    return sorted(routes, key=lambda route: route[1] == "/api/v1/auth/lock")


def test_every_route_needs_access_and_every_mutation_the_origin_and_media_type() -> None:
    """401 zonder toegang, 403 zonder of met vreemde Origin, 415 zonder JSON; anders door."""
    routes = _routes()
    assert len(routes) > 40  # de routetabel is echt gelezen
    anonymous = _client()
    session = _client()
    assert _unlock(session) == 204
    evil = "http://evil.localhost:8504"
    # Met sessie, Origin en geldige JSON bereikt een JSON-mutatie de use-case (503).
    rename = f"{_SECURITIES}/{uuid4()}"
    renamed = session.patch(rename, json={"name": "Nieuw"}, headers={"Origin": _ORIGIN})
    assert renamed.status_code == 503

    for method, path, media_types in routes:
        # De eerste-analyseopdracht vraagt expliciet 403 zonder Analyse-toegang.
        expected = 403 if method == "POST" and path.endswith("/eerste-analyse") else 401
        for headers in ({}, {"Authorization": "Bearer fout"}, {"Origin": _ORIGIN}):
            assert anonymous.request(method, path, headers=headers).status_code == expected, path
        if method not in {"POST", "PUT", "PATCH", "DELETE"}:
            continue
        for origin in ({}, {"Origin": evil}):
            response = session.request(method, path, json={}, headers=origin)
            assert response.status_code == 403, (method, path)
        if "application/json" in media_types:
            text = {"Origin": _ORIGIN, "Content-Type": "text/plain"}
            assert session.request(method, path, content="{}", headers=text).status_code == 415
            # Een lege body kan 422 geven; die volgt pas na toegang, Origin en mediatype.
            response = session.request(method, path, json={}, headers={"Origin": _ORIGIN})
            assert response.status_code not in {401, 403, 415}, (method, path)
            continue
        # Upload en request zonder body: met geldige invoer bereikt het de use-case (503);
        # lock heeft geen database nodig.
        reached = 204 if path == "/api/v1/auth/lock" else 503
        for media_type in media_types or [""]:
            headers = {"Origin": _ORIGIN} | ({"Content-Type": media_type} if media_type else {})
            body = b"%PDF-1" if media_type else None
            response = session.request(method, path, content=body, headers=headers)
            assert response.status_code == reached, (method, path, media_type)


def test_local_browser_access_requires_its_own_host_and_fetch_site(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = TestClient(_app(local_trust=True))
    security = Security(
        id=uuid4(),
        name="Proef",
        symbol="PROEF",
        exchange="XAMS",
        currency="EUR",
        is_fictitious=True,
        company_id=uuid4(),
        company_name="Proef",
        isin="NL0000000001",
        share_class="Gewoon",
        listings=(),
    )
    monkeypatch.setattr(use_cases, "list_securities", lambda _: [])
    monkeypatch.setattr(use_cases, "create_security", lambda *_: security)
    headers = {
        "X-Forwarded-Host": _ORIGIN.removeprefix("http://"),
        "Sec-Fetch-Site": "same-origin",
    }
    assert client.get(_SECURITIES, headers=headers).status_code == 200
    assert _client().get(_SECURITIES, headers=headers).status_code == 401
    for rejected in (
        {"X-Forwarded-Host": "evil.localhost:8504"},
        {"X-Forwarded-Host": "aimm-dev.localhost:8505"},
        {"Sec-Fetch-Site": "cross-site"},
        {"Authorization": "Bearer fout"},
        {"Authorization": "Bearer"},
        {"Cookie": f"{SESSION_COOKIE}=9999999999.vervalst"},
        # Via een ingang (tailscale serve), ook met de lokale Host.
        {"X-Forwarded-For": "100.64.0.7"},
    ):
        assert client.get(_SECURITIES, headers=headers | rejected).status_code == 401

    body: dict[str, object] = {
        "company_name": security.company_name,
        "name": security.name,
        "isin": security.isin,
        "share_class": security.share_class,
        "listings": [],
    }
    mutation = headers | {"Origin": _ORIGIN}
    assert client.post(_SECURITIES, json=body, headers=mutation).status_code == 201
    other_origin = headers | {"Origin": "http://evil.localhost:8504"}
    assert client.post(_SECURITIES, json=body, headers=other_origin).status_code == 403
    assert client.post(_SECURITIES, content="{}", headers=mutation).status_code == 415


def test_private_origin_unlocks_with_a_secure_cookie_and_mutates() -> None:
    # Via HTTPS, zoals achter de ingang: alleen dan stuurt de client een Secure-cookie mee.
    client = TestClient(_app(private_origin=_PRIVATE_ORIGIN), base_url="https://testserver")

    def unlock(origin: str) -> tuple[int, str]:
        response = client.post(
            "/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": origin}
        )
        return response.status_code, response.headers.get("set-cookie", "").lower()

    status, cookie = unlock(_ORIGIN)
    assert status == 204
    assert "secure" not in cookie
    assert unlock("https://evil.example")[0] == 403
    assert _unlock(_client(), origin=_PRIVATE_ORIGIN) == 403
    status, cookie = unlock(_PRIVATE_ORIGIN)
    assert status == 204
    assert "; secure" in cookie

    # Wijzigen met de sessiecookie van de private origin: alleen met een toegestane Origin.
    path = f"{_SECURITIES}/{uuid4()}"
    for origin, expected in ((_PRIVATE_ORIGIN, 503), ("https://evil.example", 403)):
        response = client.patch(path, json={"name": "Ander"}, headers={"Origin": origin})
        assert response.status_code == expected


def test_private_origin_with_default_port_matches_the_browser_origin() -> None:
    client = TestClient(_app(private_origin="https://aimm.example.com:443"))
    assert _unlock(client, origin="https://aimm.example.com") == 204


def test_first_analysis_without_body_reaches_the_use_case() -> None:
    """Spec 36: zonder horizonkeuze (geen body) start de opdracht met 5 jaar; de Origin blijft
    verplicht en een meegestuurde body moet JSON zijn."""
    session = _client()
    assert _unlock(session) == 204
    path = f"{_SECURITIES}/{uuid4()}/eerste-analyse"
    assert session.post(path, headers={"Origin": _ORIGIN}).status_code == 503
    assert session.post(path).status_code == 403
    text = {"Origin": _ORIGIN, "Content-Type": "text/plain"}
    assert session.post(path, content='{"horizon": 3}', headers=text).status_code == 415
    # Aantoonbaar leeg (Content-Length 0) is weglating, ook met een ander Content-Type.
    form = {
        "Origin": _ORIGIN,
        "Content-Type": "application/x-www-form-urlencoded",
        "Content-Length": "0",
    }
    assert session.post(path, content=b"", headers=form).status_code == 503
    assert (
        session.post(path, content=b"", headers=form | {"Origin": "http://evil"}).status_code == 403
    )


def test_an_invalid_or_forged_credential_gives_401() -> None:
    client = _client()

    client.cookies.set(SESSION_COOKIE, "9999999999.vervalst")
    assert client.get(_SECURITIES).status_code == 401
    assert _unlock(client, key="b" * 64) == 401
    assert "set-cookie" not in client.post("/api/v1/auth/unlock", json={"key": "x"}).headers


def test_access_checks_precede_invalid_json() -> None:
    """Een kapotte body geeft pas 422 na toegang, Origin en mediatype (anders 401/403)."""
    client = _client()
    broken = {"Content-Type": "application/json", "Origin": _ORIGIN}
    evil = {**broken, "Origin": "http://evil.localhost:8504"}
    rename = f"{_SECURITIES}/{uuid4()}"

    for body in ("{", b"\xff"):  # onleesbare JSON en ongeldige UTF-8
        assert client.patch(rename, content=body, headers=broken).status_code == 401
        assert client.post("/api/v1/auth/unlock", content=body, headers=evil).status_code == 403
    # Ook routing verraadt zonder toegang niets: onbekend pad of methode geeft 401.
    assert client.get("/api/v1/onbekend").status_code == 401
    assert client.delete(_SECURITIES).status_code == 401
    assert _unlock(client) == 204
    assert client.patch(rename, content="{", headers=evil).status_code == 403
    assert client.patch(rename, content="{", headers=broken).status_code == 422
    assert client.post("/api/v1/auth/unlock", content="{", headers=broken).status_code == 422


def test_unlock_sets_strict_httponly_cookie_that_grants_access() -> None:
    client = _client()

    response = client.post("/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": _ORIGIN})

    assert response.status_code == 204
    assert response.headers["Cache-Control"] == "no-store"
    cookie = response.headers["set-cookie"].lower()
    for attribute in ("httponly", "samesite=strict", "path=/api/v1", "max-age=2592000"):
        assert attribute in cookie
    assert "secure" not in cookie  # http-origin; Secure volgt bij HTTPS
    assert _KEY not in response.headers["set-cookie"]
    assert client.get(_SECURITIES).status_code == 503


def test_unlock_needs_the_web_origin_and_json() -> None:
    client = _client()
    assert _unlock(client) == 204

    assert _unlock(client, origin="http://evil.localhost:8504") == 403
    form = client.post(
        "/api/v1/auth/unlock",
        content=f"key={_KEY}",
        headers={"Origin": _ORIGIN, "Content-Type": "application/x-www-form-urlencoded"},
    )
    assert form.status_code == 415
    assert client.get(_SECURITIES).status_code == 503  # een geweigerde unlock houdt de cookie


def test_invalid_unlock_body_never_reflects_the_key() -> None:
    client = _client()
    secret = "d" * 64
    bodies: list[object] = [{"key": [secret]}, [secret], [{"key": secret}], {secret: secret}]

    for body in bodies:
        response = client.post("/api/v1/auth/unlock", json=body, headers={"Origin": _ORIGIN})
        assert response.status_code == 422
        assert secret not in response.text
        assert response.json()["detail"]


def test_invalid_unicode_gives_401_or_422_instead_of_500() -> None:
    """Een losse surrogaat (geldige JSON, ongeldige Unicode) mag geen 500 geven."""
    client = _client()
    unlock = {"Content-Type": "application/json", "Origin": _ORIGIN}
    bearer = {"Content-Type": "application/json", "Authorization": f"Bearer {_KEY}"}
    rename = f"{_SECURITIES}/{uuid4()}"

    assert (
        client.post(
            "/api/v1/auth/unlock", content=b'{"key": "\\ud800"}', headers=unlock
        ).status_code
        == 401
    )
    assert client.patch(rename, content=b'"\\ud800"', headers=bearer).status_code == 422
    assert client.patch(rename, content=b'{"name": "\\ud800"}', headers=bearer).status_code == 422


def test_rotated_key_revokes_old_cookie_and_bearer() -> None:
    old = _client()
    assert _unlock(old) == 204
    rotated = _client(key="c" * 64)
    rotated.cookies = old.cookies

    assert rotated.get(_SECURITIES).status_code == 401
    assert rotated.get(_SECURITIES, headers={"Authorization": f"Bearer {_KEY}"}).status_code == 401
