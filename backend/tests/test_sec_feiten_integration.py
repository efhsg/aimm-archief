"""10-K-aanvulling via de dossierroute tot en met een opgeslagen, volledig snapshot."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic.script import ScriptDirectory
from test_evidence_integration import FakeEodhd, _security
from test_evidence_normalization import fundamentals_payload
from test_import_http_integration import _SECRET, client
from test_kwartaal_uit_sec_10q import ACCN, EINDE, _tienq
from test_sec_feiten import (
    ACCESSION,
    LEASE_SCHEDULE,
    PRETAX,
    PREVIOUS_ACCESSION,
    companyfacts,
    fact,
    previous_fact,
)

from aimm.analytics.kasbrug import gerealiseerd
from aimm.analytics.rapportinvoer import kasbasis
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.evidence import Evidence
from aimm.application.use_cases import (
    create_security,
    get_security,
    import_sec_facts,
    make_snapshot,
    prepare_selection,
    snapshot_invoer,
)
from aimm.evidence.contracts import (
    NORMALIZATION_VERSION,
    SEC_NORMALIZATION_VERSION,
    CompanyDataset,
    ImportRecord,
    ImportTarget,
    ProviderRequest,
    ProviderResponse,
    Selection,
    Snapshot,
    SourceListings,
)
from aimm.normalization import api as normalization
from aimm.securities.contracts import CreateSecurity, ListingInput, ProviderIdentifierInput
from aimm.sources.adapters.eodhd import EodhdClient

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
    balances = payload["Financials"]["Balance_Sheet"]["yearly"]
    for row in balances.values():
        row["totalAssets"] = "100000.00"
    eodhd_year = balances["2025-12-31"]
    eodhd_year["inventory"] = inventory
    eodhd_year["shortTermInvestments"] = None
    payload["Financials"]["Income_Statement"]["yearly"]["2024-12-31"].update(
        interestExpense=0, interestIncome=0
    )
    payload["General"]["CIK"] = cik
    return json.dumps(payload).replace('"EUR"', json.dumps(currency)).encode()


def _sec_without_10k(calls: list[ProviderRequest]) -> Any:
    def fetch(request: ProviderRequest) -> ProviderResponse:
        calls.append(request)
        payload = companyfacts(Assets=[fact(100, form="20-F")])
        return ProviderResponse(datetime.now(UTC), 200, payload.encode(), 1)

    return fetch


def _rows(body: dict[str, Any]) -> dict[str, Any]:
    return {row["concept"]: row for row in body["rows"] if row["period_label"] == "2025"}


@pytest.mark.parametrize("use_schedule", [False, True], ids=["jaaraflossing", "vorige-10k"])
def test_sec_vult_fiserv_aan_tot_een_volledig_snapshot(  # noqa: PLR0915 — één dossier door de hele keten
    dossier: tuple[Runtime, FakeEodhd],
    monkeypatch: pytest.MonkeyPatch,
    use_schedule: bool,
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

    # Het snapshot haalt de afwezige SEC-feiten eerst op; zonder 10-K blijven ze leeg.
    monkeypatch.setattr(runtime.sec_company_facts, "fetch", _sec_without_10k([]))
    before = snapshot()
    calculation = before["calculation_currency"]
    assert (calculation["currency"], calculation["year"], calculation["source"]) == (
        "USD",
        "2025",
        "EODHD",
    )
    assert {
        row["concept"]
        for row in before["completeness"]
        if row["obligation"] == "V" and row["status"] != "beschikbaar"
    } == _EXPECTED.keys()

    calls = []
    lease_facts = {LEASE_SCHEDULE: [previous_fact(345_000_000)]}
    if use_schedule:
        lease_facts["FinanceLeaseLiability"] = [fact(800_000_000)]
    else:
        lease_facts["FinanceLeasePrincipalPayments"] = [fact(345_000_000, start="2025-01-01")]
    payload = companyfacts(**{
        PRETAX: [fact(4_264_000_000, start="2025-01-01")],
        "MinorityInterest": [fact(17_000_000)],
        "InventoryNet": [fact(360, end="2024-12-31")],
        "ShortTermInvestments": [fact(0)],
    }, **lease_facts)  # fmt: skip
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
        report_id = (
            PREVIOUS_ACCESSION if use_schedule and concept == "leasebetalingen" else ACCESSION
        )
        assert f"10-K {report_id}" in value["source_path"]
    row_2024 = next(
        row
        for row in confirmed["rows"]
        if row["concept"] == "voorraden" and row["period_label"] == "2024"
    )
    # Besluit D2: SEC gaat voor EODHD, ook als EODHD het jaar al levert.
    assert [value["source"] for value in row_2024["values"]] == ["sec", "eodhd"]

    day = date.fromisoformat(_DATE)
    selected = prepare_selection(
        runtime.securities, runtime.normalization, security_id, day, datetime.now(UTC)
    )
    with runtime.evidence() as evidence:
        assert len(evidence.snapshots(selected.company_id)) == 1
        assert evidence.selection(selected.company_id, selected.id) == selected
    assert selected.completeness.outcome == "volledig"
    assert selected.year_end_closes is not None
    assert {
        v.concept: v.value
        for v in selected.values
        if v.period
        and v.period.label == "2025"
        and v.concept in ("leasebetalingen", "leaseaflossingen")
    } == {"leasebetalingen": Decimal(345_000_000), "leaseaflossingen": Decimal(345_000_000)}
    leasebron = next(
        v.sources[0]
        for v in selected.values
        if v.concept == "leasebetalingen" and v.period and v.period.label == "2025"
    )
    assert leasebron.lease_outside_cfo is (None if use_schedule else True)
    assert leasebron.available_on == (date(2025, 2, 20) if use_schedule else date(2026, 2, 17))
    after = snapshot()  # SEC is actueel: geen nieuwe request
    assert after["outcome"] == "volledig"
    assert all(
        row["status"] == "beschikbaar" for row in after["completeness"] if row["obligation"] == "V"
    )
    rente = {"rentelasten_totaal", "rentebaten"}
    assert {
        row["concept"]
        for row in after["completeness"]
        if (row["period"] or {}).get("label") == "2024"
        and row["status"] == "ongeldig"
        and any("leveranciersnul zonder bevestiging" in reason for reason in row["reasons"])
    } >= rente
    assert not any(
        row["concept"] in rente and (row["period"] or {}).get("label") == "2024"
        for row in after["values"]
    )
    assert {"voorraden", "kortlopende_beleggingen", "betaalde_rente_buiten_cfo"} <= {
        row["concept"]
        for row in after["values"]
        if Decimal(row["value"]) == 0 and any(s["source"] == "sec" for s in row["sources"])
    }
    for concept in ("leasebetalingen", "leaseaflossingen"):
        (lease,) = [
            row
            for row in after["values"]
            if row["concept"] == concept and (row["period"] or {}).get("label") == "2025"
        ]
        (source,) = lease["sources"]
        assert (Decimal(lease["value"]), source["source"]) == (Decimal(345_000_000), "sec")
        if use_schedule:
            assert f"10-K {PREVIOUS_ACCESSION} · us-gaap:{LEASE_SCHEDULE}" in source["source_path"]
            assert "toen geplande betalingen" in source["source_path"]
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
    # Besluit D2: de 10-K telt; de nieuwe EODHD-waarde staat ernaast, met melding.
    inventory = _rows(http.get(f"{base}/confirmation").json())["voorraden"]
    assert [(v["source"], Decimal(v["value"])) for v in inventory["values"]] == [
        ("sec", Decimal(0)),
        ("eodhd", Decimal(50)),
    ]
    assert "EODHD wijkt af: 50" in (inventory["notice"] or "")
    assert after == http.get(f"{base}/snapshots/{after['id']}").json()

    for amount, expected in ((345_000_000, "bevestigd"), (340_000_000, "conflict")):
        document = http.post(
            f"{base}/documents",
            params={"filename": "bron.txt", "source_type": "jaarverslag"},
            content=f"Leasebetalingen {amount}".encode(),
            headers={"Content-Type": "text/plain"},
        )
        assert document.status_code == 201, document.text
        response = http.post(
            f"{base}/observations",
            json={
                "concept": "leasebetalingen",
                "period": "2025",
                "value": str(amount),
                "currency": "USD",
                "document_id": document.json()["id"],
                "position": 1,
                "reason": "10-K",
            },
        )
        assert response.status_code == 201, response.text
        lease = _rows(http.get(f"{base}/confirmation").json())["leasebetalingen"]
        assert lease["status"] == expected
        if expected == "bevestigd":
            withdrawn = http.post(
                f"{base}/observations/{response.json()['id']}/withdrawal",
                json={"reason": "Vergelijk met de afwijkende documentwaarde"},
            )
            assert withdrawn.status_code == 200, withdrawn.text

    # Besluit D2: SEC gaat voor het document; het verschil is een melding.
    assert lease["values"][0]["source"] == "sec"
    assert Decimal(lease["values"][0]["value"]) == Decimal(345_000_000)
    assert "document wijkt af: 340000000" in (lease["notice"] or "")
    assert lease["usable"]


@pytest.mark.parametrize("eodhd_jaarstand", [False, True], ids=["zonder-eodhd", "met-eodhd"])
def test_sec_aandelenstand_draagt_balansdatum_tot_in_historische_koers(
    dossier: tuple[Runtime, FakeEodhd], monkeypatch: pytest.MonkeyPatch, eodhd_jaarstand: bool
) -> None:
    """Zonder EODHD-jaarstand bepaalt de SEC-stand de balansdatum; met een afwijkende
    EODHD-jaarstand telt SEC toch (besluit D2: SEC vóór EODHD), met het verschil als melding
    in het snapshot."""
    runtime, eodhd = dossier
    http = client(runtime)
    security_id = _security(runtime)
    base = f"/api/v1/securities/{security_id}"
    end, key = "2026-01-25", "2026-01-31"
    payload = fundamentals_payload([key], ["2025-12-31"])
    payload["General"]["CIK"] = "1045810"
    payload["Financials"]["Balance_Sheet"]["yearly"][key]["totalAssets"] = 100_000
    if not eodhd_jaarstand:
        payload["outstandingShares"]["annual"] = {}
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())
    eodhd.answers["eod"] = (
        200,
        b'[{"date":"2026-01-23","close":"187.67"},{"date":"2026-01-30","close":"191.13"},'
        b'{"date":"2026-02-27","close":"177.19"}]',
    )
    for dataset in ("fundamentals", "eod"):
        assert http.post(f"{base}/imports/eodhd/{dataset}").json()["last_success"]

    concept = "aandelen_uitstaand"

    def fetch(_request: ProviderRequest) -> ProviderResponse:
        balance = {"end": end, "filed": "2026-02-25"}
        filing = json.loads(companyfacts(Assets=[fact(100_000, **balance)]))
        filing["facts"]["us-gaap"]["CommonStockSharesOutstanding"] = {
            "units": {"shares": [fact(24_304_000_000, **balance)]}
        }
        return ProviderResponse(datetime.now(UTC), 200, json.dumps(filing).encode(), 1)

    monkeypatch.setattr(runtime.sec_company_facts, "fetch", fetch)
    assert http.post(f"{base}/imports/sec").json()["status"]["last_success"]
    confirmation = http.get(f"{base}/confirmation").json()
    (shares,) = [row for row in confirmation["rows"] if row["concept"] == concept]
    if not eodhd_jaarstand:
        assert (shares["on_date"], shares["period_label"], shares["usable"]) == (end, "2025", True)

    response = http.post(f"{base}/snapshots", json={"reference_date": _DATE})
    assert response.status_code == 201, response.text
    with runtime.dossier() as state:
        company_id = state.securities.get_security(security_id).company_id
        snapshot = state.evidence.snapshot(company_id, UUID(response.json()["id"]))
        (year,) = snapshot_invoer(state, snapshot).historie
    (stand,) = [
        v for v in snapshot.values if v.concept == concept and v.on_date != snapshot.reference_date
    ]
    if eodhd_jaarstand:
        assert (stand.value, stand.sources[0].source) == (Decimal(24_304_000_000), "sec")
        assert "EODHD wijkt af: 881000000" in (stand.notice or "")
        return
    assert (stand.on_date, stand.sources[0].source) == (date.fromisoformat(end), "sec")
    assert year["einde"] == end
    values, close = year["waarden"], year["koers"]
    assert isinstance(values, dict) and isinstance(close, dict)
    assert values[concept] == Decimal(24_304_000_000)
    assert values["netto_omzet"] == Decimal(1000)
    assert (close["handelsdatum"], close["slotkoers"]) == ("2026-01-23", Decimal("187.67"))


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


def test_snapshot_importeert_eerst_verouderde_bedrijfsdata(
    dossier: tuple[Runtime, FakeEodhd], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bugfix snapshot-op-actuele-bedrijfsdata: "Snapshot maken" importeert alleen verouderde
    of afwezige `eod`, `fundamentals` en `sec`; een mislukte import houdt het snapshot niet
    tegen en staat als import geregistreerd."""
    runtime, eodhd = dossier
    http = client(runtime)
    base = f"/api/v1/securities/{_security(runtime)}"
    eodhd.answers["eod"] = (200, b'[{"date":"2026-02-27","close":50}]')
    eodhd.answers["fundamentals"] = (200, _fundamentals(cik="798354", inventory=50))
    for dataset in ("eod", "fundamentals"):
        assert http.post(f"{base}/imports/eodhd/{dataset}").status_code == 200
    sec_calls: list[ProviderRequest] = []
    monkeypatch.setattr(runtime.sec_company_facts, "fetch", _sec_without_10k(sec_calls))

    def snapshot(status: int) -> dict[str, Any]:
        response = http.post(f"{base}/snapshots", json={"reference_date": _DATE})
        assert response.status_code == status, response.text
        return dict(response.json())

    def inventory(body: dict[str, Any]) -> Decimal:
        (value,) = [
            v
            for v in body["values"]
            if v["concept"] == "voorraden" and v["on_date"] == "2025-12-31"
        ]
        return Decimal(value["value"])

    def age_fundamentals() -> None:
        with runtime._engine.begin() as connection:
            connection.exec_driver_sql(
                "UPDATE evidence.imports SET fetched_at = %s WHERE dataset = 'fundamentals'",
                (datetime.now(UTC) - timedelta(days=2),),
            )

    first = snapshot(201)  # alleen de afwezige SEC-feiten worden opgehaald
    assert (len(eodhd.urls), len(sec_calls), inventory(first)) == (3, 1, Decimal(50))
    # Alle datasets actueel, ook `sec`: geen leveranciersrequest.
    assert snapshot(200)["id"] == first["id"]
    assert (len(eodhd.urls), len(sec_calls)) == (3, 1)

    # Verouderde fundamentals: eerst importeren, dan de nieuwe waarde vastleggen.
    age_fundamentals()
    eodhd.answers["fundamentals"] = (200, _fundamentals(cik="798354", inventory=70))
    fresh = snapshot(201)
    assert (len(eodhd.urls), inventory(fresh)) == (4, Decimal(70))
    assert "/fundamentals/" in eodhd.urls[-1]
    # Het snapshot is vastgelegd na de import: Activiteit noemt het niet verouderd.
    assert http.get(f"{base}/activiteit").json()["snapshot_verouderd"] is False

    # Een mislukte import: toch het snapshot op de lokale data, de mislukking geregistreerd.
    age_fundamentals()
    eodhd.answers["fundamentals"] = (500, b"")
    assert snapshot(200)["id"] == fresh["id"]
    assert len(eodhd.urls) > 4
    with runtime._engine.begin() as connection:
        outcome = connection.exec_driver_sql(
            "SELECT outcome FROM evidence.imports WHERE dataset = 'fundamentals' "
            "ORDER BY fetched_at DESC LIMIT 1"
        ).scalar()
    assert outcome == "failed"


def _revision_payload(cik: str, amount: int) -> bytes:
    data = json.loads(_fundamentals(cik=cik, inventory=None))
    data["General"]["Sector"] = cik
    data["Financials"]["Income_Statement"]["yearly"]["2025-12-31"]["totalRevenue"] = amount * 100
    return json.dumps(data).encode()


def _company_facts(amount: int) -> bytes:
    data = json.loads(_tienq(EINDE, "EUR"))
    tags = data["facts"]["us-gaap"]
    tags["MinorityInterest"] = {"units": {"EUR": [fact(amount)]}}
    tags["InventoryNet"]["units"]["EUR"][0]["val"] = amount + 1
    return json.dumps(data).encode()


def _check_sources(
    result: Snapshot, fundamentals: ImportRecord, sec: ImportRecord, amount: int
) -> None:
    assert (fundamentals.normalization_version, sec.normalization_version) == (
        NORMALIZATION_VERSION,
        SEC_NORMALIZATION_VERSION,
    )
    rows = {
        (v.concept, v.period.end if v.period else v.sources[0].on_date or v.on_date): (
            v.value,
            v.currency,
            v.sources[0].origin,
            v.sources[0].source_path,
        )
        for v in result.values
        if v.concept in ("netto_omzet", "minderheidsbelangen", "voorraden")
    }
    end = date(2025, 12, 31)
    assert rows["netto_omzet", end] == (
        Decimal(amount * 100),
        "EUR",
        str(fundamentals.delivery_id),
        "Financials.Income_Statement.yearly.2025-12-31.totalRevenue",
    )
    assert rows["minderheidsbelangen", end] == (
        Decimal(amount),
        "EUR",
        str(sec.delivery_id),
        f"10-K {ACCESSION} · us-gaap:MinorityInterest · {end}",
    )
    assert rows["voorraden", EINDE] == (
        Decimal(amount + 1),
        "EUR",
        str(sec.delivery_id),
        f"10-Q {ACCN} · us-gaap:InventoryNet · {EINDE}",
    )


def _earliest(
    candidates: tuple[tuple[ImportRecord, datetime], ...], _provider_code: str | None
) -> ImportRecord:
    return min(candidates, key=lambda pair: pair[1])[0]


def test_revisies_bepalen_identiteit_jaar_en_kwartaal(
    dossier: tuple[Runtime, FakeEodhd], monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime, eodhd = dossier
    security_id = _security(runtime)
    listing = get_security(runtime.securities, security_id).listings[0].id
    listings = SourceListings(None, listing, "EUR")
    now = datetime(2026, 11, 28, tzinfo=UTC)
    first, second = "0000798354", "0000937966"

    def save(dataset: CompanyDataset, code: str, body: bytes | None, days: int = 0) -> ImportRecord:
        target = ImportTarget(listing, code, "EUR")
        request = ProviderRequest(dataset, code, "fixture", None, {}, None, None)
        response = ProviderResponse(now + timedelta(days=days), 200 if body else None, body, 1)
        with runtime.evidence() as evidence:
            saved = evidence.save_import(target, request, response)
        if isinstance(saved, ImportRecord):
            assert saved.outcome == "failed"
            return saved
        assert saved.record.delivery_id
        with runtime.normalization() as evidence:
            result = evidence.process_delivery(saved.record.delivery_id)
        assert isinstance(result, ImportRecord) and result.outcome == "published"
        return result

    def snapshot() -> Snapshot:
        return make_snapshot(
            runtime.securities, runtime.normalization, security_id, now.date(), now
        ).snapshot

    def baseline(cik: str, amount: int) -> Snapshot:
        fundamentals = save("fundamentals", "VRZN.AS", _revision_payload(cik, amount))
        sec = save("sec", cik, _company_facts(amount))
        result = snapshot()
        _check_sources(result, fundamentals, sec, amount)
        return result

    old = baseline(first, 17)
    current = baseline(second, 23)
    # Later geregistreerd, maar eerder opgehaald.
    save("sec", first, _company_facts(29), -1)
    dataset: CompanyDataset
    for dataset, code in (("fundamentals", "VRZN.AS"), ("sec", second)):
        with runtime.evidence() as evidence:
            before = evidence.status(listing, dataset, now).last_success
        failed = save(dataset, code, None, 1)
        with runtime.evidence() as evidence:
            status = evidence.status(listing, dataset, now)
            assert status.last_failure == failed
            assert status.last_success == before
    assert snapshot() == current

    save("sec", first, _company_facts(31), 2)
    gap = snapshot()
    assert not any(s.source == "sec" for v in gap.values for s in v.sources)
    with runtime.evidence() as evidence:
        assert evidence.sec_cik(listings) == second
        assert evidence.snapshot(current.company_id, current.id) == current
        assert evidence.status(listing, "sec", now, provider_code=second).last_success is None

    monkeypatch.setattr(normalization, "financial_revision", _earliest)
    with runtime.evidence() as evidence:
        assert evidence.sec_cik(listings) == first
        assert evidence.market_company_context(listing)["sector"] == first
    assert snapshot() == old
    assert not eodhd.urls


def _lease_selectie(runtime: Runtime, eodhd: FakeEodhd, geval: str) -> Selection:
    http = client(runtime)
    security_id = _security(runtime)
    base = f"/api/v1/securities/{security_id}/imports"
    data = json.loads(_fundamentals(cik="798354", inventory=None))
    data["Financials"]["Cash_Flow"]["yearly"]["2025-12-31"].update(
        totalCashFromOperatingActivities=100, capitalExpenditures=10
    )
    eodhd.answers["fundamentals"] = (200, json.dumps(data).encode())
    eodhd.answers["eod"] = (200, b'[{"date":"2026-02-27","close":50}]')
    for dataset in ("fundamentals", "eod", "splits"):
        assert http.post(f"{base}/eodhd/{dataset}").json()["last_success"]

    filed = "2026-02-28" if geval in ("te laat", "strijdig te laat") else "2026-02-17"
    tags = {"Assets": [fact(100000, filed=filed)]}
    if geval == "strijdige datums":
        tags["Assets"].append(fact(100000, filed="2026-02-16"))
    if geval == "strijdig te laat":
        tags["Assets"] = [fact(100000, filed="2026-02-16")]
    if geval != "nul":
        tags["FinanceLeasePrincipalPayments"] = [fact(5, start="2025-01-01", filed=filed)]
    payload = companyfacts(**tags).replace('"USD"', '"EUR"').encode()

    def fetch(_request: ProviderRequest) -> ProviderResponse:
        return ProviderResponse(datetime.now(UTC), 200, payload, 1)

    assert import_sec_facts(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        fetch,
        security_id=security_id,
        now=datetime.now(UTC),
    )
    return prepare_selection(
        runtime.securities,
        runtime.normalization,
        security_id,
        date.fromisoformat(_DATE),
        datetime.now(UTC),
    )


@pytest.mark.parametrize(
    ("geval", "opgeslagen"),
    [
        ("aflossing", None),
        ("aflossing", date(2026, 2, 17)),
        ("nul", None),
        ("te laat", None),
        ("onbewezen", None),
        ("strijdige datums", None),
        ("strijdig te laat", None),
        ("strijdig te laat", date(2026, 2, 16)),
    ],
)
def test_oude_sec_lease_herstelt_indieningsdag_en_kasbrug(
    dossier: tuple[Runtime, FakeEodhd], geval: str, opgeslagen: date | None
) -> None:
    runtime, eodhd = dossier
    selected = _lease_selectie(runtime, eodhd, geval)
    lease = next(
        v
        for v in selected.values
        if v.concept == "leasebetalingen" and v.period and v.period.label == "2025"
    )
    source = lease.sources[0]
    assert source.source == "sec" and source.value == (0 if geval == "nul" else 5)
    strijdig = geval in ("strijdige datums", "strijdig te laat")
    if strijdig:
        assert source.available_on is None
    else:
        assert source.available_on == date(2026, 2, 28 if geval == "te laat" else 17)
    # Hetzelfde bericht bewijst geen ander bedrag.
    amount = Decimal(6) if geval == "onbewezen" else source.value
    old = replace(
        lease,
        value=amount,
        sources=(replace(source, value=amount, available_on=opgeslagen, lease_outside_cfo=None),),
    )
    legacy = replace(
        selected,
        id=uuid4(),
        calendar=() if geval == "aflossing" else selected.calendar,
        values=tuple(old if v == lease else v for v in selected.values),
    )
    with runtime.evidence() as evidence:
        if geval != "aflossing":
            evidence.add_selection(legacy)
        assert evidence.freeze_selection(legacy).created

    revision = ScriptDirectory("migrations").get_revision("0057")
    assert revision
    with runtime._sessions.begin() as session:
        revision.module.backfill(session)
    with runtime.dossier() as state:
        restored = state.evidence.snapshot(legacy.company_id, legacy.id)
        if geval != "aflossing":
            selection = state.evidence.selection(legacy.company_id, legacy.id)
            assert selection and selection.freeze() == restored
        bron = snapshot_invoer(state, restored)
    restored_source = restored.values[selected.values.index(lease)].sources[0]
    if geval != "onbewezen":
        assert restored_source == source
    else:
        assert restored_source.available_on is None
    basis = kasbasis(bron).get("2025")
    waarden = bron.historie[-1]["waarden"]
    assert isinstance(waarden, dict) and waarden["operationele_kasstroom"] == 100
    kas = gerealiseerd(waarden, basis)
    if strijdig or geval in ("te laat", "onbewezen"):
        assert basis is None and kas["waarde"] is None
    else:
        assert isinstance(basis, dict) and basis["leasebetalingen_buiten_cfo"] is (
            geval == "aflossing"
        )
        assert kas["waarde"] == (85 if geval == "aflossing" else 90)
