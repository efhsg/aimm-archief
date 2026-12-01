"""Eén lokale keten: slotkoersvaluta, gedeelde bron, toegang en bronbehoud."""

import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from test_bevestiging_http_integration import _block_network, _counts
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _KEY, _app_url, _client, _scalar, _upload

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.securities.contracts import CreateSecurity, ListingInput, ProviderIdentifierInput

pytestmark = pytest.mark.integration
NOW = datetime.now(UTC)
P = date(2026, 11, 28)


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path))
    yield runtime
    runtime.dispose()


def security(runtime: Runtime, identity: CreateSecurity, code: str, currency: str) -> UUID:
    # De eerste notering heeft juist een andere valuta dan de slotkoersnotering.
    listings = (
        ListingInput("XNYS", code, "USD" if currency == "EUR" else "EUR", Decimal(1)),
        ListingInput(
            "XAMS",
            code,
            currency,
            Decimal(1),
            (ProviderIdentifierInput("eodhd", code + ".AS", date(2026, 1, 1)),),
        ),
    )
    saved = use_cases.create_security(runtime.securities, replace(identity, listings=listings))
    payload = json.dumps(
        [{"date": d.isoformat(), "close": "12.34"} for d in sorted({P, NOW.date()})]
    ).encode()
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", lambda _: (200, payload)),
        security_id=saved.id,
        dataset="eod",
        force=True,
        now=NOW,
    )
    assert imported.record is not None and imported.record.outcome == "published"
    return saved.id


def base(id_: UUID) -> str:
    return f"/api/v1/securities/{id_}"


def snapshot(client: TestClient, id_: UUID, day: date = P) -> dict[str, Any]:
    made = client.post(
        base(id_) + "/snapshots", json={"reference_date": day.isoformat()}, headers=_HEADERS
    )
    assert made.status_code in {200, 201}, made.text
    result = client.get(base(id_) + "/snapshots/" + made.json()["id"], headers=_HEADERS)
    assert result.status_code == 200, result.text
    body: dict[str, Any] = result.json()
    return body


def test_valutabron_gedeeld_beschermd_en_behouden_na_dossierverwijdering(  # noqa: PLR0915 — één keten
    runtime: Runtime,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    client = _client(runtime)
    first = security(runtime, AHOLD, "EERST", "EUR")
    second = security(runtime, ASML, "TWEEDE", "EUR")
    # Hetzelfde gewone aandeel mag niet dubbel; een ander geldig ISIN als derde proef.
    third = security(
        runtime, replace(ASML, isin="US0378331005", company_name="Valutaverschil"), "DERDE", "USD"
    )
    calls = _block_network(monkeypatch)
    url = "https://bron.example/rente"
    uploaded = client.post(
        base(first) + "/documents",
        params={"filename": "rente.txt", "source_type": "statistiek", "source_url": url},
        content=b"Rente 3,5014%; ECB 19 november.\n",
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert uploaded.status_code == 201, uploaded.text
    doc = uploaded.json()["id"]
    observed = client.post(
        base(first) + "/observations",
        headers=_HEADERS,
        json={
            "concept": "risicovrije_rente",
            "period": "2026-11-19",
            "value": "0.035014",
            "document_id": doc,
            "position": 1,
            "reason": "ECB: exp(0,034415)-1",
            "validity": "valuta",
            "currency": "EUR",
        },
    )
    assert observed.status_code == 201, observed.text
    observation = observed.json()["id"]
    sources = json.loads((Path(__file__).parent / "fixtures/market-observations.json").read_text())
    for source in sources:
        if source["concept"] == "risicovrije_rente":
            continue
        added = client.post(
            base(first) + "/documents",
            params={
                "filename": source["concept"] + ".txt",
                "source_type": "statistiek",
                "source_url": source["source_url"],
            },
            content=source["text"].encode(),
            headers=_HEADERS | {"Content-Type": "text/plain"},
        )
        assert added.status_code == 201, added.text
        saved = client.post(
            base(first) + "/observations",
            headers=_HEADERS,
            json={key: source[key] for key in ("concept", "period", "value", "reason")}
            | {"document_id": added.json()["id"], "position": 1},
        )
        assert saved.status_code == 201, saved.text
    # Ook een ongebruikte valutabron moet bij verwijderen van het brondossier overblijven.
    spare = _upload(client, first, b"ERP 4,63%, synthetisch.\n")
    response = client.post(
        base(first) + "/observations",
        headers=_HEADERS,
        json={
            "concept": "erp",
            "period": "2026-11-29",
            "value": "0.0463",
            "document_id": spare,
            "position": 1,
            "reason": "Bron: 4,41% + 0,22%",
        },
    )
    assert response.status_code == 201, response.text
    spare_observation = response.json()["id"]
    ordinary = _upload(client, first, b"Gewoon document uit een ander dossier.\n")
    old_snapshot = snapshot(client, first)
    publication_days = {
        "risicovrije_rente": "2026-11-19",
        "erp": "2026-11-01",
        "ongeleverde_sectorbeta": "2026-01-09",
        "wettelijk_belastingtarief": "2025-12-17",
        "impliciet_indexrendement": "2026-03-10",
    }
    for source in sources:
        expected = next(v for v in old_snapshot["values"] if v["concept"] == source["concept"])
        assert abs(Decimal(expected["value"]) / Decimal(source["value"]) - 1) <= Decimal("0.005")
        assert expected["on_date"] == publication_days[source["concept"]]
    shared_snapshot = snapshot(client, second)
    assert {
        v["concept"]
        for v in shared_snapshot["values"]
        if v["concept"] in {s["concept"] for s in sources}
    } == {"risicovrije_rente", "erp", "impliciet_indexrendement"}
    value = next(v for v in shared_snapshot["values"] if v["concept"] == "risicovrije_rente")
    assert value == next(v for v in old_snapshot["values"] if v["concept"] == value["concept"])
    assert value["on_date"] == "2026-11-19" and value["sources"][0]["document_id"] == doc
    row = next(r for r in shared_snapshot["completeness"] if r["concept"] == value["concept"])
    assert (row["status"], row["on_date"], row["value"]) == (
        "beschikbaar",
        "2026-11-19",
        "0.035014",
    )
    assert not any(v["concept"] == value["concept"] for v in snapshot(client, third)["values"])
    listed = client.get(base(second) + "/documents", headers=_HEADERS).json()
    document = next(d for d in listed if d["id"] == doc)
    assert document["origins"][0]["requested_url"] == url
    assert client.get(base(second) + f"/documents/{doc}", headers=_HEADERS).content.startswith(
        b"Rente"
    )
    for id_, document_id in ((third, doc), (second, ordinary)):
        assert (
            client.get(base(id_) + f"/documents/{document_id}", headers=_HEADERS).status_code == 404
        )
        assert (
            client.get(
                base(id_) + f"/documents/{document_id}/passages/1", headers=_HEADERS
            ).status_code
            == 404
        )
    assert client.get(base(second) + f"/documents/{doc}").status_code == 401
    unlocked = client.post(
        "/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": "http://aimm-test.localhost"}
    )
    assert unlocked.status_code == 204, unlocked.text
    assert client.get(base(second) + f"/documents/{doc}").status_code == 200
    # Vanaf hier beschermt uitsluitend het snapshot van het tweede dossier de rente.
    removed_snapshot = client.delete(
        base(first) + f"/snapshots/{old_snapshot['id']}", headers=_HEADERS
    )
    assert removed_snapshot.status_code == 204, removed_snapshot.text
    assert client.get(base(first) + "/snapshots", headers=_HEADERS).json() == []
    assert (
        client.get(base(second) + "/snapshots", headers=_HEADERS).json()[0]["id"]
        == shared_snapshot["id"]
    )
    documents_before = client.get(base(second) + "/documents", headers=_HEADERS).json()
    protected = next(d for d in documents_before if d["id"] == doc)
    assert {b["id"] for b in protected["gevolgen"]["tegenhouders"] if b["soort"] == "snapshot"} == {
        shared_snapshot["id"]
    }
    before = _counts(test_database_url)
    for id_ in (first, second):
        denied = client.delete(base(id_) + f"/documents/{doc}", headers=_HEADERS)
        assert denied.status_code == 409, denied.text
    denied = client.post(
        base(first) + f"/observations/{observation}/withdrawal",
        json={"reason": "fout"},
        headers=_HEADERS,
    )
    assert denied.status_code == 422, denied.text
    assert _counts(test_database_url) == before
    assert _scalar(test_database_url, "SELECT count(*) FROM evidence.document_withdrawals") == 0
    # Dezelfde bescherming geldt bij rechtstreekse intrekking/verwijdering als aimm_app.
    engine = create_engine(_app_url(test_database_url), hide_parameters=True)
    statements = [
        (
            "INSERT INTO evidence.observation_withdrawals (observation_id, reason) "
            "VALUES (:id, 'fout')",
            observation,
        ),
        ("INSERT INTO evidence.document_withdrawals (document_id) VALUES (:id)", doc),
        ("SELECT * FROM evidence.delete_document(:owner, :id, 100, 100)", doc),
    ]
    for query, id_ in statements:
        with pytest.raises((IntegrityError, ProgrammingError)), engine.begin() as connection:
            connection.execute(text(query), {"id": id_, "owner": first})
    engine.dispose()
    assert _counts(test_database_url) == before
    assert _scalar(test_database_url, "SELECT count(*) FROM evidence.document_withdrawals") == 0
    assert _scalar(test_database_url, "SELECT count(*) FROM evidence.observation_withdrawals") == 0
    assert snapshot(client, second) == shared_snapshot
    assert client.get(base(second) + "/documents", headers=_HEADERS).json() == documents_before
    use_cases.delete_security(
        runtime.dossier,
        runtime.evidence,
        runtime.import_lock,
        runtime.document_storage,
        runtime.document_file_lock,
        first,
    )
    assert (
        _scalar(
            test_database_url,
            "SELECT count(*) FROM evidence.documents WHERE validity_currency = 'EUR'",
        )
        == 4
    )
    assert snapshot(client, second)["values"] == shared_snapshot["values"]
    assert (
        client.get(base(second) + f"/documents/{doc}/passages/1", headers=_HEADERS).status_code
        == 200
    )
    assert client.get(base(second) + f"/documents/{doc}", headers=_HEADERS).status_code == 200
    withdrawn = client.post(
        base(second) + f"/observations/{spare_observation}/withdrawal",
        json={"reason": "ongebruikt"},
        headers=_HEADERS,
    )
    assert withdrawn.status_code == 200, withdrawn.text
    removed = client.delete(
        base(second) + f"/documents/{spare}",
        headers=_HEADERS,
        params={"uitkomst": "verwijderen", "waarnemingen": 1},
    )
    assert removed.status_code == 204, removed.text
    assert calls == []
