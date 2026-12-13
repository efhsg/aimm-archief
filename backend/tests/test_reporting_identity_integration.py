"""Rapportage-identiteit tegen PostgreSQL: zoeken, vaststellen en bevestigen.

Zoeken loopt via de route met een nep-GLEIF en nepregister; het telt de requests en
controleert dat er niets is opgeslagen.
"""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_evidence_integration import FakeEodhd
from test_reporting_identity import AHOLD_LEI, EIGHT, FakeServices, gleif_record
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.esef import EsefSource
from aimm.securities.contracts import (
    CreateSecurity,
    ListingInput,
    ProviderIdentifierInput,
    Security,
)

pytestmark = pytest.mark.integration

_KEY = "f" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_OTHER_LEI = "724500TEST0000000001"
_LEGAL_NAME = "Koninklijke Ahold Delhaize N.V."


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


def _confirm(
    client: TestClient,
    security: Security,
    exchange: str,
    code: str,
    *,
    legal_name: str | None = None,
) -> Any:
    listing_id = str(_listing(security, exchange))
    return client.post(
        f"/api/v1/securities/{security.id}/reporting-identity",
        json={"listing_id": listing_id, "provider": "esef", "code": code, "legal_name": legal_name},
        headers=_HEADERS,
    )


def test_confirm_sets_the_identifier_on_the_chosen_listing_only(test_database_url: str) -> None:
    runtime, client = _setup(test_database_url)
    security = use_cases.create_security(runtime.securities, AHOLD)
    before = _identifiers(test_database_url)

    response = _confirm(client, security, "XBRU", AHOLD_LEI, legal_name=_LEGAL_NAME)

    assert response.status_code == 200, response.text
    today = datetime.now(UTC).date()
    added = (_listing(security, "XBRU"), "esef", AHOLD_LEI, today, None)
    assert sorted(_identifiers(test_database_url)) == sorted([*before, added])
    saved = {listing["exchange"]: listing for listing in response.json()["listings"]}
    assert [i["code"] for i in saved["XBRU"]["provider_identifiers"]] == [AHOLD_LEI]
    assert saved["XBRU"]["provider_identifiers"][0]["legal_name"] == _LEGAL_NAME
    assert [i["code"] for i in saved["XAMS"]["provider_identifiers"]] == ["AD.AS"]

    # Dezelfde bevestiging opnieuw voegt niets toe.
    assert _confirm(client, security, "XBRU", AHOLD_LEI).status_code == 200
    persisted = use_cases.get_security(runtime.securities, security.id)
    assert any(
        identifier.legal_name == _LEGAL_NAME
        for listing in persisted.listings
        for identifier in listing.provider_identifiers
    )
    # Een tweede LEI op dezelfde notering: 409, niets vervangen.
    second = _confirm(client, security, "XBRU", _OTHER_LEI)
    assert second.status_code == 409
    assert "vervangen" in second.json()["detail"]
    assert sorted(_identifiers(test_database_url)) == sorted([*before, added])
    runtime.dispose()


def _reporting_path(security: Security) -> str:
    return f"/api/v1/securities/{security.id}/reporting-identity"


@pytest.mark.parametrize("automatic", [True, False], ids=["establish", "confirm"])
def test_volvo_shares_can_confirm_the_same_lei(test_database_url: str, automatic: bool) -> None:
    lei, name = "549300HGV012CNC8JD22", "AB Volvo"
    fake = FakeServices([gleif_record(lei, name)], linked=(lei,), registered=(lei,))
    runtime, client = _setup(test_database_url, fake)
    quotes = FakeEodhd()
    runtime.importer = EodhdClient("synthetisch", "http://eodhd.test/api", quotes)
    now = datetime.now(UTC)
    try:
        for share_class, isin in (("Klasse A", "SE0000115420"), ("Klasse B", "SE0000115446")):
            letter = share_class[-1]
            eodhd = f"VOLV-{letter}.ST"
            listing = ListingInput(
                "XSTO",
                f"VOLV {letter}",
                "SEK",
                Decimal(1),
                (ProviderIdentifierInput("eodhd", eodhd, now.date()),),
            )
            security = use_cases.create_security(
                runtime.securities,
                CreateSecurity(name, f"Volvo {letter}", isin, share_class, (listing,)),
            )
            if automatic:
                response = client.post(f"{_reporting_path(security)}/establish", headers=_HEADERS)
                assert response.status_code == 200, response.text
                assert response.json()["status"] == "confirmed"
            else:
                response = _confirm(client, security, "XSTO", lei, legal_name=name)
                assert response.status_code == 200, response.text

            saved = use_cases.get_security(runtime.securities, security.id)
            identity = next(
                i for i in saved.listings[0].provider_identifiers if i.provider == "esef"
            )
            assert (identity.code, identity.legal_name) == (lei, name)
            imported = client.post(
                f"/api/v1/securities/{security.id}/imports/eodhd/eod", headers=_HEADERS
            )
            assert imported.status_code == 200, imported.text
            success = imported.json()["last_success"]
            assert success["listing_id"] == str(security.listings[0].id)
            assert success["provider_code"] == eodhd
            assert f"/eod/{eodhd}?" in quotes.urls[-2]
            assert f"/splits/{eodhd}?" in quotes.urls[-1]

        assert len(fake.urls) == (6 if automatic else 0)
        assert len(quotes.urls) == 4
    finally:
        runtime.dispose()


def test_establish_confirms_the_preselected_identity_and_listing(test_database_url: str) -> None:
    fake = FakeServices()
    runtime, client = _setup(test_database_url, fake)
    amsterdam, brussels = AHOLD.listings
    with_eodhd = replace(
        AHOLD,
        listings=(
            amsterdam,
            replace(
                brussels,
                exchange="XLON",
                provider_identifiers=(ProviderIdentifierInput("eodhd", "AD.BR", date(2026, 1, 1)),),
            ),
        ),
    )
    security = use_cases.create_security(runtime.securities, with_eodhd)

    response = client.post(f"{_reporting_path(security)}/establish", headers=_HEADERS)

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "confirmed"
    assert response.json()["security"]["esef_applicable"] is True
    assert len(fake.urls) == 3
    saved = use_cases.get_security(runtime.securities, security.id)
    identities = [
        (listing.exchange, identifier.code, identifier.legal_name)
        for listing in saved.listings
        for identifier in listing.provider_identifiers
        if identifier.provider == "esef"
    ]
    assert identities == [("XLON", AHOLD_LEI, _LEGAL_NAME)]
    assert saved.without_esef_on is None
    runtime.dispose()


@pytest.mark.parametrize(("candidates", "linked"), [(EIGHT, (AHOLD_LEI,)), (EIGHT, ()), ([], ())])
def test_establish_records_without_esef_when_no_candidate_has_reports(
    test_database_url: str, candidates: list[dict[str, Any]], linked: tuple[str, ...]
) -> None:
    runtime, client = _setup(test_database_url, FakeServices(candidates, linked, ()))
    security = use_cases.create_security(runtime.securities, AHOLD)

    response = client.post(f"{_reporting_path(security)}/establish", headers=_HEADERS)

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "without_esef"
    saved = use_cases.get_security(runtime.securities, security.id)
    assert saved.without_esef_on == datetime.now(UTC).date()
    assert saved.listings == security.listings
    runtime.dispose()


def test_establish_records_without_esef_for_candidates_without_isin_link(
    test_database_url: str,
) -> None:
    runtime, client = _setup(test_database_url, FakeServices(linked=()))
    security = use_cases.create_security(runtime.securities, AHOLD)

    response = client.post(f"{_reporting_path(security)}/establish", headers=_HEADERS)

    assert response.status_code == 200, response.text
    today = datetime.now(UTC).date()
    assert response.json()["status"] == "without_esef"
    assert response.json()["security"]["without_esef_on"] == today.isoformat()
    saved = use_cases.get_security(runtime.securities, security.id)
    assert saved.without_esef_on == today
    assert saved.listings == security.listings
    runtime.dispose()


@pytest.mark.parametrize("route", ["establish", "without-esef"])
def test_existing_identity_blocks_decision_without_register_request(
    test_database_url: str, route: str
) -> None:
    fake = FakeServices()
    runtime, client = _setup(test_database_url, fake)
    security = use_cases.create_security(runtime.securities, AHOLD)
    assert _confirm(client, security, "XBRU", AHOLD_LEI).status_code == 200
    before = use_cases.get_security(runtime.securities, security.id)

    response = client.post(f"{_reporting_path(security)}/{route}", headers=_HEADERS)

    assert response.status_code == 409, response.text
    assert not fake.urls
    assert use_cases.get_security(runtime.securities, security.id) == before
    runtime.dispose()


@pytest.mark.parametrize(
    ("route", "isin"), [("without-esef", AHOLD.isin), ("establish", "US0378331005")]
)
def test_without_esef_records_date_without_register_request(
    test_database_url: str, route: str, isin: str
) -> None:
    fake = FakeServices()
    runtime, client = _setup(test_database_url, fake)
    security = use_cases.create_security(runtime.securities, replace(AHOLD, isin=isin))

    response = client.post(f"{_reporting_path(security)}/{route}", headers=_HEADERS)

    assert response.status_code == 200, response.text
    body = response.json()
    if route == "establish":
        assert body["status"] == "without_esef"
        body = body["security"]
        assert body["esef_applicable"] is False
    today = datetime.now(UTC).date()
    assert body["without_esef_on"] == today.isoformat()
    assert not fake.urls
    saved = use_cases.get_security(runtime.securities, security.id)
    assert saved.without_esef_on == today
    assert saved.listings == security.listings
    runtime.dispose()
