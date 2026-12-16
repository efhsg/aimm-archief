"""Eén lokale keten: rekenvaluta, gedeelde bron, toegang en bronbehoud."""

import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, cast
from unittest.mock import patch
from uuid import UUID

import pytest
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from rapport_fixture import rapportinvoer, schema8
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from test_bevestiging_http_integration import _block_network, _counts
from test_eerste_analyse import P as P_EERSTE
from test_eerste_analyse import invoer
from test_eerste_analyse_integration import Schrijver
from test_esef_import_integration import FakeRegister, register_filing
from test_esef_normalization import fact, xbrl
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_nieuwe_analyse_integration import _IMPORT, _snapshot
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import (
    _HEADERS,
    _KEY,
    _app_url,
    _calendar,
    _client,
    _scalar,
    _security,
    _upload,
)

from aimm.analytics.adapters.postgres import PostgresRunStore
from aimm.analytics.analyse import koersbereik, snapshot_invoer
from aimm.analytics.runs import json_tekst
from aimm.application import eerste_analyse, use_cases
from aimm.application import rapport as rapport_usecase
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.evidence import Evidence
from aimm.evidence.contracts import FX_DATASET, ExchangeRate, ImportTarget, PendingDelivery
from aimm.normalization import api as normalization
from aimm.report import render
from aimm.securities.contracts import CreateSecurity, ListingInput, ProviderIdentifierInput
from aimm.sources.adapters.eodhd import EodhdClient
from aimm.sources.adapters.esef import EsefSource
from aimm.sources.api import provider_request

pytestmark = pytest.mark.integration
NOW = datetime.now(UTC)
P = date(2026, 11, 28)


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path))
    yield runtime
    runtime.dispose()


def esef(runtime: Runtime, security_id: UUID, lei: str, currency: str) -> None:
    """Synthetische filing over 2025: balanstotaal en jaarresultaat in `currency`, met de
    rentebaten voor boekjaar 2025 in de kalender (de rekenvaluta komt uit de jaarfiling)."""
    unit = f"iso4217:{currency}"
    items = [
        fact("RevenueFromInterest", "10", "2024-12-30T00:00:00/2025-12-29T00:00:00", unit=unit),
        fact("Assets", "900", "2025-12-29T00:00:00", unit=unit),
        fact("ProfitLoss", "50", "2024-12-30T00:00:00/2025-12-29T00:00:00", unit=unit),
    ]
    for item in items:
        item["dimensions"]["entity"] = f"scheme:{lei}"
    register = FakeRegister()
    register.add(register_filing("25", "2025-12-28"), xbrl(*items).encode())
    outcomes = use_cases.import_reports(
        runtime.securities, runtime.normalization, runtime.import_lock,
        EsefSource(register, "http://gleif.test/api/v1", "http://filings.test"),
        security_id=security_id, force=True, report_id=None, now=NOW,
    )  # fmt: skip
    assert [o.failed for o in outcomes] == [False]


def security(  # noqa: PLR0913 — notering en rekenvaluta blijven expliciet
    runtime: Runtime,
    identity: CreateSecurity,
    code: str,
    currency: str,
    *,
    calculation: str | None = None,
    lei: str | None = None,
    failed_close: bool = False,
) -> UUID:
    """Een dossier met notering in `currency` en rekenvaluta `calculation` (standaard
    `currency`) uit een synthetische ESEF-filing; de LEI volgt zonder opgave uit `code`."""
    lei = lei or ("724500" + code).ljust(20, "0")[:20]
    # De eerste notering heeft juist een andere valuta dan de slotkoersnotering.
    listings = (
        ListingInput("XNYS", code, "USD" if currency == "EUR" else "EUR", Decimal(1)),
        ListingInput(
            "XAMS",
            code,
            currency,
            Decimal(1),
            (
                ProviderIdentifierInput("eodhd", code + ".AS", date(2026, 1, 1)),
                ProviderIdentifierInput("esef", lei, date(2026, 1, 1)),
            ),
        ),
    )
    saved = use_cases.create_security(runtime.securities, replace(identity, listings=listings))
    esef(runtime, saved.id, lei, calculation or currency)
    payload = json.dumps(
        [{"date": d.isoformat(), "close": "12.34"} for d in sorted({P, NOW.date()})]
    ).encode()
    fake = FakeEodhd()
    fake.answers["eod"] = (503, b"") if failed_close else (200, payload)
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", fake),
        security_id=saved.id,
        dataset="eod",
        force=True,
        now=NOW,
    )
    assert imported.record is not None
    assert imported.record.outcome == ("failed" if failed_close else "published")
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
    # Eerste en tweede rekenen in EUR maar noteren in EUR en USD; de derde rekent in USD.
    first = security(runtime, AHOLD, "EERST", "EUR", lei="724500TEST0000000001")
    second = security(runtime, ASML, "TWEEDE", "USD", calculation="EUR", lei="724500TEST0000000002")
    # Hetzelfde gewone aandeel mag niet dubbel; een ander geldig ISIN als derde proef.
    third = security(
        runtime,
        replace(ASML, isin="US0378331005", company_name="Valutaverschil"),
        "DERDE",
        "EUR",
        calculation="USD",
        lei="724500TEST0000000003",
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
    } == {"risicovrije_rente", "erp"}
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
    # De deelroute weigert een dossier met een andere rekenvaluta.
    refused = client.post(
        base(third) + "/observations",
        headers=_HEADERS,
        json={
            "concept": "risicovrije_rente",
            "period": "2026-11-19",
            "value": "0.035014",
            "document_id": doc,
            "position": 1,
            "reason": "Bron van een EUR-dossier",
        },
    )
    assert refused.status_code == 422, refused.text
    assert "deze valuta" in refused.text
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
        == 3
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


# Rekenvaluta USD (ESEF), notering in EUR: elke koers gaat met de wisselkoers van haar
# handelsdag naar USD. Synthetische koersen en wisselkoersen, geen echte data.
_KOERSEN = {"2025-12-24": "11.00", "2026-11-02": "12.34", "2026-11-20": "13.00"}
_WISSELKOERSEN = {"2025-12-24": "1.04", "2026-11-02": "1.10", "2026-11-20": "1.20"}


def _marktwaarden(runtime: Runtime, effect: UUID, dag: date) -> None:
    """De vier marktbegrippen uit de bronnotities, gepubliceerd uiterlijk op `dag`."""
    client = _client(runtime)
    sources = json.loads((Path(__file__).parent / "fixtures/market-observations.json").read_text())
    for source in sources:
        added = client.post(
            base(effect) + "/documents",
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
            base(effect) + "/observations",
            headers=_HEADERS,
            json={key: source[key] for key in ("concept", "value", "reason")}
            | {
                "period": min(source["period"], dag.isoformat()),
                "document_id": added.json()["id"],
                "position": 1,
            },
        )
        assert saved.status_code == 201, saved.text


@pytest.mark.parametrize("koers", ["aanwezig", "herstel", "mislukt"])
def test_bevestiging_gebruikt_de_markt_van_de_handelsdag(runtime: Runtime, koers: str) -> None:
    effect = security(runtime, AHOLD, "AD", "EUR", failed_close=koers != "aanwezig")
    _marktwaarden(runtime, effect, date(2026, 1, 19))
    client = _client(runtime)
    dag = date(2026, 11, 29)
    document = _upload(client, effect, b"Nieuwe rente 4 procent.")
    nieuw = client.post(
        base(effect) + "/observations",
        headers=_HEADERS,
        json={
            "concept": "risicovrije_rente",
            "period": str(dag),
            "value": "0.04",
            "document_id": document,
            "position": 1,
            "reason": "Rente na de slotkoers",
        },
    )
    assert nieuw.status_code == 201, nieuw.text
    nu = datetime(2026, 11, 29, 12, tzinfo=UTC)
    if koers != "aanwezig":
        zonder = use_cases.confirmation(runtime.securities, runtime.evidence, effect, nu).overview
        assert next(m.on_date for m in zonder.market if m.concept == "risicovrije_rente") == dag
        fake = FakeEodhd()
        vrijdag = (200, _levering({"2026-11-27": "12.34"}))
        fake.answers["eod"] = vrijdag if koers == "herstel" else (503, b"")
        runtime.importer = EodhdClient("synthetisch", "http://eodhd.test/api", fake)
        retry = client.post(base(effect) + "/imports/eodhd/eod", headers=_HEADERS)
        assert retry.status_code == (200 if koers == "herstel" else 503)
        fake.answers["eod"] = vrijdag
    overzicht = use_cases.confirmation(runtime.securities, runtime.evidence, effect, nu).overview
    if koers == "mislukt":
        response = client.post(
            base(effect) + "/snapshots",
            headers=_HEADERS,
            json={"reference_date": dag.isoformat(), "prepared": True},
        )
        assert response.status_code == 201, response.text
        gemaakt = response.json()
        assert not any(v["concept"] == "slotkoers" for v in gemaakt["values"])
        # Buiten Inrichten probeert de snapshotroute de koers nog steeds zelf.
        alsnog = snapshot(client, effect, dag)
        assert (
            next(v["on_date"] for v in alsnog["values"] if v["concept"] == "risicovrije_rente")
            == "2026-01-19"
        )
    else:
        gemaakt = snapshot(client, effect, dag)
    markt = {m.concept: (str(m.value), str(m.on_date), m.source) for m in overzicht.market}
    assert len(markt) == 4
    assert markt["risicovrije_rente"][1] == (str(dag) if koers == "mislukt" else "2026-01-19")
    assert markt == {
        v["concept"]: (v["value"], v["on_date"], v["sources"][0]["source_path"])
        for v in gemaakt["values"]
        if v["concept"] in markt
    }
    if koers != "mislukt":
        assert any(m.warning for m in overzicht.market)


def test_heropening_verlopen_donderdagkoers_geeft_vrijdagmarkt(runtime: Runtime) -> None:
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _calendar(runtime, effect)
    client = _client(runtime)
    url = base(effect)
    fake = FakeEodhd()
    runtime.importer = EodhdClient("synthetisch", "http://eodhd.test/api", fake)
    nu = datetime(2026, 11, 29, 12, tzinfo=UTC)
    fake.answers["eod"] = (200, _levering({"2026-11-26": "12.34"}))
    with patch("aimm.sources.adapters.eodhd.datetime", wraps=datetime) as klok:
        klok.now.return_value = datetime(2026, 11, 26, 18, tzinfo=UTC)
        assert client.post(url + "/imports/eodhd/eod", headers=_HEADERS).status_code == 200
    _marktwaarden(runtime, effect, nu.date())
    document = _upload(client, effect, b"Vrijdagrente 4 procent.")
    nieuw = client.post(
        url + "/observations",
        headers=_HEADERS,
        json={
            "concept": "risicovrije_rente",
            "period": "2026-11-27",
            "value": "0.04",
            "document_id": document,
            "position": 1,
            "reason": "Rente van vrijdag",
        },
    )
    assert nieuw.status_code == 201, nieuw.text
    with patch("aimm.application.http.datetime", wraps=datetime) as klok:
        klok.now.return_value = nu
        data = client.get(url + "/company-data", headers=_HEADERS).json()
        assert "eod" in data["snapshot_refresh"]
        koers = next(d for d in data["datasets"] if d["dataset"] == "eod")
        assert koers["freshness"] == "stale" and koers["last_success"] and not koers["last_failure"]
        oud = client.get(url + "/confirmation", headers=_HEADERS).json()["market"]
        assert (
            next(m["on_date"] for m in oud if m["concept"] == "risicovrije_rente") == "2026-11-19"
        )
        fake.answers["eod"] = (200, _levering({"2026-11-27": "13.00"}))
        assert client.post(url + "/imports/eodhd/eod", headers=_HEADERS).status_code == 200
        bijgewerkt = client.get(url + "/company-data", headers=_HEADERS).json()
        assert "eod" not in bijgewerkt["snapshot_refresh"]
        markt = client.get(url + "/confirmation", headers=_HEADERS).json()["market"]
    assert next(m["on_date"] for m in markt if m["concept"] == "risicovrije_rente") == "2026-11-27"
    fake.urls.clear()
    gemaakt = client.post(
        url + "/snapshots",
        headers=_HEADERS,
        json={"reference_date": nu.date().isoformat(), "prepared": True},
    )
    assert gemaakt.status_code == 201, gemaakt.text
    assert not fake.urls
    getoond = {m["concept"]: (m["value"], m["on_date"], m["source"]) for m in markt}
    assert len(getoond) == 4
    assert getoond == {
        v["concept"]: (v["value"], v["on_date"], v["sources"][0]["source_path"])
        for v in gemaakt.json()["values"]
        if v["concept"] in getoond
    }


def test_herstel_fundamentals_toont_bank_voor_snapshot(runtime: Runtime) -> None:
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _calendar(runtime, effect)
    url = base(effect)
    client = _client(runtime)
    fake = FakeEodhd()
    runtime.importer = EodhdClient("synthetisch", "http://eodhd.test/api", fake)
    fake.answers["fundamentals"] = (503, b"")
    route = url + "/imports/eodhd/fundamentals"
    assert client.post(route, headers=_HEADERS).status_code == 503
    assert client.get(url + "/confirmation", headers=_HEADERS).json()["model_scope_reason"] is None
    data = client.get(url + "/company-data", headers=_HEADERS).json()
    assert "fundamentals" in data["snapshot_refresh"]
    payload = fundamentals_payload(["2025-12-29"], [])
    payload["General"]["GicGroup"] = "Banks"
    fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
    assert client.post(route, headers=_HEADERS).status_code == 200
    assert (
        "fundamentals"
        not in client.get(url + "/company-data", headers=_HEADERS).json()["snapshot_refresh"]
    )
    reden = client.get(url + "/confirmation", headers=_HEADERS).json()["model_scope_reason"]
    assert reden and "Bank" in reden
    fake.urls.clear()
    gemaakt = client.post(
        url + "/snapshots", headers=_HEADERS, json={"reference_date": None, "prepared": True}
    )
    assert gemaakt.status_code == 201, gemaakt.text
    assert gemaakt.json()["model_scope_reason"] == reden
    assert not fake.urls


def _levering(rijen: dict[str, str]) -> bytes:
    return json.dumps([{"date": d, "close": c} for d, c in rijen.items()]).encode()


def test_wisselkoers_draagt_p0_jaarkoers_en_nieuwe_analyse_in_rekenvaluta(  # noqa: PLR0915 — één keten
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _calendar(runtime, effect, "724500VALUTA00000001", currency="USD")
    fake = FakeEodhd()
    fake.answers["eod"] = (200, _levering(_KOERSEN))
    payload = fundamentals_payload([], ["2026-09-30"])
    payload["outstandingShares"]["quarterly"]["0"]["shares"] = 1
    fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
    for dataset in ("eod", "fundamentals"):
        use_cases.import_eodhd(
            runtime.securities, runtime.normalization, runtime.import_lock,
            EodhdClient("synthetisch", "http://eodhd.test/api", fake),
            security_id=effect, dataset=dataset, force=True, now=_IMPORT,
        )  # fmt: skip
    gevraagd: list[str] = []

    def wisselkoersen(url: str) -> tuple[int, bytes]:
        gevraagd.append(url)
        return 200, _levering(_WISSELKOERSEN)

    fx = use_cases.import_exchange_rate(
        runtime.securities, runtime.normalization, runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", wisselkoersen),
        security_id=effect, now=_IMPORT,
    )  # fmt: skip
    assert fx is not None and fx.outcome == "published"
    assert len(gevraagd) == 1 and "/eod/EURUSD.FOREX" in gevraagd[0]
    # De actuele EODHD-code geldt pas vanaf 2026, maar de levering bevat ook 2025.
    historisch = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, date(2025, 12, 28), _IMPORT
    )
    assert historisch.currency is not None and historisch.currency.listing_currency == "EUR"
    assert historisch.currency.delivery_id == fx.delivery_id
    assert {
        v.concept: (v.value, v.currency, v.sources[0].on_date)
        for v in historisch.values
        if v.concept in ("slotkoers", "wisselkoers")
    } == {
        "slotkoers": (Decimal("11.00"), "EUR", date(2025, 12, 24)),
        "wisselkoers": (Decimal("1.04"), "USD", date(2025, 12, 24)),
    }
    _marktwaarden(runtime, effect, date(2026, 11, 3))
    # De bèta-herlevering vraagt de bruto schuld van boekjaar 2025, in de rekenvaluta.
    client = _client(runtime)
    schuld = client.post(
        base(effect) + "/observations",
        headers=_HEADERS,
        json={
            "concept": "bruto_schuld_totaal",
            "period": "2025",
            "value": "65",
            "currency": "USD",
            "document_id": _upload(client, effect, b"Bruto schuld 2025: 65 USD, fictief.\n"),
            "position": 1,
            "reason": "Fictieve balans 2025.",
        },
    )
    assert schuld.status_code == 201, schuld.text
    selectie = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, date(2026, 11, 3), _IMPORT
    )
    eerste = _snapshot(runtime, effect, date(2026, 11, 3), 1)
    calls = _block_network(monkeypatch)

    # Eerste analyse zelf (zonder netwerk; de schrijver levert het fixture-aannamebestand):
    # de opgeslagen P0 en de jaarkoers voor de historische multiples in USD.
    opdracht = eerste_analyse.start(runtime.dossier, effect, "codex")
    assert opdracht.snapshot_id == eerste
    aannames = json.loads(json_tekst(invoer()).replace(P_EERSTE.isoformat(), "2026-11-03"))
    eerste_analyse.uitvoer(runtime.dossier, opdracht, Schrijver(leveringen=[aannames]))
    stand = _client(runtime).get(base(effect) + "/eerste-analyse", headers=_HEADERS).json()
    assert stand["opdracht"]["status"] == "gereed", stand["opdracht"]["reden"]
    with runtime.dossier() as dossier:
        (ouder,) = dossier.analytics.voor_effect(effect)
    assert ouder.snapshot_id == eerste
    opgelost = cast(dict[str, Any], ouder.opgeloste_invoer)
    assert opgelost["waarden"]["p0"] == Decimal("13.574")
    assert "13.574" in opgelost["herkomst"]["markt.beta"]["regel"]
    p0 = opgelost["herkomst"]["p0"]
    assert p0["valuta"] == "USD"
    assert p0["omrekening"] == {
        "oorspronkelijke_koers": Decimal("12.34"),
        "koersvaluta": "EUR",
        "koerseenheid": Decimal(1),
        "koersdatum": "2026-11-02",
        "valutapaar": "EUR → USD",
        "wisselkoers": Decimal("1.10"),
        "fx_datum": "2026-11-02",
        "oorzaak": None,
    }
    company_id = use_cases.get_security(runtime.securities, effect).company_id
    with runtime.dossier() as dossier:
        bron = dossier.evidence.snapshot(company_id, eerste)
        oud, reden = koersbereik(replace(ouder, presentatie=None), bron)
        assert ouder.presentatie and ouder.presentatie.bereik == oud and reden is None
        assert oud and (oud.low.close, oud.high.close) == (Decimal("11.44"), Decimal("13.574"))
    assert bron.currency and bron.currency.factors
    assert bron.currency.delivery_id == fx.delivery_id
    detail = client.get(f"{base(effect)}/snapshots/{eerste}", headers=_HEADERS).json()
    keuze = detail["calculation_currency"]["close_factor"]
    assert Decimal(keuze["factor"]) == Decimal("1.10")
    assert keuze["trade_date"] == "2026-11-02"
    assert keuze["source_path"] == "EURUSD.FOREX 2026-11-02.close"
    # Het oude formaat vormt de nulmeting voor alle bedragen, tekorten en herkomst.
    legacy_snapshot = replace(bron, currency=replace(bron.currency, factors=None))
    assert replace(snapshot_invoer(bron), bron=None) == replace(
        snapshot_invoer(legacy_snapshot), bron=None
    )
    assert koersbereik(replace(ouder, presentatie=None), legacy_snapshot) == (oud, None)
    # Een ouder snapshot heeft de koersrevisie, maar nog geen ingebedde koersreeks.
    revision = ScriptDirectory("migrations").get_revision("0057")
    assert revision
    with runtime._sessions.begin() as session:
        session.execute(
            text(
                "UPDATE evidence.snapshots SET completeness=completeness - 'analysis' WHERE id=:key"
            ),
            {"key": eerste},
        )
        revision.module.backfill(session)
    response_variant = client.post(
        f"/api/v1/securities/{effect}/analyses",
        headers=_HEADERS,
        json={
            "ouder_id": str(ouder.id),
            "snapshot_id": str(eerste),
            "normen": {"q": "0.11"},
            "reden": "Andere koopnorm op hetzelfde snapshot",
        },
    )
    assert response_variant.status_code == 201, response_variant.text
    with runtime.dossier() as dossier:
        op_variant = dossier.analytics.toon(UUID(response_variant.json()["id"]))
        assert op_variant.ouder_id == ouder.id
        assert op_variant.presentatie and op_variant.presentatie.bereik == oud
    assert rapport_usecase._lees(runtime.dossier, effect, op_variant.id).invoer().koersbereik == oud
    rapport = schema8(replace(rapportinvoer(), run=ouder, snapshot=bron, aanbeveling=None))
    tegel = rapport["business_page"]["price_quality_data"]["tiles"][0]
    assert tegel["label"] == "KOERS P0 · M"
    noten = [b for b in rapport["sources7"] if b["id"] in rapport["cover"]["price_refs"]]
    assert [b["soort"] for b in noten] == ["feit", "feit", "berekening"]
    assert all(
        t in noten[-1]["title"] for t in ("12.34 EUR", "1.10", "EUR → USD", "13.574", "2026-11-02")
    )
    pdf = render(rapport)
    assert pdf.startswith(b"%PDF-")
    (jaar,) = opgelost["aanvullend"]["historie"]
    assert (jaar["jaar"], jaar["koers"]["slotkoers"]) == ("2025", Decimal("11.44"))
    assert jaar["koers"]["omrekening"]["fx_datum"] == "2025-12-24"
    later = _snapshot(runtime, effect, date(2026, 11, 21), 2)

    # Nieuwe analyse bij valutaverschil: P0 in de rekenvaluta van de ouder.
    client = _client(runtime)
    pad = f"/api/v1/securities/{effect}/analyses"
    respons = client.post(
        pad, headers=_HEADERS, json={"ouder_id": str(ouder.id), "snapshot_id": str(later)}
    )
    assert respons.status_code == 201, respons.text
    with runtime.dossier() as dossier:
        variant = dossier.analytics.toon(UUID(respons.json()["id"]))
    nieuw = cast(dict[str, Any], variant.opgeloste_invoer)
    assert nieuw["waarden"]["p0"] == Decimal("15.60")
    herkomst = nieuw["herkomst"]["p0"]
    assert (herkomst["valuta"], herkomst["omrekening"]["wisselkoers"]) == ("USD", Decimal("1.20"))

    # Een latere EUR→GBP-import op dezelfde notering verdringt de EUR→USD-reeks niet.
    listing = use_cases.get_security(runtime.securities, effect).listings[0].id
    target = ImportTarget(listing, "EURGBP.FOREX", "GBP")
    client_gbp = EodhdClient(
        "synthetisch", "http://eodhd.test/api", lambda _: (200, _levering({"2026-11-20": "0.85"}))
    )
    request = provider_request(FX_DATASET, target.code, _IMPORT.date())
    response = client_gbp.fetch(request)
    with runtime.import_lock(), runtime.evidence() as evidence:
        pending = evidence.save_import(target, request, response)
    assert isinstance(pending, PendingDelivery) and pending.record.delivery_id is not None
    result = use_cases.process_delivery(
        runtime.normalization, runtime.import_lock, pending.record.delivery_id
    )
    assert result.outcome == "published"
    opnieuw = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, date(2026, 11, 21), _IMPORT
    ).snapshot
    assert opnieuw.id == later
    assert opnieuw.currency is not None and opnieuw.currency.pair == "EURUSD"
    assert ExchangeRate(date(2026, 11, 20), Decimal("1.20")) in opnieuw.currency.rates
    assert calls == []

    # Alleen de dagkeuze verandert, de volledige FX-levering blijft beschikbaar.
    dagkoers = normalization._price_factor
    uitgesloten = date(2026, 11, 2)
    with patch.object(
        normalization,
        "_price_factor",
        side_effect=lambda currency, day, quote, rates: dagkoers(
            currency, day, quote, {} if day == uitgesloten else rates
        ),
    ):
        gat = use_cases.make_snapshot(
            runtime.securities, runtime.normalization, effect, bron.reference_date, _IMPORT
        ).snapshot
        uitgesloten = date(2025, 12, 24)
        zonder_ultimo = use_cases.prepare_selection(
            runtime.securities, runtime.normalization, effect, bron.reference_date, _IMPORT
        ).freeze()
    assert use_cases.p0_weigering(zonder_ultimo) is None
    reden_ultimo = "Wisselkoers EUR → USD ontbreekt op de handelsdag 2025-12-24"
    ultimo = cast(dict[str, Any], snapshot_invoer(zonder_ultimo).historie[0]["koers"])
    assert ultimo["slotkoers"] is None and ultimo["omrekening"]["oorzaak"] == reden_ultimo
    assert koersbereik(replace(ouder, presentatie=None), zonder_ultimo) == (None, reden_ultimo)
    assert gat.currency and gat.currency.rates == bron.currency.rates
    assert ExchangeRate(date(2026, 11, 2), Decimal("1.10")) in gat.currency.rates
    assert not snapshot_invoer(gat).zoek("slotkoers")
    assert use_cases.p0_weigering(gat) == use_cases.WISSELKOERS_ONTBREEKT
    assert not any(v.concept == "wisselkoers" for v in gat.values)
    detail = client.get(f"{base(effect)}/snapshots/{gat.id}", headers=_HEADERS).json()
    keuze = detail["calculation_currency"]["close_factor"]
    assert keuze["factor"] is None
    assert keuze["reason"] == "Wisselkoers EUR → USD ontbreekt op de handelsdag 2026-11-02"
    assert koersbereik(replace(ouder, presentatie=None), gat) == (None, keuze["reason"])

    # Dezelfde peildatum, eerst een correctie en daarna een reeks zonder de handelsdag.
    dag = date(2026, 11, 21)
    fetched = datetime.now(UTC)
    for koers in ("1.25", None):
        reeks = {"2026-11-19": "1.18"}
        if koers:
            reeks["2026-11-20"] = koers
        fake.answers["eod"] = (200, _levering(reeks))
        with patch("aimm.sources.adapters.eodhd.datetime") as clock:
            clock.now.return_value = fetched
            fx_import = use_cases.import_exchange_rate(
                runtime.securities, runtime.normalization, runtime.import_lock,
                EodhdClient("synthetisch", "http://eodhd.test/api", fake),
                security_id=effect, now=_IMPORT,
            )  # fmt: skip
        assert fx_import and fx_import.outcome == "published" and fx_import.delivery_id
        snapshot = use_cases.make_snapshot(
            runtime.securities, runtime.normalization, effect, dag, _IMPORT
        ).snapshot
        assert snapshot.currency and snapshot.currency.delivery_id == fx_import.delivery_id
        assert snapshot.currency.pair == "EURUSD"
        rates = [v for v in snapshot.values if v.concept == "wisselkoers"]
        if koers:
            assert use_cases.p0_weigering(snapshot) is None
            (rate,) = rates
            (source,) = rate.sources
            assert source.source_path == "EURUSD.FOREX 2026-11-20.close"
            assert (rate.value, rate.currency, source.on_date, source.origin) == (
                Decimal(koers),
                "USD",
                date(2026, 11, 20),
                str(fx_import.delivery_id),
            )
        else:
            assert not rates
            assert use_cases.p0_weigering(snapshot) == use_cases.WISSELKOERS_ONTBREEKT
            assert snapshot.currency.rates == (ExchangeRate(date(2026, 11, 19), Decimal("1.18")),)
        assert use_cases.snapshot(runtime.securities, runtime.evidence, effect, later) == opnieuw
    with patch.object(Evidence, "snapshot", side_effect=AssertionError):
        assert (
            rapport_usecase.rapport_pdf(runtime.dossier, effect, ouder.id, aanbeveling_id="geen")
            == pdf
        )
    # Ook na beide herimports de oude selectie bevriezen en opnieuw doorrekenen.
    # Vergelijk vóór de opslag dezelfde run op basis van zijn invoerhash kan teruggeven.
    with (
        patch.object(normalization.SelectionInputs, "select", side_effect=AssertionError),
        patch.object(PostgresRunStore, "add") as bewaren,
    ):
        vast = use_cases.freeze_selection(runtime.evidence, company_id, selectie.id).snapshot
        assert vast == bron
        use_cases.analyse_run(
            runtime.dossier, ouder.aannames, effect_id=effect, snapshot_id=vast.id
        )
        # Reken dezelfde aannames ook door met alleen de oorspronkelijke valutareeks.
        with runtime.dossier() as dossier:
            security = dossier.securities.get_security(effect)
            use_cases.maak_run(dossier, security, legacy_snapshot, None, ouder.aannames)
        herhaald, nulmeting = (call.args[0] for call in bewaren.call_args_list)
        assert herhaald.opgeloste_invoer == ouder.opgeloste_invoer
        assert herhaald.uitvoer == ouder.uitvoer
        assert herhaald.presentatie == ouder.presentatie
        assert nulmeting.opgeloste_invoer == herhaald.opgeloste_invoer
        assert nulmeting.uitvoer == herhaald.uitvoer
        assert nulmeting.presentatie == herhaald.presentatie
    assert calls == []
