"""Toegangsgrens zonder PostgreSQL: sleutel, cookie en Origin per route; geen geheim in fouten.

Een request dat de toegangscontrole passeert, eindigt hier in 503: de database is
onbereikbaar. Zo blijkt dat de controle vóór de use-case zit.
"""

from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr

from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import SESSION_COOKIE, build_app

# Poort 1 op localhost weigert direct: een onbereikbare database zonder wachttijd.
_UNREACHABLE = Settings(database_url="postgresql+psycopg://aimm:geheim-wachtwoord@127.0.0.1:1/aimm")
_KEY = "a" * 64
_ORIGIN = "http://aimm-dev.localhost:8504"
_SECURITIES = "/api/v1/securities"


def _client(key: str = _KEY) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(key), web_origin=_ORIGIN)
    return TestClient(build_app(Runtime(_UNREACHABLE), auth))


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


def test_without_valid_key_or_cookie_every_route_gives_401() -> None:
    client = _client()

    assert client.get(_SECURITIES).status_code == 401
    assert client.get(_SECURITIES, headers={"Authorization": "Bearer fout"}).status_code == 401
    client.cookies.set(SESSION_COOKIE, "9999999999.vervalst")
    assert client.get(_SECURITIES).status_code == 401
    assert client.post("/api/v1/auth/lock", headers={"Origin": _ORIGIN}).status_code == 401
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


def test_cookie_requests_from_a_foreign_origin_or_without_json_cannot_mutate() -> None:
    client = _client()
    assert _unlock(client) == 204

    assert _unlock(client, origin="http://evil.localhost:8504") == 403
    foreign = client.post("/api/v1/auth/lock", headers={"Origin": "http://evil.localhost:8504"})
    assert foreign.status_code == 403
    assert client.post("/api/v1/auth/lock").status_code == 403  # zonder Origin
    form = client.post(
        "/api/v1/auth/unlock",
        content=f"key={_KEY}",
        headers={"Origin": _ORIGIN, "Content-Type": "application/x-www-form-urlencoded"},
    )
    assert form.status_code == 415
    rename = f"{_SECURITIES}/{uuid4()}"
    evil = {"Origin": "http://evil.localhost:8504"}
    assert client.patch(rename, json={"name": "Nieuw"}, headers=evil).status_code == 403
    text = {"Origin": _ORIGIN, "Content-Type": "text/plain"}
    assert client.patch(rename, content='{"name": "Nieuw"}', headers=text).status_code == 415
    # Met origin en JSON komt de PATCH door de toegangscontrole (en faalt op de database).
    assert (
        client.patch(rename, json={"name": "Nieuw"}, headers={"Origin": _ORIGIN}).status_code == 503
    )
    assert client.get(_SECURITIES).status_code == 503  # cookie nog geldig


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


def test_create_requires_browser_origin_and_json_before_identity_validation() -> None:
    client = _client()
    body = {
        "company_name": "Voorbeeld",
        "name": "Voorbeeld",
        "isin": "NL0011794038",  # Fout controlecijfer; mag geen database nodig hebben.
        "share_class": "Gewoon",
        "listings": [{"exchange": "XAMS", "symbol": "TEST", "currency": "EUR", "quote_unit": "1"}],
    }
    assert client.post(_SECURITIES, json=body).status_code == 401
    assert _unlock(client) == 204
    assert client.post(_SECURITIES, json=body).status_code == 403
    assert (
        client.post(_SECURITIES, json=body, headers={"Origin": "http://evil.localhost"}).status_code
        == 403
    )
    assert (
        client.post(
            _SECURITIES,
            content="{}",
            headers={
                "Origin": _ORIGIN,
                "Content-Type": "text/plain",
            },
        ).status_code
        == 415
    )
    response = client.post(_SECURITIES, json=body, headers={"Origin": _ORIGIN})
    assert response.status_code == 422
    assert "controlecijfer" in response.json()["detail"]


def test_documents_need_access_and_the_web_origin_like_other_routes() -> None:
    client = _client()
    documents = f"{_SECURITIES}/{uuid4()}/documents"
    upload = f"{documents}?filename=a.pdf&source_type=jaarverslag"
    pdf = {"Origin": _ORIGIN, "Content-Type": "application/pdf"}

    assert client.get(documents).status_code == 401
    assert client.get(f"{documents}/{uuid4()}").status_code == 401
    assert client.post(upload, content=b"%PDF-1", headers=pdf).status_code == 401
    assert _unlock(client) == 204
    evil = {**pdf, "Origin": "http://evil.localhost:8504"}
    assert client.post(upload, content=b"%PDF-1", headers=evil).status_code == 403
    no_origin = {"Content-Type": "application/pdf"}
    assert client.post(upload, content=b"%PDF-1", headers=no_origin).status_code == 403
    # Met sessie en Origin komt de upload door de toegangscontrole (en faalt op de database).
    assert client.post(upload, content=b"%PDF-1", headers=pdf).status_code == 503
    # Verwijderen heeft geen body: alleen de Origin telt, geen JSON-mediatype.
    document = f"{documents}/{uuid4()}"
    assert (
        client.delete(document, headers={"Origin": "http://evil.localhost:8504"}).status_code == 403
    )
    assert client.delete(document).status_code == 403
    assert client.delete(document, headers={"Origin": _ORIGIN}).status_code == 503


def test_import_and_calendar_access_before_use_cases() -> None:
    client = _client()
    base = f"{_SECURITIES}/{uuid4()}"
    for path in ("/imports/eodhd/eod", "/imports/esef", "/fiscal-calendar"):
        assert client.post(base + path).status_code == 401
        assert client.post(base + path, headers={"Authorization": "Bearer fout"}).status_code == 401
    assert client.get(base + "/reports").status_code == 401
    assert client.get(base + "/fiscal-calendar").status_code == 401
    assert _unlock(client) == 204
    for path in ("/imports/eodhd/eod", "/imports/esef", "/fiscal-calendar"):
        assert client.post(base + path).status_code == 403
        assert client.post(base + path, headers={"Origin": "http://evil.test"}).status_code == 403
    assert (
        client.post(
            base + "/fiscal-calendar",
            content="{}",
            headers={"Origin": _ORIGIN, "Content-Type": "text/plain"},
        ).status_code
        == 415
    )
    # Zonder body en mediatype gaan importrequests met geldige Origin door naar de use-case.
    for path in ("/imports/eodhd/eod", "/imports/esef"):
        assert client.post(base + path, headers={"Origin": _ORIGIN}).status_code == 503
