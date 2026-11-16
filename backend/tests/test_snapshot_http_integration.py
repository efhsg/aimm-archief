"""Snapshots via HTTP (F2.9 dossier) tegen PostgreSQL, met nepregister en nepleverancier.

Toetst de vertaling, niet opnieuw de regels van run 115 en esef-leidend-2. Risico's: een
route zonder toegangscontrole of die bij een weigering toch een snapshot schrijft, een
snapshot van een andere onderneming dat leesbaar is, een lijst in de verkeerde volgorde,
een waarde die cijfers verliest, een oud snapshot dat niet meer leesbaar is, en een leespad
dat een leverancier aanroept.
"""

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_bevestiging_http_integration import _block_network
from test_esef_leidend_integration import _insert_old_snapshot, _setup
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _KEY, _client, _scalar, _security, _upload

from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.securities.contracts import ListingInput

pytestmark = pytest.mark.integration

_ORIGIN = "http://aimm-test.localhost"
_UNKNOWN = UUID(int=9)
_OTHER_COMPANY = replace(
    ASML,
    company_name="BAE Systems plc",
    name="BAE Systems",
    isin="GB0002634946",
    listings=(ListingInput("XLON", "BA.", "GBP", Decimal(1)),),
)
_EXACT = "9007199254740993.25"  # meer cijfers dan een JavaScript-getal draagt


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _base(security_id: UUID) -> str:
    return f"/api/v1/securities/{security_id}/snapshots"


def _count(url: str) -> object:
    return _scalar(url, "SELECT count(*) FROM evidence.snapshots")


def _same_company(url: str, first: UUID, second: UUID) -> None:
    engine = create_engine(url, hide_parameters=True)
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


def _choose_document(client: TestClient, security_id: UUID) -> None:
    """Een documentwaarde voor resultaat_voor_belasting 2025 met meer cijfers dan een
    JavaScript-getal draagt, gekozen met reden."""
    confirmation = f"/api/v1/securities/{security_id}"
    document_id = _upload(client, security_id)
    observed = client.post(
        f"{confirmation}/observations",
        json={
            "concept": "resultaat_voor_belasting", "period": "2025", "value": _EXACT,
            "currency": "EUR", "document_id": document_id, "position": 1,
            "reason": "proef", "corrects": "esef",
        },
        headers=_HEADERS,
    )  # fmt: skip
    assert observed.status_code == 201, observed.text
    rows = client.get(f"{confirmation}/confirmation", headers=_HEADERS).json()["rows"]
    row = next(
        r
        for r in rows
        if r["concept"] == "resultaat_voor_belasting" and r["period_label"] == "2025"
    )
    value = next(v for v in row["values"] if v["source"] == "document")
    chosen = client.post(
        f"{confirmation}/choices",
        json={
            "concept": "resultaat_voor_belasting", "period": "2025", "source": "document",
            "reason": "Proef", "origin": value["origin"], "source_path": value["source_path"],
            "value": value["value"],
        },
        headers=_HEADERS,
    )  # fmt: skip
    assert chosen.status_code == 201, chosen.text


def _value(body: dict[str, Any], concept: str, label: str) -> dict[str, Any]:
    return next(
        v for v in body["values"] if v["concept"] == concept and v["period"]["label"] == label
    )


def test_maken_lijst_en_detail_vertalen_zonder_netwerk_en_tussen_effecten(  # noqa: PLR0915 — één keten
    runtime: Runtime,
    client: TestClient,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    security_id, _ = _setup(runtime)
    other = _security(runtime, ASML)  # effect B, dezelfde onderneming
    _same_company(test_database_url, security_id, other)
    foreign = _security(runtime, _OTHER_COMPANY)  # effect C: een andere onderneming
    calls = _block_network(monkeypatch)
    base = _base(security_id)

    first = client.post(base, json={"reference_date": "2026-03-31"}, headers=_HEADERS)
    again = client.post(base, json={"reference_date": "2026-03-31"}, headers=_HEADERS)
    _choose_document(client, security_id)
    before = _count(test_database_url)
    future = (datetime.now(UTC).date() + timedelta(days=1)).isoformat()
    refused = client.post(base, json={"reference_date": future}, headers=_HEADERS)
    after_refusal = _count(test_database_url)
    today = client.post(base, json={}, headers=_HEADERS)
    listed = client.get(base, headers=_HEADERS)
    detail = client.get(f"{base}/{today.json()['id']}", headers=_HEADERS)
    via_other = client.get(f"{_base(other)}/{today.json()['id']}", headers=_HEADERS)

    assert first.status_code == 201, first.text
    assert again.status_code == 200, again.text
    assert again.json()["id"] == first.json()["id"]
    assert refused.status_code == 422, refused.text
    assert "toekomst" in refused.json()["detail"]
    assert after_refusal == before
    assert today.status_code == 201, today.text
    assert today.json()["reference_date"] == datetime.now(UTC).date().isoformat()
    # Nieuwste eerst, met de samenvatting per snapshot.
    assert listed.status_code == 200, listed.text
    assert [s["id"] for s in listed.json()] == [today.json()["id"], first.json()["id"]]
    summary = listed.json()[0]
    assert summary["outcome"] == "onvolledig"
    assert summary["deviations"] == sum(
        c["status"] != "beschikbaar" for c in detail.json()["completeness"]
    )
    assert set(summary) == {
        "id", "reference_date", "catalog_version", "outcome", "deviations", "recorded_at",
    }  # fmt: skip
    # Detail: waarden met herkomst, bronregel, controles en volledigheidscontrole.
    body = detail.json()
    assert detail.status_code == 200, detail.text
    revenue = _value(body, "netto_omzet", "2025")
    assert (revenue["origin"], revenue["document_confirmed"], revenue["value"]) == (
        "bevestigd", False, "100",
    )  # fmt: skip
    assert [s["source"] for s in revenue["sources"]] == ["esef"]  # geen extra documenteis
    chosen = _value(body, "resultaat_voor_belasting", "2025")
    assert (chosen["origin"], chosen["choice_reason"], chosen["value"]) == (
        "keuze",
        "Proef",
        _EXACT,
    )
    assert chosen["document_confirmed"] is True
    assert [(s["source"], s["value"]) for s in chosen["sources"]] == [("document", _EXACT)]
    assert body["source_rule"]["version"] == "esef-leidend-3"
    assert [c["outcome"] for c in body["source_rule"]["checks"]] == ["fout", "geslaagd"]
    statuses = {c["status"] for c in body["completeness"]}
    assert {"beschikbaar", "ontbrekend", "ongeldig"} <= statuses
    assert all(set(c) >= {"concept", "obligation", "period", "on_date", "value", "reasons"}
               for c in body["completeness"])  # fmt: skip
    # Effect B van dezelfde onderneming leest hetzelfde snapshot.
    assert via_other.status_code == 200, via_other.text
    assert via_other.json() == body
    # Effect C van een andere onderneming, een onbekend ID en een onbekend effect: 404.
    for path in (
        f"{_base(foreign)}/{today.json()['id']}",
        f"{base}/{_UNKNOWN}",
        f"{_base(_UNKNOWN)}/{today.json()['id']}",
        _base(_UNKNOWN),
    ):
        assert client.get(path, headers=_HEADERS).status_code == 404, path
    unknown = client.post(_base(_UNKNOWN), json={}, headers=_HEADERS)
    assert unknown.status_code == 404, unknown.text
    assert _count(test_database_url) == 2
    assert calls == []


def test_een_oud_snapshot_zonder_bronregel_blijft_leesbaar(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id, _ = _setup(runtime)
    made = client.post(
        _base(security_id), json={"reference_date": "2026-03-31"}, headers=_HEADERS
    ).json()
    old_id = _insert_old_snapshot(test_database_url, UUID(made["id"]))

    old = client.get(f"{_base(security_id)}/{old_id}", headers=_HEADERS)

    assert old.status_code == 200, old.text
    assert old.json()["source_rule"] is None
    assert old.json()["values"] == made["values"]
    assert old.json()["completeness"] == made["completeness"]


def test_toegang_zoals_de_andere_routes_en_een_weigering_schrijft_niets(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id, _ = _setup(runtime)
    base = _base(security_id)
    made = client.post(base, json={"reference_date": "2026-03-31"}, headers=_HEADERS).json()
    detail = f"{base}/{made['id']}"
    before = _count(test_database_url)
    anonymous = TestClient(client.app)
    session = TestClient(client.app)
    unlocked = session.post("/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": _ORIGIN})
    body = {"reference_date": date(2026, 6, 30).isoformat()}  # een nieuwe inhoud

    wrong_key = {"Authorization": "Bearer fout"}
    for path in (base, detail):
        assert anonymous.get(path).status_code == 401
        assert anonymous.get(path, headers=wrong_key).status_code == 401
    assert anonymous.post(base, json=body).status_code == 401
    assert anonymous.post(base, json=body, headers=wrong_key).status_code == 401
    assert unlocked.status_code == 204
    assert session.post(base, json=body).status_code == 403  # zonder Origin
    assert (
        session.post(base, json=body, headers={"Origin": "http://evil.localhost"}).status_code
        == 403
    )
    plain = {"Origin": _ORIGIN, "Content-Type": "text/plain"}
    assert session.post(base, content=str(body), headers=plain).status_code == 415
    assert _count(test_database_url) == before
    # Een GET met sessiecookie en een Bearer-request zonder Origin slagen.
    assert session.get(base).status_code == 200
    assert session.get(detail).status_code == 200
    assert client.post(base, json=body, headers=_HEADERS).status_code == 201
