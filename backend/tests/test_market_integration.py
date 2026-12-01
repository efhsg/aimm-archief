"""Eén lokale keten: slotkoersvaluta, gedeelde bron, toegang en bronbehoud."""

import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from test_bevestiging_http_integration import _block_network, _counts
from test_kalender_integration import _legacy_identifier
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


@pytest.mark.parametrize("ambiguous", [False, True])
def test_valutainvoer_zonder_eenduidige_notering_schrijft_niets(
    runtime: Runtime,
    test_database_url: str,
    ambiguous: bool,
) -> None:
    listings: tuple[ListingInput, ...] = (ASML.listings[0],)
    if ambiguous:
        listings = (
            replace(
                ASML.listings[0],
                provider_identifiers=(
                    ProviderIdentifierInput("eodhd", "EEN.AS", date(2026, 1, 1)),
                ),
            ),
            ListingInput(
                "XNYS",
                "ASML",
                "USD",
                Decimal(1),
                (),
            ),
        )
    id_ = use_cases.create_security(runtime.securities, replace(ASML, listings=listings)).id
    if ambiguous:
        _legacy_identifier(test_database_url, id_, "XNYS", "TWEE.US")
    client = _client(runtime)
    doc = _upload(client, id_)
    before = _counts(test_database_url)
    denied = client.post(
        base(id_) + "/observations",
        headers=_HEADERS,
        json={
            "concept": "erp",
            "period": "2026-11-01",
            "value": "0.0463",
            "document_id": doc,
            "position": 1,
            "reason": "4,41% + 0,22%",
        },
    )
    assert denied.status_code == 422 and "slotkoersnotering" in denied.text
    denied = client.post(
        base(id_) + "/choices",
        headers=_HEADERS,
        json={"concept": "erp", "period": "2026-11-01", "source": "document", "reason": "proef"},
    )
    assert denied.status_code == 422 and "automatisch" in denied.text
    assert _counts(test_database_url) == before
    result = client.get(base(id_) + "/confirmation", headers=_HEADERS)
    assert result.status_code == 200, result.text
    rows = [
        r
        for r in result.json()["rows"]
        if r["concept"] in {"erp", "risicovrije_rente", "impliciet_indexrendement"}
    ]
    assert len(rows) == 3 and all(
        not r["values"] and "slotkoersnotering" in r["reason"] for r in rows
    )


@pytest.mark.parametrize("test_database_url", ["0033"], indirect=True)
@pytest.mark.schema_wijziging
def test_catalogusmigratie_laat_bestaand_snapshot_en_volledigheid_ongewijzigd(
    runtime: Runtime,
    test_database_url: str,
) -> None:
    security = use_cases.create_security(runtime.securities, ASML)
    id_ = uuid4()
    values: list[dict[str, Any]] = [
        {
            "concept": "slotkoers",
            "period": None,
            "on_date": "2026-11-28",
            "value": "12.34",
            "unit": "bedrag_per_aandeel",
            "currency": "EUR",
            "origin": "bevestigd",
            "sources": [],
            "document_confirmed": False,
            "choice_id": None,
            "choice_reason": None,
        }
    ]
    completeness = {
        "outcome": "volledig",
        "combinations": [
            {
                "concept": "slotkoers",
                "obligation": "V",
                "status": "beschikbaar",
                "period": None,
                "on_date": "2026-11-28",
                "value": "12.34",
                "reasons": [],
            }
        ],
        "concepts": [{"concept": "slotkoers", "obligation": "V", "required": 1, "available": 1}],
    }
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                INSERT INTO evidence.snapshots
                    (id, company_id, reference_date, catalog_version, outcome, fingerprint,
                     snapshot_values, completeness, recorded_at)
                VALUES (:id, :company, :day, 15, 'volledig', md5(CAST(:id AS text)),
                        CAST(:values AS jsonb), CAST(:completeness AS jsonb), :now)
            """),
                {
                    "id": id_,
                    "company": security.company_id,
                    "day": P,
                    "values": json.dumps(values),
                    "completeness": json.dumps(completeness),
                    "now": NOW,
                },
            )
        with engine.connect() as connection:
            before = connection.execute(
                text("SELECT * FROM evidence.snapshots WHERE id = :id"), {"id": id_}
            ).one()
        command.upgrade(Config("alembic.ini"), "head")
        with engine.connect() as connection:
            after = connection.execute(
                text("SELECT * FROM evidence.snapshots WHERE id = :id"), {"id": id_}
            ).one()
        assert before == after
        result = _client(runtime).get(base(security.id) + f"/snapshots/{id_}", headers=_HEADERS)
        assert result.status_code == 200, result.text
        assert result.json()["catalog_version"] == 15
        assert result.json()["outcome"] == "volledig"
        assert result.json()["completeness"] == completeness["combinations"]
        assert len(result.json()["values"]) == 1
    finally:
        engine.dispose()


@pytest.mark.parametrize("first_concept", ["risicovrije_rente", "ongeleverde_sectorbeta"])
def test_een_marktbron_voor_valuta_en_onderneming_in_beide_volgordes(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, first_concept: str
) -> None:
    first = security(runtime, AHOLD, "EERST", "EUR")
    second = security(runtime, ASML, "TWEEDE", "EUR")
    calls = _block_network(monkeypatch)
    client = _client(runtime)
    doc = _upload(client, first, b"ECB rente 3,5%; sector Retail (Grocery and Food), beta 0,70.")
    ordinary = _upload(client, first, b"Gewoon dossierdocument.")
    observations = {
        "risicovrije_rente": {"value": "0.035", "reason": "ECB rente"},
        "ongeleverde_sectorbeta": {"value": "0.70", "reason": "Retail (Grocery and Food)"},
    }
    order = [first_concept, *[key for key in observations if key != first_concept]]
    saved = {}
    for concept in order:
        response = client.post(
            base(first) + "/observations",
            headers=_HEADERS,
            json={"concept": concept, "period": "2026-01-09", "document_id": doc, "position": 1}
            | observations[concept],
        )
        assert response.status_code == 201, response.text
        saved[concept] = response.json()
    assert saved["ongeleverde_sectorbeta"]["currency"] is None
    assert saved["risicovrije_rente"]["currency"] == "EUR"
    own = snapshot(client, first)
    shared = snapshot(client, second)
    assert {v["concept"] for v in own["values"]} >= observations.keys()
    assert not any(v["concept"] == "ongeleverde_sectorbeta" for v in shared["values"])
    assert next(v for v in shared["values"] if v["concept"] == "risicovrije_rente") == next(
        v for v in own["values"] if v["concept"] == "risicovrije_rente"
    )
    listed = client.get(base(second) + "/documents", headers=_HEADERS).json()
    assert doc in {d["id"] for d in listed} and ordinary not in {d["id"] for d in listed}
    assert client.get(base(second) + f"/documents/{doc}", headers=_HEADERS).status_code == 200
    assert client.get(base(second) + f"/documents/{ordinary}", headers=_HEADERS).status_code == 404
    refused = client.post(
        base(second) + "/observations",
        headers=_HEADERS,
        json={
            "concept": "ongeleverde_sectorbeta",
            "period": "2026-01-09",
            "document_id": ordinary,
            "position": 1,
        }
        | observations["ongeleverde_sectorbeta"],
    )
    assert refused.status_code == 422, refused.text
    # De gedeelde rente is ook zonder bevestigde boekjaren beschikbaar in Bevestiging.
    confirmation = client.get(base(second) + "/confirmation", headers=_HEADERS).json()
    assert confirmation["calendar"] == []
    row = next(r for r in confirmation["rows"] if r["concept"] == "risicovrije_rente")
    assert row["values"][0]["value"] == "0.035" and row["on_date"] == "2026-01-09"
    assert calls == []


def test_historische_slotkoersvaluta_en_snapshotbron_na_valutawissel(  # noqa: PLR0915 — één keten
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    june = date(2026, 6, 30)
    then = datetime(2026, 6, 30, tzinfo=UTC)
    changing = use_cases.create_security(
        runtime.securities,
        replace(
            AHOLD,
            listings=(
                ListingInput(
                    "XAMS",
                    "OUD",
                    "EUR",
                    Decimal(1),
                    (ProviderIdentifierInput("eodhd", "OUD.AS", date(2026, 1, 1), june),),
                ),
                ListingInput(
                    "XNYS",
                    "NIEUW",
                    "USD",
                    Decimal(1),
                    (ProviderIdentifierInput("eodhd", "NIEUW.US", date(2026, 7, 1)),),
                ),
            ),
        ),
    ).id
    eur = security(runtime, ASML, "EURO", "EUR")
    usd = security(runtime, replace(ASML, isin="US0378331005"), "DOLLAR", "USD")
    for at, day in ((then, june), (NOW, P)):
        payload = json.dumps([{"date": day.isoformat(), "close": "12.34"}]).encode()

        def transport(url: str, data: bytes = payload) -> tuple[int, bytes]:
            return 200, data

        result = use_cases.import_eodhd(
            runtime.securities,
            runtime.evidence,
            runtime.import_lock,
            EodhdClient("synthetisch", "http://eodhd.test/api", transport),
            security_id=changing,
            dataset="eod",
            force=True,
            now=at,
        )
        assert result.record is not None and result.record.outcome == "published"
    calls = _block_network(monkeypatch)
    client = _client(runtime)
    docs = {}
    for owner, rate in ((eur, "0.03"), (usd, "0.04")):
        uploaded = client.post(
            base(owner) + "/documents",
            params={
                "filename": "rente.txt",
                "source_type": "statistiek",
                "source_url": "https://bron.example/rente",
            },
            content=f"Voorblad.\n\nRente {rate}, gepubliceerd op 1 juni 2026.".encode(),
            headers=_HEADERS | {"Content-Type": "text/plain"},
        )
        assert uploaded.status_code == 201, uploaded.text
        doc = uploaded.json()["id"]
        docs[owner] = doc
        response = client.post(
            base(owner) + "/observations",
            headers=_HEADERS,
            json={
                "concept": "risicovrije_rente",
                "period": "2026-06-01",
                "value": rate,
                "document_id": doc,
                "position": 2,
                "reason": "ECB bron, tweede passage",
            },
        )
        assert response.status_code == 201, response.text
    old = use_cases.make_snapshot(runtime.securities, runtime.evidence, changing, june, then)
    old_json = client.get(base(changing) + f"/snapshots/{old.snapshot.id}", headers=_HEADERS).json()
    # Ook een nieuw, vandaag gemaakt snapshot voor juni moet de oude notering gebruiken.
    historical = snapshot(client, changing, june)
    rate = next(v for v in historical["values"] if v["concept"] == "risicovrije_rente")
    assert rate == next(v for v in old_json["values"] if v["concept"] == "risicovrije_rente")
    assert (rate["value"], rate["currency"], rate["sources"][0]["position"]) == ("0.03", "EUR", 2)
    current = snapshot(client, changing)
    assert (
        next(v for v in current["values"] if v["concept"] == "risicovrije_rente")["value"] == "0.04"
    )
    doc = docs[eur]
    ordinary = _upload(client, eur, b"Afgeschermd dossierdocument.")
    params = {"snapshot_id": old_json["id"]}
    listed = client.get(base(changing) + "/documents", headers=_HEADERS).json()
    assert doc not in {d["id"] for d in listed}
    listed = client.get(base(changing) + "/documents", params=params, headers=_HEADERS).json()
    assert {d["id"] for d in listed} == {doc}
    assert listed[0]["origins"][0]["requested_url"] == "https://bron.example/rente"
    for suffix in ("", "/passages/2"):
        path = base(changing) + f"/documents/{doc}" + suffix
        assert client.get(path, headers=_HEADERS).status_code == 404
        assert client.get(path, params=params).status_code == 401
        opened = client.get(path, params=params, headers=_HEADERS)
        assert opened.status_code == 200, opened.text
        if suffix:
            assert opened.json()["text"] == "Rente 0.03, gepubliceerd op 1 juni 2026."
        else:
            assert b"Rente 0.03" in opened.content
        # Noch een ander snapshot, noch een ongebruikte bron verleent toegang.
        for snapshot_id in (current["id"], snapshot(client, eur)["id"], str(uuid4())):
            assert (
                client.get(path, params={"snapshot_id": snapshot_id}, headers=_HEADERS).status_code
                == 404
            )
        for unused in (ordinary, docs[usd]):
            assert (
                client.get(
                    base(changing) + f"/documents/{unused}" + suffix,
                    params=params,
                    headers=_HEADERS,
                ).status_code
                == 404
            )
    wrong_list = client.get(base(eur) + "/documents", params=params, headers=_HEADERS)
    assert wrong_list.status_code == 404
    unlocked = client.post(
        "/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": "http://aimm-test.localhost"}
    )
    assert unlocked.status_code == 204, unlocked.text
    assert client.get(base(changing) + f"/documents/{doc}", params=params).status_code == 200
    assert (
        client.get(base(changing) + f"/documents/{doc}/passages/2", params=params).status_code
        == 200
    )
    assert (
        client.get(base(changing) + f"/snapshots/{old.snapshot.id}", headers=_HEADERS).json()
        == old_json
    )
    assert calls == []
