"""Bevestiging en keuze via HTTP (F2.9) tegen PostgreSQL: geen leveranciersrequest, een keuze
legt alleen de getoonde waarde vast, en het overzicht verliest geen vereiste combinatie,
leidt geen periode af en neemt bewijs van de hele onderneming mee.
"""

import socket
import urllib.request
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_keuze_snapshot_integration import _import, _setup
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _client, _scalar, _security, _upload

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import FiscalPeriodInput

pytestmark = pytest.mark.integration


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _block_network(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Elke poging tot een netwerkverbinding faalt en wordt geteld."""
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)
    return calls


def _base(security_id: UUID) -> str:
    return f"/api/v1/securities/{security_id}"


def _counts(url: str) -> object:
    """Waarnemingen, keuzes en hun intrekkingen."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.manual_observations), "
        "(SELECT count(*) FROM evidence.observation_withdrawals), "
        "(SELECT count(*) FROM evidence.choices), "
        "(SELECT count(*) FROM evidence.choice_withdrawals)]",
    )


def _confirmation(client: TestClient, security_id: UUID) -> dict[str, Any]:
    response = client.get(f"{_base(security_id)}/confirmation", headers=_HEADERS)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _row(body: dict[str, Any], concept: str, where: str) -> dict[str, Any]:
    """De regel van een begrip in een periode (label) of op een datum (ISO)."""
    return next(
        row
        for row in body["rows"]
        if row["concept"] == concept
        and (row["on_date"] == where or (row["period"] or {}).get("label") == where)
    )


def _observation(document_id: str, **fields: object) -> dict[str, object]:
    return {
        "concept": "resultaat_voor_belasting", "period": "2025", "value": "2895",
        "currency": "EUR", "document_id": document_id, "position": 1,
        "reason": "resultatenrekening",
    } | fields  # fmt: skip


def _choice(value: dict[str, Any], concept: str, **fields: object) -> dict[str, object]:
    """Een gebonden keuze voor precies deze bronwaarde uit het overzicht."""
    return {
        "concept": concept, "period": "2025", "source": value["source"], "reason": "proef",
        "origin": value["origin"], "source_path": value["source_path"], "value": value["value"],
    } | fields  # fmt: skip


def _value(row: dict[str, Any], source: str, path: str = "") -> dict[str, Any]:
    return next(v for v in row["values"] if v["source"] == source and path in v["source_path"])


def test_vastleggen_intrekken_en_lezen_via_http_zonder_netwerk(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    security_id, _, _ = _setup(runtime, client, capsys)
    base = _base(security_id)
    document_id = _upload(client, security_id, b"Andere tekst, synthetisch.\n")
    calls = _block_network(monkeypatch)  # ESEF- en EODHD-waarden staan lokaal
    revenue = _value(_row(_confirmation(client, security_id), "netto_omzet", "2025"), "document")

    observed = client.post(
        f"{base}/observations",
        json=_observation(document_id, concept="netto_omzet", value="999.0", corrects="eodhd"),
        headers=_HEADERS,
    )
    withdrawn = client.post(
        f"{base}/observations/{observed.json()['id']}/withdrawal",
        json={"reason": "tikfout"},
        headers=_HEADERS,
    )
    chosen = client.post(f"{base}/choices", json=_choice(revenue, "netto_omzet"), headers=_HEADERS)
    unchosen = client.post(
        f"{base}/choices/{chosen.json()['id']}/withdrawal",
        json={"reason": "toch niet"},
        headers=_HEADERS,
    )

    assert observed.status_code == 201, observed.text
    assert observed.json()["disputed"]["source"] == "eodhd"
    assert withdrawn.status_code == 200, withdrawn.text
    assert chosen.status_code == 201, chosen.text
    assert (chosen.json()["value"], chosen.json()["origin"]) == ("999", revenue["origin"])
    assert unchosen.status_code == 200, unchosen.text
    assert _confirmation(client, security_id)["rows"]
    assert calls == []


def test_een_keuze_bindt_aan_de_getoonde_waarde(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id, eodhd, _ = _setup(runtime, client, capsys)
    base = _base(security_id)
    # De fixture levert EODHD 1000 naast document 999; dezelfde verhouding als 100 en 99.
    shown = _value(_row(_confirmation(client, security_id), "netto_omzet", "2025"), "eodhd")
    _import(runtime, eodhd, security_id, "1000.00", revenue="1001.00")
    before = _counts(test_database_url)

    stale = client.post(f"{base}/choices", json=_choice(shown, "netto_omzet"), headers=_HEADERS)

    assert shown["value"] == "1000.00"
    assert stale.status_code == 422, stale.text
    assert _counts(test_database_url) == before


def test_overzicht_toont_ontbrekend_en_kalendertekorten_zonder_afgeleide_periode(
    runtime: Runtime, client: TestClient
) -> None:
    security_id = _security(runtime)
    for label, start, end in (
        ("2024", date(2024, 1, 1), date(2024, 12, 29)),
        ("2025", date(2024, 12, 30), date(2025, 12, 28)),
    ):
        use_cases.record_fiscal_period(
            runtime.securities, runtime.evidence, security_id,
            FiscalPeriodInput("boekjaar", label, start, end, "jaarverslag"),
        )  # fmt: skip

    use_cases.record_fiscal_period(
        runtime.securities, runtime.evidence, security_id,
        FiscalPeriodInput("kwartaal", "2025-Q1", date(2024, 12, 30), date(2025, 4, 20),
                          "kwartaalbericht"),
    )  # fmt: skip

    body = _confirmation(client, security_id)

    assert sorted(body["missing_sources"]) == ["eodhd", "esef"]
    revenue = _row(body, "netto_omzet", "2024")
    assert (revenue["status"], revenue["period_label"], revenue["values"]) == (
        "ontbrekend", "2024", [],
    )  # fmt: skip
    assert revenue["required"] is True
    assert _row(body, "netto_omzet", "2025-Q1")["required"] is False
    assert _row(body, "leaseaflossingen", "2025")["required"] is False
    assert all(r["concept"] != "capex_onderhoud_groei" for r in body["rows"])
    cash = _row(body, "liquide_middelen", "2025-12-28")
    assert (cash["status"], cash["period_label"]) == ("ontbrekend", "2025")
    reasons = [gap["reason"] for gap in body["gaps"]]
    # Een tekort aan boekjaren en een tekort aan kwartalen.
    assert any("boekjaarperioden" in reason for reason in reasons), reasons
    assert any("kwartalen" in reason for reason in reasons), reasons
    assert any("netto_omzet" in gap["concepts"] for gap in body["gaps"])
    # Alleen combinaties in de kalender: geen afgeleide periode of datum.
    ends = {"2024-12-29", "2025-12-28", "2025-04-20"}
    for row in body["rows"]:
        if row["unit"] in {"fractie", "verhouding"}:
            # Marktbegrippen krijgen hun publicatiedag uit de waarneming, geen kalenderlabel.
            assert (row["period"], row["period_label"], row["on_date"]) == (None, None, None)
            assert not row["required"]
            continue
        assert row["period_label"] in {"2024", "2025", "2025-Q1"}, row
        assert row["on_date"] in ends if row["period"] is None else row["period"]["end"] in ends


def test_bewijs_van_een_ander_effect_van_de_onderneming_is_zichtbaar(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    first = _security(runtime)
    second = _security(runtime, ASML)
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE securities.securities SET company_id = "
                    "(SELECT company_id FROM securities.securities WHERE id = :first) "
                    "WHERE id = :second"
                ),
                {"first": first, "second": second},
            )
    finally:
        engine.dispose()
    use_cases.record_fiscal_period(
        runtime.securities, runtime.evidence, first,
        FiscalPeriodInput("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "proef"),
    )  # fmt: skip
    document_id = _upload(client, first)
    observed = client.post(
        f"{_base(first)}/observations", json=_observation(document_id), headers=_HEADERS
    )
    assert observed.status_code == 201, observed.text

    row = _row(_confirmation(client, second), "resultaat_voor_belasting", "2025")

    [value] = row["values"]
    assert value["observation"]["document_id"] == document_id
    assert value["observation"]["document_security_id"] == str(first)
