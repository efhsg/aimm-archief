"""10-K-aanvulling via de dossierroute tot en met een opgeslagen, volledig snapshot."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from test_evidence_integration import FakeEodhd, _security
from test_evidence_normalization import fundamentals_payload
from test_import_http_integration import _SECRET, client
from test_sec_feiten import ACCESSION, PRETAX, companyfacts, fact
from test_waarneming_integration import _upload

from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.use_cases import create_security
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.api import Evidence
from aimm.evidence.contracts import ProviderRequest, ProviderResponse
from aimm.securities.contracts import CreateSecurity, ListingInput, ProviderIdentifierInput

pytestmark = pytest.mark.integration
_DATE = "2026-03-01"
_EXPECTED = {
    "resultaat_voor_belasting": 4_264_000_000,
    "minderheidsbelangen": 17_000_000,
    "leasebetalingen": 345_000_000,
    "voorraden": 0,
    "kortlopende_beleggingen": 0,
    "betaalde_rente_buiten_cfo": 0,
}


@pytest.fixture
def dossier(test_database_url: str, tmp_path: Path) -> Iterator[tuple[Runtime, FakeEodhd]]:
    eodhd = FakeEodhd()
    runtime = Runtime(
        Settings(database_url=test_database_url, documents_dir=tmp_path),
        importer=EodhdClient(_SECRET, "http://fake/api", eodhd),
    )
    yield runtime, eodhd
    runtime.dispose()


def _fundamentals(*, cik: str | None, inventory: int | None, currency: str = "EUR") -> bytes:
    payload = fundamentals_payload(
        ["2021-12-31", "2022-12-31", "2023-12-31", "2024-12-31", "2025-12-31"],
        ["2025-12-31"],
    )
    eodhd_year = payload["Financials"]["Balance_Sheet"]["yearly"]["2025-12-31"]
    eodhd_year["inventory"] = inventory
    eodhd_year["shortTermInvestments"] = None
    payload["General"]["CIK"] = cik
    return json.dumps(payload).replace('"EUR"', json.dumps(currency)).encode()


def _rows(body: dict[str, Any]) -> dict[str, Any]:
    return {row["concept"]: row for row in body["rows"] if row["period_label"] == "2025"}


def test_sec_vult_fiserv_aan_tot_een_volledig_snapshot(  # noqa: PLR0915 — één dossier door de hele keten
    dossier: tuple[Runtime, FakeEodhd],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runtime, eodhd = dossier
    http = client(runtime)
    security_id = create_security(
        runtime.securities,
        CreateSecurity(
            "Fiserv, Inc.",
            "Fiserv",
            "US3377381088",
            "Gewoon",
            (
                ListingInput(
                    "XNAS",
                    "FISV",
                    "USD",
                    Decimal(1),
                    (ProviderIdentifierInput("eodhd", "FISV.US", date(2020, 1, 1)),),
                ),
            ),
        ),
    ).id
    base = f"/api/v1/securities/{security_id}"
    eodhd.answers["eod"] = (200, b'[{"date":"2026-02-27","close":50}]')
    eodhd.answers["fundamentals"] = (
        200,
        _fundamentals(cik="798354", inventory=None, currency="USD"),
    )
    for dataset in ("eod", "div", "splits", "fundamentals"):
        response = http.post(f"{base}/imports/eodhd/{dataset}")
        assert response.status_code == 200 and response.json()["last_success"], response.text

    def snapshot() -> dict[str, Any]:
        response = http.post(f"{base}/snapshots", json={"reference_date": _DATE})
        assert response.status_code == 201, response.text
        return dict(response.json())

    before = snapshot()
    assert {
        row["concept"]
        for row in before["completeness"]
        if row["obligation"] == "V" and row["status"] != "beschikbaar"
    } == _EXPECTED.keys()

    calls = []
    payload = companyfacts(**{
        PRETAX: [fact(4_264_000_000, start="2025-01-01")],
        "MinorityInterest": [fact(17_000_000)],
        "FinanceLeasePrincipalPayments": [fact(345_000_000, start="2025-01-01")],
        "InventoryNet": [fact(360, end="2024-12-31")],
    })  # fmt: skip
    active = 0
    original = runtime.evidence

    @contextmanager
    def tracked() -> Iterator[Evidence]:
        nonlocal active
        active += 1
        try:
            with original() as evidence:
                yield evidence
        finally:
            active -= 1

    def fetch(request: ProviderRequest) -> ProviderResponse:
        assert active == 0
        calls.append(request)
        return ProviderResponse(datetime.now(UTC), 200, payload.encode(), 1)

    monkeypatch.setattr(runtime, "evidence", tracked)
    monkeypatch.setattr(runtime.sec_company_facts, "fetch", fetch)
    imported = http.post(f"{base}/imports/sec")
    assert imported.status_code == 200 and imported.json()["message"] is None, imported.text
    record = imported.json()["status"]["last_success"]
    assert (record["dataset"], record["provider"], record["request_count"]) == ("sec", "sec", 1)
    (request,) = calls
    assert request.endpoint == "https://data.sec.gov/api/xbrl/companyfacts/CIK0000798354.json"

    confirmed = http.get(f"{base}/confirmation").json()
    rows = _rows(confirmed)
    for concept, amount in _EXPECTED.items():
        (value,) = rows[concept]["values"]
        assert rows[concept]["status"] == "leidend" and rows[concept]["usable"]
        assert (value["source"], Decimal(value["value"]), value["currency"]) == (
            "sec",
            Decimal(amount),
            "USD",
        )
        assert f"10-K {ACCESSION}" in value["source_path"]
    row_2024 = next(
        row
        for row in confirmed["rows"]
        if row["concept"] == "voorraden" and row["period_label"] == "2024"
    )
    assert [value["source"] for value in row_2024["values"]] == ["eodhd"]

    after = snapshot()
    assert after["outcome"] == "volledig"
    assert all(
        row["status"] == "beschikbaar" for row in after["completeness"] if row["obligation"] == "V"
    )
    assert after["calculation_currency"] == before["calculation_currency"]
    assert after == http.get(f"{base}/snapshots/{after['id']}").json()
    assert before == http.get(f"{base}/snapshots/{before['id']}").json()
    assert len(calls) == 1

    with runtime._engine.begin() as connection:
        connection.exec_driver_sql(
            "UPDATE evidence.imports SET fetched_at = %s WHERE dataset = 'fundamentals'",
            (datetime.now(UTC) - timedelta(days=31),),
        )
    eodhd.answers["fundamentals"] = (200, _fundamentals(cik="798354", inventory=50, currency="USD"))
    assert http.post(f"{base}/imports/eodhd/fundamentals").status_code == 200
    (inventory,) = _rows(http.get(f"{base}/confirmation").json())["voorraden"]["values"]
    assert (inventory["source"], Decimal(inventory["value"])) == ("eodhd", Decimal(50))
    assert after == http.get(f"{base}/snapshots/{after['id']}").json()

    for amount, expected in ((345_000_000, "bevestigd"), (344_000_000, "conflict")):
        document = _upload(http, security_id, f"Leasebetalingen {amount}".encode())
        response = http.post(
            f"{base}/observations",
            json={
                "concept": "leasebetalingen",
                "period": "2025",
                "value": str(amount),
                "currency": "USD",
                "document_id": document,
                "position": 1,
                "reason": "10-K",
            },
        )
        assert response.status_code == 201, response.text
        lease = _rows(http.get(f"{base}/confirmation").json())["leasebetalingen"]
        assert lease["status"] == expected


@pytest.mark.parametrize(("cik", "reason"), [(None, "geen CIK"), ("937966", "geen 10-K")])
def test_sec_overslaan_laat_bevestiging_ongewijzigd(
    dossier: tuple[Runtime, FakeEodhd],
    monkeypatch: pytest.MonkeyPatch,
    cik: str | None,
    reason: str,
) -> None:
    runtime, eodhd = dossier
    http = client(runtime)
    base = f"/api/v1/securities/{_security(runtime)}"
    eodhd.answers["fundamentals"] = (200, _fundamentals(cik=cik, inventory=50))
    assert http.post(f"{base}/imports/eodhd/fundamentals").status_code == 200
    before = http.get(f"{base}/confirmation").json()
    calls = []

    def fetch(request: ProviderRequest) -> ProviderResponse:
        calls.append(request)
        payload = companyfacts(Assets=[fact(100, form="20-F")])
        return ProviderResponse(datetime.now(UTC), 200, payload.encode(), 1)

    monkeypatch.setattr(runtime.sec_company_facts, "fetch", fetch)
    imported = http.post(f"{base}/imports/sec")
    assert imported.status_code == 200 and imported.json()["message"] == reason
    assert len(calls) == (0 if cik is None else 1)
    assert http.get(f"{base}/confirmation").json() == before
