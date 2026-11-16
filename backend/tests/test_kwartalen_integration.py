"""Kwartaalvoorstel en jaarsom (esef-leidend-3) via HTTP tegen PostgreSQL, zonder netwerk.

Risico's: een kwartaalbevestiging buiten de toegangsgrens of die bij een weigering toch
opslaat, een verouderd voorstel dat een overlappend kwartaal vastlegt, en een jaarsom die
de afronding van de opgeslagen ESEF-filing niet leest, ook niet van een gekozen, vervangen
filing (Meetbare acceptatie 2, 3, 6, 7 en 9). Daarnaast nulkwartalen (esef-leidend-4,
Meetbare acceptatie 1 en 6 van `.ai/features/nulkwartalen`): een afgeleide nul die het
opgeslagen snapshot niet met herkomst en bronnen terugleest.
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
from test_kalender_integration import _EODHD_CODE, _NOW, _import_both, _rows, _security
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import FiscalPeriodInput

pytestmark = pytest.mark.integration

_YEAR_2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"
_KEYS = ["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"]
# Som 92354500000: 2,5 mln boven het ESEF-jaar, precies de marge met decimals -6.
_QUARTERS = ["23276000000", "23092000000", "22494000000", "23492500000"]
# Betaald dividend: alleen in Q2 en Q3, samen het ESEF-jaar (esef-leidend-4).
_DIVIDENDS = [None, "611000000", "459000000", None]


@pytest.fixture
def runtime(test_database_url: str) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url))
    yield runtime
    runtime.dispose()


def _setup(runtime: Runtime) -> UUID:
    """Ahold met ESEF-omzet en -dividend 2025 (decimals -6), vier EODHD-kwartaalomzetten en
    EODHD-dividend in Q2 en Q3."""
    payload = fundamentals_payload(["2025-12-31"], _KEYS)
    quarterly = payload["Financials"]["Income_Statement"]["quarterly"]
    for key, amount in zip(_KEYS, _QUARTERS, strict=True):
        quarterly[key]["totalRevenue"] = amount
    cash_flow = payload["Financials"]["Cash_Flow"]["quarterly"]
    for key, dividend in zip(_KEYS, _DIVIDENDS, strict=True):
        cash_flow[key]["dividendsPaid"] = dividend
    eodhd = FakeEodhd()
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())
    register = FakeRegister()
    register.add(
        register_filing("25", "2025-12-28"),
        xbrl(
            fact("Revenue", "92352000000", _YEAR_2025),
            fact("DividendsPaidClassifiedAsFinancingActivities", "1070000000", _YEAR_2025),
        ).encode(),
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
    assert detail["source_rule"]["version"] == "esef-leidend-4"
    assert detail["catalog_version"] == 8
    taken = {
        v["period"]["label"]: v["origin"]
        for v in detail["values"]
        if v["concept"] == "netto_omzet" and v["period"] is not None
    }
    assert taken == {"2025": "bevestigd"} | {f"2025-Q{n}": "bevestigd" for n in range(1, 5)}
    # Nulkwartalen: Q1 en Q4 zonder dividend zijn een afgeleide nul, ook na het teruglezen.
    dividend = {
        row["period"]["label"]: (row["status"], row["usable"])
        for row in shown["rows"]
        if row["concept"] == "betaald_dividend" and row["period"]["kind"] == "kwartaal"
    }
    assert dividend == {
        "2025-Q1": ("afgeleid", True),
        "2025-Q2": ("leidend", True),
        "2025-Q3": ("leidend", True),
        "2025-Q4": ("afgeleid", True),
    }
    assert "daaruit volgt nul" in _row(shown, "betaald_dividend", "2025-Q1")["notice"]
    stored = {
        v["period"]["label"]: v
        for v in detail["values"]
        if v["concept"] == "betaald_dividend" and v["period"]["kind"] == "kwartaal"
    }
    assert {label: (v["origin"], v["value"]) for label, v in stored.items()} == {
        "2025-Q1": ("afgeleid", "0"),
        "2025-Q2": ("bevestigd", "611000000"),
        "2025-Q3": ("bevestigd", "459000000"),
        "2025-Q4": ("afgeleid", "0"),
    }
    assert [(s["source"], s["value"]) for s in stored["2025-Q4"]["sources"]] == [
        ("esef", "1070000000"),
        ("eodhd", "611000000"),
        ("eodhd", "459000000"),
    ]
    statuses = {
        c["period"]["label"]: c["status"]
        for c in detail["completeness"]
        if c["concept"] == "betaald_dividend" and c["period"] and c["period"]["kind"] == "kwartaal"
    }
    assert statuses == {f"2025-Q{n}": "beschikbaar" for n in range(1, 5)}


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


def test_de_jaarsom_leest_de_afronding_van_een_gekozen_vervangen_filing(
    runtime: Runtime,
) -> None:
    """Een actuele keuze voor de ESEF-waarde van filing 25 blijft tellen nadat filing 26 haar
    vervangt; de marge gebruikt dan de afronding van 25 (decimals -6), niet nul (R1-F1)."""
    security_id = _setup(runtime)
    http = client(runtime)
    base = f"/api/v1/securities/{security_id}"
    path = f"{base}/fiscal-calendar"
    year = http.get(path).json()["proposals"][0]
    assert http.post(path, json={k: year[k] for k in ("label", "start", "end")}).status_code == 200
    for proposal in http.get(path).json()["quarter_proposals"]:
        answer = http.post(
            path, json={"kind": "kwartaal"} | {k: proposal[k] for k in ("label", "start", "end")}
        )
        assert answer.status_code == 200, answer.text
    # Een documentwaarde maakt van het jaar een conflict; de eigenaar kiest ESEF-filing 25.
    document = http.post(
        f"{base}/documents",
        params={"filename": "bron.txt", "source_type": "jaarverslag"},
        content=b"Netto-omzet 92.000.\n",
        headers={"Content-Type": "text/plain"},
    )
    assert document.status_code in {200, 201}, document.text
    observation = {
        "concept": "netto_omzet", "period": "2025", "value": "92000000000", "currency": "EUR",
        "document_id": document.json()["id"], "position": 1, "reason": "jaarverslag",
        "corrects": "esef",
    }  # fmt: skip
    assert http.post(f"{base}/observations", json=observation).status_code == 201
    chosen = http.post(
        f"{base}/choices",
        json={
            "concept": "netto_omzet",
            "period": "2025",
            "source": "esef",
            "reason": "jaarverslag",
        },
    )
    assert chosen.status_code == 201, chosen.text
    assert chosen.json()["origin"] == "25"
    # Filing 26 vervangt 25 met een ander bedrag; de keuze voor 25 blijft actueel.
    register = FakeRegister()
    other = fact("Revenue", "92000000000", _YEAR_2025) | {"decimals": -3}
    register.add(register_filing("26", "2025-12-28", "2026-04-01 10:00:00"), xbrl(other).encode())
    outcomes = use_cases.import_reports(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EsefSource(register, "http://gleif.test/api/v1", "http://filings.test"),
        security_id=security_id,
        force=True,
        report_id=None,
        now=_NOW,
    )
    assert [o.failed for o in outcomes] == [False]

    shown = http.get(f"{base}/confirmation").json()

    assert "26" in {v["origin"] for v in _row(shown, "netto_omzet", "2025")["values"]}
    for n in range(1, 5):
        row = _row(shown, "netto_omzet", f"2025-Q{n}")
        assert (row["status"], row["usable"]) == ("leidend", True), row
        assert "verschil 2500000, marge 2500000" in row["notice"]
