"""Unieke identiteit tegen PostgreSQL: een weigering of gelijktijdig duplicaat schrijft niets
half, en migratie behoudt bestaande gegevens."""

from dataclasses import asdict
from decimal import Decimal
from typing import Any
from uuid import uuid4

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
from aimm.securities.contracts import CreateSecurity

pytestmark = pytest.mark.integration


def _create_body(request: CreateSecurity) -> dict[str, Any]:
    body: dict[str, Any] = jsonable_encoder(asdict(request))
    for listing in body["listings"]:
        for identifier in listing["provider_identifiers"]:
            del identifier["legal_name"]
    return body


def test_api_identity_and_rejections_leave_no_partial_writes(test_database_url: str) -> None:
    runtime = Runtime(Settings(database_url=test_database_url))
    auth = AuthSettings(api_key=SecretStr("a" * 64), web_origin="http://example.localhost:8505")
    headers = {"Authorization": f"Bearer {'a' * 64}"}
    path = "/api/v1/securities"
    with TestClient(build_app(runtime, auth)) as client:
        ahold_response = client.post(path, json=_create_body(AHOLD), headers=headers)
        assert ahold_response.status_code == 201, ahold_response.text
        ahold = ahold_response.json()
        asml_response = client.post(path, json=_create_body(ASML), headers=headers)
        assert asml_response.status_code == 201
        asml = asml_response.json()
        assert ahold["id"] != asml["id"]
        assert ahold["company_id"] != asml["company_id"]
        assert len(ahold["listings"]) == 2
        assert {listing["exchange"] for listing in ahold["listings"]} == {"XAMS", "XBRU"}
        for expected in (ahold, asml):
            assert client.get(f"{path}/{expected['id']}", headers=headers).json() == expected
        baseline = client.get(path, headers=headers).json()
        cases = [(AHOLD, 409, "ISIN")]
        for request, status, message in cases:
            response = client.post(path, json=_create_body(request), headers=headers)
            assert response.status_code == status, response.text
            # De fout noemt de regel die gold met één kenmerkend woord.
            assert message.casefold() in response.json()["detail"].casefold()
            assert client.get(path, headers=headers).json() == baseline
    engine = create_engine(test_database_url, hide_parameters=True)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM securities.companies")).scalar() == 2
    engine.dispose()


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
