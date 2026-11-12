"""Rapportage-identiteit tegen PostgreSQL: bevestigen, uniciteit, gelijktijdigheid en rollback.

Zoeken loopt via de route met een nep-GLEIF en nepregister; het telt de requests en
controleert dat er niets is opgeslagen.
"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import replace
from datetime import UTC, date, datetime
from threading import Barrier, BrokenBarrierError
from typing import Any
from urllib.error import URLError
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
from aimm.evidence.contracts import ReportingIdentifier
from aimm.securities.adapters.postgres import PostgresSecuritiesStore
from aimm.securities.contracts import (
    DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE,
    LISTING_HAS_PROVIDER_MESSAGE,
    SECURITY_HAS_PROVIDER_MESSAGE,
    DuplicateIdentityError,
    ProviderIdentifierInput,
    Security,
)

pytestmark = pytest.mark.integration

_KEY = "f" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_OTHER_LEI = "724500TEST0000000001"
# Ahold met de geldige EODHD-identifier op de tweede notering (Brussel).
AHOLD_EODHD_BRUSSELS = replace(
    AHOLD,
    listings=(
        AHOLD.listings[0],
        replace(
            AHOLD.listings[1],
            provider_identifiers=(ProviderIdentifierInput("eodhd", "AD.BR", date(2026, 1, 1)),),
        ),
    ),
)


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


def test_search_preselects_and_stores_nothing(test_database_url: str) -> None:
    fake = FakeServices()
    runtime, client = _setup(test_database_url, fake)
    security = use_cases.create_security(runtime.securities, AHOLD_EODHD_BRUSSELS)
    demo = use_cases.seed_demo_security(runtime.securities)
    before = _identifiers(test_database_url)
    path = f"/api/v1/securities/{security.id}/reporting-identity/search"

    response = client.get(path, params={"q": "Ahold Delhaize"}, headers=_HEADERS)

    assert response.status_code == 200, response.text
    body = response.json()
    assert len(fake.urls) == 3
    assert body["candidates"][0]["identifier"] == {"provider": "esef", "code": AHOLD_LEI}
    assert body["preselected"] == {"provider": "esef", "code": AHOLD_LEI}
    # Twee noteringen: voorgeselecteerd is die met de geldige EODHD-identifier.
    assert body["preselected_listing_id"] == str(_listing(security, "XBRU"))
    assert [listing["existing_code"] for listing in body["listings"]] == [None, None]
    assert _identifiers(test_database_url) == before

    for params, url in [
        ({"q": " a "}, path),
        ({"q": "Ahold"}, path.replace(str(security.id), str(demo.id))),
    ]:
        refused = client.get(url, params=params, headers=_HEADERS)
        assert refused.status_code == 422
    assert "geen ISIN" in refused.json()["detail"]
    assert len(fake.urls) == 3

    fake.error = URLError("dns")
    unreachable = client.get(path, params={"q": "Ahold Delhaize"}, headers=_HEADERS)
    assert unreachable.status_code == 503
    assert "niet bereikbaar" in unreachable.json()["detail"]
    runtime.dispose()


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
    # Een tweede LEI op dezelfde notering: 409.
    second = _confirm(client, security, "XBRU", _OTHER_LEI)
    assert (second.status_code, second.json()["detail"]) == (409, LISTING_HAS_PROVIDER_MESSAGE)
    # Elke LEI op een andere notering: het effect heeft er al een, dus 409.
    for code in (AHOLD_LEI, _OTHER_LEI):
        elsewhere = _confirm(client, security, "XAMS", code)
        assert (elsewhere.status_code, elsewhere.json()["detail"]) == (
            409,
            SECURITY_HAS_PROVIDER_MESSAGE,
        )
    assert sorted(_identifiers(test_database_url)) == sorted([*before, added])
    runtime.dispose()


@pytest.mark.parametrize(
    ("valid_from", "valid_until"),
    [(date(2024, 1, 1), date(2024, 12, 31)), (date(2099, 1, 1), None)],
    ids=["expired", "future"],
)
def test_reconfirming_a_code_not_valid_today_is_refused(
    test_database_url: str, valid_from: date, valid_until: date | None
) -> None:
    existing = ProviderIdentifierInput("esef", AHOLD_LEI, valid_from, valid_until)
    with_existing = replace(
        AHOLD,
        listings=(
            replace(AHOLD.listings[0], provider_identifiers=(existing,)),
            AHOLD.listings[1],
        ),
    )
    runtime, client = _setup(test_database_url)
    security = use_cases.create_security(runtime.securities, with_existing)
    before = _identifiers(test_database_url)

    response = _confirm(client, security, with_existing.listings[0].exchange, AHOLD_LEI)

    assert (response.status_code, response.json()["detail"]) == (
        409,
        DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE,
    )
    assert _identifiers(test_database_url) == before
    runtime.dispose()


@pytest.mark.parametrize(
    ("other_listing", "refusal"),
    [(0, LISTING_HAS_PROVIDER_MESSAGE), (1, SECURITY_HAS_PROVIDER_MESSAGE)],
    ids=["same-listing", "other-listing"],
)
def test_concurrent_confirmations_leave_one(
    test_database_url: str, monkeypatch: pytest.MonkeyPatch, other_listing: int, refusal: str
) -> None:
    runtime, _ = _setup(test_database_url)
    security = use_cases.create_security(runtime.securities, AHOLD)
    # Wacht na de controle op het effect, vóór de write, op de andere bevestiging. Zonder
    # vergrendeling passeren zo beide de controle en schrijven beide. Met vergrendeling
    # wacht de tweede op de lock: de barrière verloopt en de eerste gaat alleen verder.
    # Dat geldt op dezelfde notering en op twee noteringen van één effect.
    both_checked = Barrier(2)
    exists = PostgresSecuritiesStore.provider_identifier_exists

    def synchronized(store: PostgresSecuritiesStore, provider: str, code: str) -> bool:
        with suppress(BrokenBarrierError):
            both_checked.wait(timeout=2)
        return exists(store, provider, code)

    monkeypatch.setattr(PostgresSecuritiesStore, "provider_identifier_exists", synchronized)

    def confirm(code: str, listing: int) -> str:
        try:
            use_cases.confirm_reporting_identity(
                runtime.securities,
                runtime.reporting,
                security.id,
                listing_id=security.listings[listing].id,
                identifier=ReportingIdentifier("esef", code),
                today=date(2026, 11, 8),
            )
        except DuplicateIdentityError as error:
            return str(error)
        return "ok"

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = sorted(executor.map(confirm, [AHOLD_LEI, _OTHER_LEI], [0, other_listing]))
        assert results == sorted(["ok", refusal])
        esef = [row for row in _identifiers(test_database_url) if row[1] == "esef"]
        assert len(esef) == 1
    finally:
        runtime.dispose()


def test_a_failure_before_the_commit_leaves_the_start_and_reports_no_success(
    test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime, client = _setup(test_database_url)
    security = use_cases.create_security(runtime.securities, AHOLD)
    before = _identifiers(test_database_url)
    add = PostgresSecuritiesStore.add_provider_identifier

    def add_then_fail(
        store: PostgresSecuritiesStore,
        identifier_id: UUID,
        listing_id: UUID,
        identifier: ProviderIdentifierInput,
    ) -> None:
        add(store, identifier_id, listing_id, identifier)
        raise RuntimeError("opslag faalt vóór de commit")

    monkeypatch.setattr(PostgresSecuritiesStore, "add_provider_identifier", add_then_fail)

    response = _confirm(client, security, "XAMS", AHOLD_LEI)

    assert response.status_code == 500
    assert _identifiers(test_database_url) == before
    runtime.dispose()
