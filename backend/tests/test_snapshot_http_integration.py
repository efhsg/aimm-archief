"""Snapshots via HTTP (F2.9) tegen PostgreSQL: geen leveranciersrequest, geen dubbel snapshot,
een weigering schrijft niets, waarden verliezen geen cijfers, alleen de eigen onderneming leest
het snapshot, en een oud snapshot blijft ongewijzigd leesbaar.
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
from test_evidence_integration import FakeEodhd
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _client, _scalar, _security, _upload

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.contracts import Dataset, FiscalPeriodInput
from aimm.securities.contracts import ListingInput

pytestmark = pytest.mark.integration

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


def test_maken_lijst_en_detail_vertalen_zonder_netwerk_en_tussen_effecten(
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
    assert refused.status_code == 422, refused.text  # peildatum in de toekomst
    assert after_refusal == before
    assert today.status_code == 201, today.text
    assert today.json()["reference_date"] == datetime.now(UTC).date().isoformat()
    assert listed.status_code == 200, listed.text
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
    assert body["source_rule"]["version"] == "esef-leidend-6"
    assert [c["outcome"] for c in body["source_rule"]["checks"]] == ["fout", "geslaagd"]
    # Effect B van dezelfde onderneming leest hetzelfde snapshot.
    assert via_other.status_code == 200, via_other.text
    assert via_other.json() == body
    # Effect C van een andere onderneming leest het snapshot niet.
    foreign_read = client.get(f"{_base(foreign)}/{today.json()['id']}", headers=_HEADERS)
    assert foreign_read.status_code == 404, foreign_read.text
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


_Q3_2026 = (
    FiscalPeriodInput("boekjaar", "2026", date(2025, 12, 29), date(2027, 1, 3), "proef"),
    FiscalPeriodInput(
        "kwartaal", "2026-Q3", date(2026, 6, 29), date(2026, 9, 27), "proef", date(2026, 9, 30)
    ),
)
# Een afwijkend boekjaareinde: 28 december, met EODHD-sleutel 31 december; geen Q4-regel.
_FY_2025 = (
    FiscalPeriodInput(
        "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "proef", date(2025, 12, 31)
    ),
)


# De leeftijd van de aandelenstand telt vanaf de kwartaaldatum die EODHD noemt, ook als
# het vastgelegde kwartaal of boekjaar eerder eindigt.
@pytest.mark.parametrize(
    ("day", "expected", "vendor_shares", "label", "fiscal"),
    [
        (date(2026, 11, 19), (True, True), 865_000_000, "2026-09-30", ()),
        # zeven dagen oud
        (date(2026, 11, 24), (True, True), 865_000_000, "2026-09-30", ()),
        (date(2026, 11, 25), (False, True), 865_000_000, "2026-09-30", ()),
        pytest.param(
            date(2026, 11, 19), (True, True), 881_000_000, "2026-09-30", (),
            id="afwijkende-AD-stand",
        ),
        pytest.param(
            date(2026, 9, 27), (False, False), 881_000_000, "2026-09-30", _Q3_2026,
            id="kwartaaleinde-voor-EODHD-datum",
        ),
        pytest.param(
            date(2027, 1, 28), (False, True), 881_000_000, "2026-09-30", _Q3_2026,
            id="120-dagen",
        ),
        pytest.param(
            date(2027, 1, 29), (False, False), 881_000_000, "2026-09-30", _Q3_2026,
            id="121-dagen",
        ),
        pytest.param(
            date(2026, 4, 30), (False, True), 893_000_000, "2025-12-31", _FY_2025,
            id="boekjaareinde-120-dagen",
        ),
        pytest.param(
            date(2026, 5, 1), (False, False), 893_000_000, "2025-12-31", _FY_2025,
            id="boekjaareinde-121-dagen",
        ),
    ],
)  # fmt: skip
def test_snapshot_vult_peildatum_uit_opgeslagen_notering_aan(  # noqa: PLR0913
    runtime: Runtime,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    *,
    day: date,
    expected: tuple[bool, bool],
    vendor_shares: int,
    label: str,
    fiscal: tuple[FiscalPeriodInput, ...],
) -> None:
    security_id = _security(runtime, AHOLD, ("eodhd", "AD.AS"))
    fake = FakeEodhd()
    fake.answers["eod"] = (200, b'[{"date":"2026-11-17","close":31.125,"adjusted_close":30}]')
    fake.answers["fundamentals"] = (
        200,
        b"""{"General": {}, "outstandingShares": {
        "annual": {"0": {"dateFormatted":"2026-12-31","shares":880000000}},
        "quarterly": {"0": {"dateFormatted":"%s","shares":%d}}
    }}"""
        % (label.encode(), vendor_shares),
    )
    source = EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake)
    now = datetime(2027, 1, 29, tzinfo=UTC)
    for dataset in ("eod", "fundamentals"):
        imported = use_cases.import_eodhd(
            runtime.securities,
            runtime.evidence,
            runtime.import_lock,
            source,
            security_id=security_id,
            dataset=dataset,
            force=True,
            now=now,
        )
        assert imported.record is not None and imported.record.outcome == "published"
    for period in fiscal:
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security_id, period)
    calls = _block_network(monkeypatch)
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, day, now
    ).snapshot
    response = client.get(f"{_base(security_id)}/{snapshot.id}", headers=_HEADERS)
    assert response.status_code == 200, response.text
    body = response.json()
    has_close, has_shares = expected
    for concept, present, amount, actual_date, action in (
        ("slotkoers", has_close, "31.125", "2026-11-17", "importeer koersen"),
        (
            "aandelen_uitstaand",
            has_shares,
            str(vendor_shares),
            label,
            "importeer fundamentals",
        ),
    ):
        [coverage] = [
            row
            for row in body["completeness"]
            if row["concept"] == concept and row["obligation"] == "V"
        ]
        assert coverage["on_date"] == day.isoformat()
        values = [
            value
            for value in body["values"]
            if value["concept"] == concept and value["on_date"] == day.isoformat()
        ]
        if present:
            [value] = values
            assert coverage["status"] == "beschikbaar"
            assert Decimal(str(coverage["value"])) == Decimal(amount)
            assert value["sources"][0]["on_date"] == actual_date
            assert value["sources"][0]["source"] == "eodhd"
        else:
            assert values == []
            assert coverage["status"] == "ontbrekend"
            assert action in coverage["reasons"][0]
    assert calls == []


def _import(
    runtime: Runtime, security_id: UUID, fake: FakeEodhd, now: datetime, dataset: Dataset
) -> None:
    source = EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake)
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        source,
        security_id=security_id,
        dataset=dataset,
        force=True,
        now=now,
    )
    assert imported.record is not None and imported.record.outcome == "published"


def _shares(body: dict[str, Any], on_date: str) -> list[tuple[str, str, str]]:
    return [
        (value["value"], source["source_path"], source["on_date"])
        for value in body["values"]
        if value["concept"] == "aandelen_uitstaand" and value["on_date"] == on_date
        for source in value["sources"]
    ]


def test_jaarstand_draagt_eodhd_datum_en_peildatum_niet_later(
    runtime: Runtime, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R4-F1: boekjaar tot 28 december, EODHD-stand op 31 december."""
    security_id = _security(runtime, AHOLD, ("eodhd", "AD.AS"))
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (
        200,
        b"""{"General": {}, "outstandingShares": {
        "annual": {"0": {"dateFormatted":"2025-12-31","shares":893000000}},
        "quarterly": {"0": {"dateFormatted":"2025-12-31","shares":893000000},
                      "1": {"dateFormatted":"2025-09-30","shares":895000000}}
    }}""",
    )
    now = datetime(2026, 5, 1, tzinfo=UTC)
    _import(runtime, security_id, fake, now, "fundamentals")
    for period in _FY_2025:
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security_id, period)
    calls = _block_network(monkeypatch)
    bodies = {}
    for day in (date(2025, 12, 28), date(2026, 4, 30)):
        made = use_cases.make_snapshot(runtime.securities, runtime.evidence, security_id, day, now)
        response = client.get(f"{_base(security_id)}/{made.snapshot.id}", headers=_HEADERS)
        assert response.status_code == 200, response.text
        bodies[day] = response.json()
    # Peildatum op het boekjaareinde: de stand van 31 december ligt erna en telt niet.
    assert _shares(bodies[date(2025, 12, 28)], "2025-12-28") == [
        ("895000000", "outstandingShares.quarterly.1.shares", "2025-09-30")
    ]
    # Later: de jaarstand op 28 december draagt de kwartaaldatum die EODHD noemt.
    year_end = _shares(bodies[date(2026, 4, 30)], "2025-12-28")
    assert year_end and all(row[0] == "893000000" for row in year_end), year_end
    assert {row[2] for row in year_end} == {"2025-12-31"}
    assert _shares(bodies[date(2026, 4, 30)], "2026-04-30") == [
        ("893000000", "outstandingShares.quarterly.0.shares", "2025-12-31")
    ]
    assert calls == []


def test_slotkoers_uit_eerdere_levering_als_nieuwste_haar_mist(
    runtime: Runtime, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R4-F2: het vijfjaarsvenster van de nieuwste import is de peildatum voorbij."""
    security_id = _security(runtime, AHOLD, ("eodhd", "AD.AS"))
    first, latest = FakeEodhd(), FakeEodhd()
    first.answers["eod"] = (200, b'[{"date":"2021-11-17","close":28.5,"adjusted_close":20}]')
    latest.answers["eod"] = (200, b'[{"date":"2021-11-25","close":29.0,"adjusted_close":21}]')
    _import(runtime, security_id, first, datetime(2026, 11, 18, tzinfo=UTC), "eod")
    now = datetime(2026, 11, 26, tzinfo=UTC)
    _import(runtime, security_id, latest, now, "eod")
    calls = _block_network(monkeypatch)
    rows = []
    for day in (date(2021, 11, 19), date(2021, 11, 25), date(2021, 11, 15)):
        made = use_cases.make_snapshot(runtime.securities, runtime.evidence, security_id, day, now)
        body = client.get(f"{_base(security_id)}/{made.snapshot.id}", headers=_HEADERS).json()
        [coverage] = [
            r
            for r in body["completeness"]
            if r["concept"] == "slotkoers" and r["obligation"] == "V"
        ]
        sources = [
            (s["value"], s["on_date"])
            for v in body["values"]
            if v["concept"] == "slotkoers"
            for s in v["sources"]
        ]
        rows.append((coverage["status"], sources))
    assert rows == [
        ("beschikbaar", [("28.5", "2021-11-17")]),
        ("beschikbaar", [("29.0", "2021-11-25")]),
        ("ontbrekend", []),
    ]
    assert calls == []


def test_kwartaalstand_uit_eerdere_levering_als_nieuwste_haar_mist(
    runtime: Runtime, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R5-F1: de nieuwste fundamentalsimport laat de stand van 30 september weg."""
    security_id = _security(runtime, AHOLD, ("eodhd", "AD.AS"))
    first, latest = FakeEodhd(), FakeEodhd()
    first.answers["fundamentals"] = (
        200,
        b"""{"General": {}, "outstandingShares": {"quarterly": {
        "0": {"dateFormatted":"2026-09-30","shares":890000000}}}}""",
    )
    latest.answers["fundamentals"] = (
        200,
        b"""{"General": {}, "outstandingShares": {"quarterly": {
        "0": {"dateFormatted":"2026-06-30","shares":891000000}}}}""",
    )
    _import(runtime, security_id, first, datetime(2026, 11, 18, tzinfo=UTC), "fundamentals")
    now = datetime(2026, 11, 19, 12, tzinfo=UTC)
    _import(runtime, security_id, latest, now, "fundamentals")
    calls = _block_network(monkeypatch)
    rows = []
    for day in (date(2026, 11, 19), date(2027, 1, 29)):
        later = max(now, datetime(day.year, day.month, day.day, 12, tzinfo=UTC))
        made = use_cases.make_snapshot(
            runtime.securities, runtime.evidence, security_id, day, later
        )
        body = client.get(f"{_base(security_id)}/{made.snapshot.id}", headers=_HEADERS).json()
        rows.append(_shares(body, day.isoformat()))
    assert rows == [
        [("890000000", "outstandingShares.quarterly.0.shares", "2026-09-30")],
        [],  # 121 dagen na 30 september; 30 juni is nog ouder
    ]
    assert calls == []


@pytest.mark.parametrize("later_import", [False, True], ids=["een-levering", "nieuwe-import"])
def test_keuze_op_boekjaareinde_houdt_eodhd_kwartaaldatum(
    runtime: Runtime, client: TestClient, monkeypatch: pytest.MonkeyPatch, later_import: bool
) -> None:
    """R5-F2: peildatum op het boekjaareinde met een EODHD-keuze voor de jaarstand; R6-F1: een
    nieuwere fundamentalsimport zonder de gekozen stand laat de keuze haar bron en datum."""
    security_id = _security(runtime, AHOLD, ("eodhd", "AD.AS"))
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (
        200,
        b"""{"General": {}, "outstandingShares": {
        "annual": {"0": {"dateFormatted":"2025-12-31","shares":893000000}}}}""",
    )
    now = datetime(2026, 5, 1, tzinfo=UTC)
    _import(runtime, security_id, fake, now, "fundamentals")
    for period in _FY_2025:
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security_id, period)
    base = f"/api/v1/securities/{security_id}"
    # Een afwijkende documentwaarde maakt een keuze nodig; de analist kiest EODHD.
    observed = client.post(
        f"{base}/observations",
        json={
            "concept": "aandelen_uitstaand", "period": "2025", "value": "890000000",
            "document_id": _upload(client, security_id), "position": 1, "reason": "proef",
        },
        headers=_HEADERS,
    )  # fmt: skip
    assert observed.status_code == 201, observed.text
    rows = client.get(f"{base}/confirmation", headers=_HEADERS).json()["rows"]
    row = next(
        r for r in rows if r["concept"] == "aandelen_uitstaand" and r["on_date"] == "2025-12-28"
    )
    [value] = [v for v in row["values"] if v["source"] == "eodhd"]
    chosen = client.post(
        f"{base}/choices",
        json={
            "concept": "aandelen_uitstaand", "period": row["period_label"], "source": "eodhd",
            "reason": "Proef", "origin": value["origin"], "source_path": value["source_path"],
            "value": value["value"],
        },
        headers=_HEADERS,
    )  # fmt: skip
    assert chosen.status_code == 201, chosen.text
    # Na intrekking van de documentwaarde draagt alleen EODHD de keuze nog.
    withdrawn = client.post(
        f"{base}/observations/{observed.json()['id']}/withdrawal",
        json={"reason": "proef"},
        headers=_HEADERS,
    )
    assert withdrawn.status_code == 200, withdrawn.text
    if later_import:
        fake.answers["fundamentals"] = (
            200,
            b"""{"General": {}, "outstandingShares": {
            "annual": {"0": {"dateFormatted":"2024-12-31","shares":900000000}}}}""",
        )
        now += timedelta(hours=1)
        _import(runtime, security_id, fake, now, "fundamentals")
    calls = _block_network(monkeypatch)
    made = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, date(2025, 12, 28), now
    )
    body = client.get(f"{_base(security_id)}/{made.snapshot.id}", headers=_HEADERS).json()
    [kept] = [
        v
        for v in body["values"]
        if v["concept"] == "aandelen_uitstaand" and v["on_date"] == "2025-12-28"
    ]
    assert kept["origin"] == "keuze"
    assert [s["origin"] for s in kept["sources"]] == [value["origin"]]
    assert _shares(body, "2025-12-28") == [
        ("893000000", "outstandingShares.annual.0.shares", "2025-12-31")
    ]
    assert calls == []
