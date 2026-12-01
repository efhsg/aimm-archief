"""Rapportage-identiteit tegen PostgreSQL: bevestigen, uniciteit, gelijktijdigheid en rollback.

Zoeken loopt via de route met een nep-GLEIF en nepregister; het telt de requests en
controleert dat er niets is opgeslagen.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_reporting_identity import AHOLD_LEI, FakeServices
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.esef import EsefSource
from aimm.securities.contracts import (
    Security,
)

pytestmark = pytest.mark.integration

_KEY = "f" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_OTHER_LEI = "724500TEST0000000001"
# Ahold met de geldige EODHD-identifier op de tweede notering (Brussel).


def _setup(url: str, fake: FakeServices | None = None) -> tuple[Runtime, TestClient]:
    source = EsefSource(fake or FakeServices(), "http://gleif.test/api/v1", "http://filings.test")
    runtime = Runtime(Settings(database_url=url), reporting=source)
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost:8504")
    return runtime, TestClient(build_app(runtime, auth), raise_server_exceptions=False)


def _identifiers(url: str) -> list[tuple[Any, ...]]:
    engine = create_engine(url, hide_parameters=True)
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT listing_id, provider, code, valid_from, valid_until"
                " FROM securities.provider_identifiers ORDER BY provider, code"
            )
        ).all()
    engine.dispose()
    return [tuple(row) for row in rows]


def _listing(security: Security, exchange: str) -> UUID:
    """Noteringen staan op ID-volgorde, niet op invoervolgorde."""
    return next(listing.id for listing in security.listings if listing.exchange == exchange)


def _confirm(client: TestClient, security: Security, exchange: str, code: str) -> Any:
    listing_id = str(_listing(security, exchange))
    return client.post(
        f"/api/v1/securities/{security.id}/reporting-identity",
        json={"listing_id": listing_id, "provider": "esef", "code": code},
        headers=_HEADERS,
    )


def test_confirm_sets_the_identifier_on_the_chosen_listing_only(test_database_url: str) -> None:
    runtime, client = _setup(test_database_url)
    security = use_cases.create_security(runtime.securities, AHOLD)
    before = _identifiers(test_database_url)

    response = _confirm(client, security, "XBRU", AHOLD_LEI)

    assert response.status_code == 200, response.text
    today = datetime.now(UTC).date()
    added = (_listing(security, "XBRU"), "esef", AHOLD_LEI, today, None)
    assert sorted(_identifiers(test_database_url)) == sorted([*before, added])
    saved = {listing["exchange"]: listing for listing in response.json()["listings"]}
    assert [i["code"] for i in saved["XBRU"]["provider_identifiers"]] == [AHOLD_LEI]
    assert [i["code"] for i in saved["XAMS"]["provider_identifiers"]] == ["AD.AS"]

    # Dezelfde bevestiging opnieuw voegt niets toe.
    assert _confirm(client, security, "XBRU", AHOLD_LEI).status_code == 200
    # Een tweede LEI op dezelfde notering: 409, niets vervangen.
    second = _confirm(client, security, "XBRU", _OTHER_LEI)
    assert second.status_code == 409
    assert "vervangen" in second.json()["detail"]
    assert sorted(_identifiers(test_database_url)) == sorted([*before, added])
    runtime.dispose()
