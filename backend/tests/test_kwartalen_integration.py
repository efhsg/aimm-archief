"""Kwartaalvoorstel en jaarsom (esef-leidend-3) via HTTP tegen PostgreSQL, zonder netwerk.

Risico's: een kwartaalbevestiging buiten de toegangsgrens of die bij een weigering toch
opslaat, een verouderd voorstel dat een overlappend kwartaal vastlegt, en een jaarsom die
de afronding van de opgeslagen ESEF-filing niet leest (Meetbare acceptatie 2, 3, 7 en 9).
"""

import json
from collections.abc import Iterator
from datetime import date
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from test_esef_import_integration import FakeRegister, register_filing
from test_esef_normalization import LEI, fact, xbrl
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_import_http_integration import client
from test_kalender_integration import _EODHD_CODE, _import_both, _rows, _security
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import FiscalPeriodInput

pytestmark = pytest.mark.integration

_YEAR_2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"
_KEYS = ["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"]
# Som 92354500000: 2,5 mln boven het ESEF-jaar, precies de marge met decimals -6.
_QUARTERS = ["23276000000", "23092000000", "22494000000", "23492500000"]


@pytest.fixture
def runtime(test_database_url: str) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url))
    yield runtime
    runtime.dispose()


def _setup(runtime: Runtime) -> UUID:
    """Ahold met ESEF-omzet 2025 (decimals -6) en vier EODHD-kwartaalomzetten."""
    payload = fundamentals_payload(["2025-12-31"], _KEYS)
    quarterly = payload["Financials"]["Income_Statement"]["quarterly"]
    for key, amount in zip(_KEYS, _QUARTERS, strict=True):
        quarterly[key]["totalRevenue"] = amount
    eodhd = FakeEodhd()
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())
    register = FakeRegister()
    register.add(
        register_filing("25", "2025-12-28"),
        xbrl(fact("Revenue", "92352000000", _YEAR_2025)).encode(),
    )
    security_id = _security(runtime, AHOLD, (("eodhd", _EODHD_CODE), ("esef", LEI)))
    _import_both(runtime, eodhd, register, security_id)
    return security_id


def _row(body: dict[str, Any], concept: str, label: str) -> dict[str, Any]:
    return next(
        row
        for row in body["rows"]
        if row["concept"] == concept and (row["period"] or {}).get("label") == label
    )


def test_kwartalen_bevestigen_en_tellen_via_de_jaarsom(
    runtime: Runtime, test_database_url: str
) -> None:
    security_id = _setup(runtime)
    http = client(runtime)
    path = f"/api/v1/securities/{security_id}/fiscal-calendar"
    year = http.get(path).json()["proposals"][0]
    assert http.post(path, json={k: year[k] for k in ("label", "start", "end")}).status_code == 200
    proposals = http.get(path).json()["quarter_proposals"]
    first = proposals[0]
    body = {
        "kind": "kwartaal",
        "label": first["label"],
        "start": first["start"],
        "end": first["end"],
    }
    count = _rows(test_database_url)

    assert [(p["label"], p["start"], p["end"]) for p in proposals] == [
        ("2025-Q1", "2024-12-30", "2025-03-30"),
        ("2025-Q2", "2025-03-31", "2025-06-29"),
        ("2025-Q3", "2025-06-30", "2025-09-28"),
        ("2025-Q4", "2025-09-29", "2025-12-28"),
    ]
    assert "13 weken" in first["rule"]
    # Toegang en ongeldige invoer: niets opgeslagen.
    assert TestClient(http.app).post(path, json=body).status_code == 401
    assert http.post(path, json={**body, "label": "2025-Q5"}).status_code == 422
    assert http.post(path, json={**body, "end": "2024-12-01"}).status_code == 422
    assert http.post(path, json={**body, "start": "2024-12-31"}).status_code == 409  # geen voorstel
    assert _rows(test_database_url) == count

    confirmed = http.post(path, json=body)
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["eodhd_key"] is None
    assert "Kwartaalvoorstel uit boekjaar 2025" in confirmed.json()["source"]
    remaining = http.get(path).json()["quarter_proposals"]
    assert [p["label"] for p in remaining] == ["2025-Q2", "2025-Q3", "2025-Q4"]  # MA9
    for proposal in remaining:
        answer = http.post(
            path, json={"kind": "kwartaal"} | {k: proposal[k] for k in ("label", "start", "end")}
        )
        assert answer.status_code == 200, answer.text

    shown = http.get(f"/api/v1/securities/{security_id}/confirmation").json()
    made = http.post(f"/api/v1/securities/{security_id}/snapshots", json={})
    assert made.status_code == 201, made.text
    detail = http.get(f"/api/v1/securities/{security_id}/snapshots/{made.json()['id']}").json()

    for n in range(1, 5):
        row = _row(shown, "netto_omzet", f"2025-Q{n}")
        assert (row["status"], row["automatic"], row["usable"]) == ("leidend", True, True), row
        assert "verschil 2500000, marge 2500000" in row["notice"]
    # Vier gelijke EODHD-kwartalen ("1000.00") zonder ESEF-jaar blijven één bron.
    assert _row(shown, "operationele_kasstroom", "2025-Q1")["status"] == "één bron"
    assert not [g for g in shown["gaps"] if "kwartalen" in g["reason"]]
    assert detail["source_rule"]["version"] == "esef-leidend-3"
    assert detail["catalog_version"] == 8
    taken = {
        v["period"]["label"]: v["origin"]
        for v in detail["values"]
        if v["concept"] == "netto_omzet" and v["period"] is not None
    }
    assert taken == {"2025": "bevestigd"} | {f"2025-Q{n}": "bevestigd" for n in range(1, 5)}


def test_een_verouderd_kwartaalvoorstel_geeft_409_en_slaat_niets_op(
    runtime: Runtime, test_database_url: str
) -> None:
    security_id = _security(runtime, AHOLD)
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        evidence.record_fiscal_period(
            company_id,
            FiscalPeriodInput("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29), "test"),
        )
    http = client(runtime)
    path = f"/api/v1/securities/{security_id}/fiscal-calendar"
    q2 = http.get(path).json()["quarter_proposals"][1]
    # Intussen legt iemand een kwartaal vast dat dit voorstel overlapt.
    with runtime.evidence() as evidence:
        evidence.record_fiscal_period(
            company_id,
            FiscalPeriodInput("kwartaal", "2024-Q3", date(2024, 6, 24), date(2024, 9, 29), "test"),
        )
    count = _rows(test_database_url)

    stale = http.post(
        path, json={"kind": "kwartaal"} | {k: q2[k] for k in ("label", "start", "end")}
    )

    assert q2["label"] == "2024-Q2"
    assert stale.status_code == 409, stale.text
    assert _rows(test_database_url) == count
    assert [p["label"] for p in http.get(path).json()["quarter_proposals"]] == [
        "2024-Q1",
        "2024-Q4",
    ]
