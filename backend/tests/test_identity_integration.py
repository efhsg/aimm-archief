"""Opslag, API, uniciteit, rollback en migratiebehoud tegen PostgreSQL."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import date
from decimal import Decimal
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.encoders import jsonable_encoder
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.securities.adapters.postgres import PostgresSecuritiesStore
from aimm.securities.contracts import (
    DUPLICATE_ISIN_MESSAGE,
    DUPLICATE_LISTING_MESSAGE,
    DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE,
    DuplicateIdentityError,
    ProviderIdentifierInput,
)

pytestmark = pytest.mark.integration


def test_api_identity_and_rejections_leave_no_partial_writes(test_database_url: str) -> None:
    runtime = Runtime(Settings(database_url=test_database_url))
    auth = AuthSettings(api_key=SecretStr("a" * 64), web_origin="http://example.localhost:8505")
    headers = {"Authorization": f"Bearer {'a' * 64}"}
    path = "/api/v1/securities"
    with TestClient(build_app(runtime, auth)) as client:
        ahold_response = client.post(path, json=jsonable_encoder(asdict(AHOLD)), headers=headers)
        assert ahold_response.status_code == 201
        ahold = ahold_response.json()
        asml_response = client.post(path, json=jsonable_encoder(asdict(ASML)), headers=headers)
        assert asml_response.status_code == 201
        asml = asml_response.json()
        assert ahold["id"] != asml["id"]
        assert ahold["company_id"] != asml["company_id"]
        assert len(ahold["listings"]) == 2
        assert {listing["exchange"] for listing in ahold["listings"]} == {"XAMS", "XBRU"}
        for expected in (ahold, asml):
            assert client.get(f"{path}/{expected['id']}", headers=headers).json() == expected
        assert client.get(f"{path}/{uuid4()}", headers=headers).status_code == 404
        baseline = client.get(path, headers=headers).json()
        cases = [
            (AHOLD, 409, DUPLICATE_ISIN_MESSAGE),
            (replace(ASML, isin="NL0010273216"), 422, "controlecijfer"),
            (replace(ASML, listings=(replace(ASML.listings[0], currency="ZZZ"),)), 422, "ISO 4217"),
            (
                replace(
                    ASML,
                    isin="GB0002634946",
                    listings=(
                        replace(
                            ASML.listings[0],
                            symbol="TEST",
                            provider_identifiers=(
                                ProviderIdentifierInput("VOORBEELD", "AD.AS", date(2026, 1, 1)),
                            ),
                        ),
                    ),
                ),
                409,
                DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE,
            ),
            (replace(ASML, isin="GB0002634946"), 409, DUPLICATE_LISTING_MESSAGE),
        ]
        for request, status, message in cases:
            response = client.post(path, json=jsonable_encoder(asdict(request)), headers=headers)
            assert response.status_code == status, response.text
            assert message.casefold() in response.json()["detail"].casefold()
            if status == 409:
                assert response.json()["detail"] == message
            assert client.get(path, headers=headers).json() == baseline
    engine = create_engine(test_database_url, hide_parameters=True)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM securities.companies")).scalar() == 2
    engine.dispose()


def test_concurrent_duplicate_isin_is_explained_and_atomic(
    test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime = Runtime(Settings(database_url=test_database_url))
    # Beide aanvragen moeten de controles vooraf afronden vóór de eerste write.
    # Het conflict komt zo gegarandeerd uit PostgreSQL en niet uit de preflight.
    before_write = Barrier(2)
    add_company = PostgresSecuritiesStore.add_company

    def synchronized_add_company(
        store: PostgresSecuritiesStore, company_id: UUID, name: str, seed_key: str | None
    ) -> None:
        before_write.wait(timeout=10)
        add_company(store, company_id, name, seed_key)

    monkeypatch.setattr(PostgresSecuritiesStore, "add_company", synchronized_add_company)

    def create() -> str:
        try:
            return str(use_cases.create_security(runtime.securities, AHOLD).id)
        except DuplicateIdentityError as error:
            return str(error)

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: create(), range(2)))
        assert results.count(DUPLICATE_ISIN_MESSAGE) == 1
        assert len(use_cases.list_securities(runtime.securities)) == 1
    finally:
        runtime.dispose()


@pytest.mark.parametrize("test_database_url", ["0003"], indirect=True)
def test_forward_migration_preserves_existing_fictitious_identity(test_database_url: str) -> None:
    engine = create_engine(test_database_url, hide_parameters=True)
    company_id, security_id, listing_id = uuid4(), uuid4(), uuid4()
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO securities.companies VALUES (:id, 'Demo', 'aimm-demo')"),
            {"id": company_id},
        )
        connection.execute(
            text("INSERT INTO securities.securities VALUES (:id, :company, 'Bewaard', true)"),
            {"id": security_id, "company": company_id},
        )
        connection.execute(
            text(
                "INSERT INTO securities.listings VALUES "
                "(:id, :security, 'DEMO', 'AIMM-DEMO', 'EUR')"
            ),
            {"id": listing_id, "security": security_id},
        )
    command.upgrade(Config("alembic.ini"), "head")
    command.upgrade(Config("alembic.ini"), "head")
    with engine.connect() as connection:
        names = connection.scalars(
            text(
                "SELECT conname FROM pg_constraint "
                "WHERE conrelid = 'securities.provider_identifiers'::regclass AND contype = 'c'"
            )
        ).all()
        assert names == ["ck_provider_identifiers_validity"]
    engine.dispose()
    runtime = Runtime(Settings(database_url=test_database_url))
    try:
        security = use_cases.seed_demo_security(runtime.securities)
        assert security.id == security_id
        assert security.company_id == company_id
        assert security.name == "Bewaard"
        assert security.isin is None
        assert security.listings[0].id == listing_id
        assert security.listings[0].quote_unit == Decimal(1)
        assert security.listings[0].provider_identifiers == ()
        assert use_cases.create_security(runtime.securities, ASML).isin == ASML.isin
    finally:
        runtime.dispose()


@pytest.mark.parametrize("stored", ["Gewone aandelen", "", None])
def test_existing_share_class_outside_the_choices_stays_readable(
    test_database_url: str, stored: str | None
) -> None:
    runtime = Runtime(Settings(database_url=test_database_url))
    auth = AuthSettings(api_key=SecretStr("a" * 64), web_origin="http://example.localhost:8505")
    headers = {"Authorization": f"Bearer {'a' * 64}"}
    try:
        security_id = use_cases.create_security(runtime.securities, ASML).id
        engine = create_engine(test_database_url, hide_parameters=True)
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE securities.securities SET share_class = :value WHERE id = :id"),
                {"value": stored, "id": security_id},
            )
        engine.dispose()
        with TestClient(build_app(runtime, auth)) as client:
            detail = client.get(f"/api/v1/securities/{security_id}", headers=headers)
            assert detail.status_code == 200
            assert detail.json()["share_class"] == stored
            listing = client.get("/api/v1/securities", headers=headers).json()
            assert [item["share_class"] for item in listing] == [stored]
    finally:
        runtime.dispose()
