"""Fouten aan de HTTP-grens wanneer de database onbereikbaar is; geen PostgreSQL nodig."""

from fastapi.testclient import TestClient

from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.http import build_app

# Poort 1 op localhost weigert direct: een onbereikbare database zonder wachttijd.
_UNREACHABLE = Settings(database_url="postgresql+psycopg://aimm:geheim-wachtwoord@127.0.0.1:1/aimm")


def test_unavailable_database_gives_503_without_internal_details() -> None:
    client = TestClient(build_app(Runtime(_UNREACHABLE)))

    response = client.get("/api/v1/securities")

    assert response.status_code == 503
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert "geheim-wachtwoord" not in response.text
    assert "SELECT" not in response.text
    assert client.get("/health/ready").status_code == 503
    assert client.get("/health/live").status_code == 200
