"""ESEF leidend (esef-leidend-2) tegen PostgreSQL, met nepregister en nepleverancier.

Synthetische bedragen. Kern: de bronregel na opslag en het onveranderlijke snapshot. Risico's:
misvormde controle-invoer in een opgeslagen filing die de bevestiging laat falen (HTTP 500)
of een import laat mislukken, een mislukte controle die een ESEF-waarde tegenhoudt in plaats
van een melding te geven (besluit D2), een leesactie die een leverancier aanroept, een
snapshot-ID dat bij gelijke inhoud verandert of bij een gewijzigde controle-uitkomst gelijk
blijft, en een oud snapshot dat bij lezen verandert.
"""

import socket
import urllib.request
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, NoReturn, cast
from uuid import UUID, uuid4

import pytest
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_esef_import_integration import FakeRegister, register_filing
from test_esef_normalization import LEI, fact, xbrl
from test_evidence_integration import FakeEodhd
from test_keuze_snapshot_integration import _fundamentals
from test_marktinvoer import PROFIEL
from test_marktinvoer import snapshot as markt_snapshot
from test_rapportinvoer import basis
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _cli, _client, _scalar, _security, _upload

from aimm.analytics._aannames_beeld import GEEN_INKOOP
from aimm.analytics.analyse import aannames_in_beeld
from aimm.analytics.api import CALCULATION_VERSION
from aimm.analytics.rapportinvoer import kasbasis
from aimm.analytics.run_contracts import Document, Run
from aimm.analytics.run_output import bereken_run
from aimm.analytics.runs import los_op
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import Snapshot, SnapshotValue
from aimm.sources.adapters.eodhd import EodhdClient
from aimm.sources.adapters.esef import EsefSource

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 11, 12, tzinfo=UTC)
_Y2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"
_Y2024 = "2024-01-01T00:00:00/2024-12-30T00:00:00"


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _filing(cost_2024: str, cost_period: str = _Y2024, *extra: dict[str, Any]) -> bytes:
    """Filing 25 over 2025 met 2024 als vergelijkende cijfers. 2025 sluit aan (100 - 60 =
    40); de kostprijs van 2024 is `cost_2024` over `cost_period`, als tekst opgeslagen."""
    return xbrl(
        fact("Revenue", "100", _Y2025),
        fact("CostOfSales", "60", _Y2025),
        fact("GrossProfit", "40", _Y2025),
        fact("ProfitLossBeforeTax", "300", _Y2025),
        fact("CashFlowsFromUsedInOperatingActivities", "7", _Y2024),
        fact("Revenue", "90", _Y2024),
        fact("CostOfSales", cost_2024, cost_period),
        fact("GrossProfit", "30", _Y2024),
        # Balanstotaal en jaarresultaat in EUR geven de rekenvaluta.
        fact("Assets", "900", _Y2025.split("/")[1]),
        fact("ProfitLoss", "250", _Y2025),
        *extra,
    ).encode()


def _import_esef(
    runtime: Runtime,
    register: FakeRegister,
    security_id: UUID,
    now: datetime = _NOW,
    *,
    failed: bool = False,
) -> None:
    outcomes = use_cases.import_reports(
        runtime.securities, runtime.normalization, runtime.import_lock,
        EsefSource(register, "http://gleif.test/api/v1", "http://filings.test"),
        security_id=security_id, force=True, report_id=None, now=now,
    )  # fmt: skip
    assert [o.failed for o in outcomes] == [failed]
    assert outcomes[0].record is not None


def _setup(runtime: Runtime) -> tuple[UUID, FakeRegister]:
    """Ahold met ESEF en EODHD (alles 1000.00, omzet 101); boekjaren 2024 en 2025 uit ESEF."""
    security_id = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"), ("esef", LEI))
    eodhd = FakeEodhd()
    eodhd.answers["fundamentals"] = (200, _fundamentals(revenue="101.00"))
    use_cases.import_eodhd(
        runtime.securities, runtime.normalization, runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", eodhd),
        security_id=security_id, dataset="fundamentals", force=True, now=_NOW,
    )  # fmt: skip
    register = FakeRegister()
    register.add(register_filing("25", "2025-12-28"), _filing("zestig"))
    _import_esef(runtime, register, security_id)
    return security_id, register


def _block_network(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)
    return calls


def _row(body: dict[str, Any], concept: str, label: str) -> dict[str, Any]:
    return next(r for r in body["rows"] if r["concept"] == concept and r["period_label"] == label)


def test_misvormde_kostprijs_is_een_melding_zonder_netwerk(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    security_id, _ = _setup(runtime)
    calls = _block_network(monkeypatch)
    base = f"/api/v1/securities/{security_id}"

    response = client.get(f"{base}/confirmation", headers=_HEADERS)
    shown, _, _ = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source_rule"] == "bronvolgorde-d2"
    by_year = {check["end"][:4]: check for check in body["checks"]}
    assert by_year["2024"]["outcome"] == "fout"
    assert "CostOfSales" in by_year["2024"]["paths"][0]
    assert by_year["2024"]["reason"]
    assert (by_year["2024"]["outcome"], by_year["2025"]["outcome"]) == ("fout", "geslaagd")
    # Besluit D2: de foute controle is een melding; de ESEF-waarde telt.
    for concept in ("netto_omzet", "brutomarge"):
        checked = _row(body, concept, "2024")
        assert (checked["usable"], checked["attention"]) == (True, None)
        assert "filingtoets" in (checked["notice"] or "")
    cash = _row(body, "operationele_kasstroom", "2024")
    pretax = _row(body, "resultaat_voor_belasting", "2025")
    revenue = _row(body, "netto_omzet", "2025")
    assert (cash["status"], cash["usable"], cash["attention"]) == ("leidend", True, None)
    for row in (pretax, revenue):  # ESEF telt; een afwijkend EODHD is een melding
        assert (row["values"][0]["source"], row["usable"]) == ("esef", True)
    assert shown == 0  # de CLI geeft een uitkomst, geen exception
    assert calls == []


def test_een_latere_filing_met_hetzelfde_periode_einde_telt_automatisch(
    runtime: Runtime, client: TestClient
) -> None:
    """Resultaat: per periode-einde telt de selectie van `reports()`, de laatst geregistreerde
    filing. Na filing 25 (omzet 100) en filing 26 (101) over hetzelfde periode-einde telt 101
    automatisch; een correctie op ESEF neemt haar plaats in, met melding (besluit D2)."""
    security_id, register = _setup(runtime)
    revised = xbrl(
        fact("Revenue", "101", _Y2025),
        fact("CostOfSales", "60", _Y2025),
        fact("GrossProfit", "41", _Y2025),
        fact("ProfitLossBeforeTax", "300", _Y2025),
        fact("Assets", "900", _Y2025.split("/")[1]),
        fact("ProfitLoss", "250", _Y2025),
    ).encode()
    register.add(register_filing("26", "2025-12-28", added="2026-04-01 10:00:00"), revised)
    _import_esef(runtime, register, security_id)  # selecteert alleen filing 26
    base = f"/api/v1/securities/{security_id}"
    peildatum = date(2026, 3, 31)

    row = _row(client.get(f"{base}/confirmation", headers=_HEADERS).json(), "netto_omzet", "2025")
    before = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, security_id, peildatum, _NOW
    ).snapshot
    document_id = _upload(client, security_id)
    observation = {
        "concept": "netto_omzet", "period": "2025", "value": "99", "currency": "EUR",
        "document_id": document_id, "position": 1, "reason": "jaarverslag", "corrects": "esef",
    }  # fmt: skip
    recorded = client.post(f"{base}/observations", json=observation, headers=_HEADERS)
    disputed = _row(
        client.get(f"{base}/confirmation", headers=_HEADERS).json(), "netto_omzet", "2025"
    )
    after = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, security_id, peildatum, _NOW
    ).snapshot

    esef = [(v["origin"], Decimal(v["value"])) for v in row["values"] if v["source"] == "esef"]
    assert esef == [("26", Decimal(101))]
    # EODHD geeft ook 101: een tweede bronsoort met dezelfde waarde.
    assert (row["status"], row["usable"]) == ("bevestigd", True)
    (revenue,) = [v for v in before.values if _is_revenue_2025(v)]
    assert revenue.value == Decimal(101)
    assert ("esef", Decimal(101)) in [(s.source, s.value) for s in revenue.sources]
    assert recorded.status_code == 201, recorded.text
    assert (disputed["status"], disputed["usable"]) == ("conflict", True)
    assert disputed["values"][0]["source"] == "document"
    assert "correctie op ESEF 99 EUR telt" in (disputed["notice"] or "")
    (corrected,) = [v for v in after.values if _is_revenue_2025(v)]
    assert corrected.value == Decimal(99)
    assert [s.source for s in corrected.sources] == ["document"]


def _is_revenue_2025(value: SnapshotValue) -> bool:
    return (
        value.concept == "netto_omzet" and value.period is not None and value.period.label == "2025"
    )


def test_snapshot_id_volgt_inhoud_en_controle_en_een_oud_snapshot_blijft_gelijk(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, test_database_url: str
) -> None:
    security_id, register = _setup(runtime)
    peildatum = date(2026, 3, 31)

    def snapshot() -> tuple[UUID, bool]:
        made = use_cases.make_snapshot(
            runtime.securities, runtime.normalization, security_id, peildatum, _NOW
        )
        return made.snapshot.id, made.created

    first, created = snapshot()
    again = snapshot()
    _import_esef(runtime, register, security_id)  # herimport van dezelfde filing
    after_reimport = snapshot()
    stored = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, first)
    old_id = _insert_old_snapshot(test_database_url, first)
    old_before = _raw(test_database_url, old_id)
    legacy_id = _insert_old_snapshot(test_database_url, first, "esef-leidend-1")
    # Kostprijs 70 miljoen: de controle over 2024 mislukt (buiten de tolerantie van
    # decimals -6) in plaats van fout.
    # Dezelfde opgenomen waarden, een andere blokkadereden.
    register.add(register_filing("25", "2025-12-28"), _filing("70000000"))
    _import_esef(runtime, register, security_id)
    calls = _block_network(monkeypatch)
    changed = snapshot()
    old = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, old_id)
    legacy = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, legacy_id)
    newer = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, changed[0])

    assert created
    assert again == (first, False)
    assert after_reimport == (first, False)
    assert changed[1]
    assert changed[0] != first
    assert [v.value for v in newer.values] == [v.value for v in stored.values]
    assert newer.rule is not None
    assert [c.outcome for c in newer.rule.checks] == ["mislukt", "geslaagd"]
    assert stored.rule is not None
    assert stored.rule.version == "bronvolgorde-d2"
    # Een snapshot onder de vorige bronregel houdt zijn versie en inhoud.
    assert legacy.rule is not None
    assert legacy.rule.version == "esef-leidend-1"
    assert (legacy.values, legacy.completeness) == (stored.values, stored.completeness)
    (pretax,) = [v for v in stored.values if v.concept == "resultaat_voor_belasting"]
    assert (pretax.value, pretax.origin, pretax.document_confirmed) == (
        Decimal(300),
        "bevestigd",
        False,
    )
    assert [s.source for s in pretax.sources] == ["esef"]
    (revenue,) = [v for v in stored.values if _is_revenue_2025(v)]
    assert [(s.source, s.value) for s in revenue.sources] == [("esef", Decimal(100))]
    statuses = {
        (c.concept, c.period.label): (c.status, c.reasons)
        for c in stored.completeness.combinations
        if c.period is not None and c.concept in ("netto_omzet", "brutomarge")
    }
    assert statuses["netto_omzet", "2025"] == ("beschikbaar", ())
    assert statuses["netto_omzet", "2024"] == ("beschikbaar", ())
    # Een oud snapshot zonder bronregel: inhoud en uitkomst ongewijzigd, niets herberekend.
    assert old.rule is None
    assert (old.values, old.completeness) == (stored.values, stored.completeness)
    assert _raw(test_database_url, old_id) == old_before
    assert calls == []


def _raw(url: str, snapshot_id: UUID) -> object:
    return _scalar(
        url,
        f"SELECT snapshot_values::text || completeness::text FROM evidence.snapshots "  # noqa: S608 — vaste tekst, UUID
        f"WHERE id = '{snapshot_id}'",
    )


def _insert_old_snapshot(url: str, source: UUID, rule: str | None = None) -> UUID:
    """Een snapshot zoals oudere code het schreef: dezelfde inhoud en een eigen vingerafdruk.
    Zonder `rule` (vóór esef-leidend-1) zonder de sleutel `source_rule`, anders met die
    versie van de bronregel."""
    new_id = uuid4()
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO evidence.snapshots (id, company_id, reference_date, "
                    "catalog_version, outcome, fingerprint, snapshot_values, completeness, "
                    "recorded_at) SELECT :new_id, company_id, reference_date, catalog_version, "
                    "outcome, 'oud-' || CAST(:new_id AS text), snapshot_values, "
                    "CASE WHEN CAST(:rule AS text) IS NULL THEN completeness - 'source_rule' "
                    "ELSE jsonb_set(completeness, '{source_rule,version}', "
                    "to_jsonb(CAST(:rule AS text))) END, "
                    "recorded_at FROM evidence.snapshots WHERE id = :source"
                ),
                {"new_id": new_id, "source": source, "rule": rule},
            )
    finally:
        engine.dispose()
    has_rule = f"SELECT completeness ? 'source_rule' FROM evidence.snapshots WHERE id = '{new_id}'"  # noqa: S608 — vaste tekst, UUID
    assert _scalar(url, has_rule) is (rule is not None)
    return new_id


def test_selectie_zonder_snapshot_blijft_leesbaar_na_vervanging(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    security_id, register = _setup(runtime)
    register.add(
        register_filing("25", "2025-12-28"),
        _filing(
            "60",
            _Y2024,
            fact("PaymentsToAcquireOrRedeemEntitysShares", "60", _Y2025),
            fact("ProceedsFromIssuingShares", "10", _Y2025),
        ),
    )
    _import_esef(runtime, register, security_id)
    day = date(2026, 3, 31)
    calls = _block_network(monkeypatch)
    first = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, security_id, day, _NOW
    )
    inkoop = next(
        v
        for v in first.values
        if v.concept == "inkoop_eigen_aandelen" and v.period and v.period.label == "2025"
    )
    assert (inkoop.value, inkoop.sources[0].gross_buyback) == (Decimal(50), Decimal(60))
    assert inkoop.sources[0].available_on
    assert first.reference_date == day and len(first.delivery_ids) == 2
    assert first.calendar and first.currency and first.currency.calculation.currency == "EUR"
    (revenue,) = [v for v in first.values if _is_revenue_2025(v)]
    assert (revenue.value, revenue.sources[0].source) == (Decimal(100), "esef")

    register.add(register_filing("25", "2025-12-28"), _filing("70000000"))
    _import_esef(runtime, register, security_id)
    second = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, security_id, day, _NOW
    )
    assert second.delivery_ids != first.delivery_ids and second.rule != first.rule
    with runtime.evidence() as evidence:
        assert evidence.selection(first.company_id, first.id) == first
        assert evidence.selection(first.company_id, second.id) == second
        assert not evidence.snapshots(first.company_id)
    made = use_cases.freeze_selection(runtime.evidence, first.company_id, first.id)
    repeated = use_cases.freeze_selection(runtime.evidence, first.company_id, first.id)
    assert made.created and not repeated.created
    assert made.snapshot == repeated.snapshot == first.freeze()
    # De latere versie van dezelfde filing bevat geen inkoop. Herstel uit de oude levering.
    revision = ScriptDirectory("migrations").get_revision("0057")
    assert revision
    with runtime._sessions.begin() as session:
        path = [str(first.values.index(inkoop)), "sources", "0", "gross_buyback"]
        session.execute(
            text(
                "UPDATE evidence.snapshots SET snapshot_values=snapshot_values #- :path "
                "WHERE id=:key"
            ),
            {"key": first.id, "path": path},
        )
        session.execute(
            text("UPDATE evidence.selections SET content=content #- :path WHERE id=:key"),
            {"key": first.id, "path": ["values", *path]},
        )
        revision.module.backfill(session)
    with runtime.evidence() as evidence:
        assert evidence.selection(first.company_id, first.id) == first
        assert evidence.snapshot(first.company_id, first.id) == first.freeze()
    assert (
        use_cases.freeze_selection(runtime.evidence, second.company_id, second.id).snapshot
        == second.freeze()
    )
    assert calls == []


@pytest.mark.parametrize("bewijs", ["tijdig", "te laat", "onbekend"])
def test_snapshot_zonder_selectierij_herstelt_ifrs_bewijs_uit_eigen_filing(
    runtime: Runtime,
    bewijs: str,
) -> None:
    security_id, register = _setup(runtime)

    def importeer(inkoop: str, uitgifte: str) -> None:
        filing = _filing(
            "60",
            _Y2024,
            fact("PaymentsToAcquireOrRedeemEntitysShares", inkoop, _Y2025),
            fact("ProceedsFromIssuingShares", uitgifte, _Y2025),
            fact("PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities", "7", _Y2025),
            fact("CashFlowsFromUsedInOperatingActivities", "90", _Y2025),
        ).replace(b'"ifrs-full', b'"ifrs')
        # 23.30 UTC is lokaal de dag ná de koers van 27 november.
        added = "2026-11-27 23:30:00" if bewijs == "te laat" else "2026-03-02 10:00:00"
        register.add(register_filing("25", "2025-12-28", added), filing)
        _import_esef(runtime, register, security_id, datetime.now(UTC))

    importeer("60", "10")
    selected = use_cases.prepare_selection(
        runtime.securities,
        runtime.normalization,
        security_id,
        date(2026, 11, 28),
        datetime.now(UTC),
    )
    sources = {
        v.concept: v.sources[0]
        for v in selected.values
        if v.period and v.period.label == "2025" and v.sources
    }
    for concept in ("leasebetalingen", "operationele_kasstroom"):
        assert "ifrs:" in sources[concept].source_path
        assert sources[concept].lease_outside_cfo
    assert sources["inkoop_eigen_aandelen"].value == 50
    assert sources["inkoop_eigen_aandelen"].gross_buyback == 60
    expected = replace(selected, id=uuid4())
    legacy = replace(
        expected,
        values=tuple(
            replace(
                v,
                sources=tuple(
                    replace(s, gross_buyback=None, lease_outside_cfo=None, available_on=None)
                    if s.source == "esef"
                    and (s.gross_buyback is not None or s.lease_outside_cfo is not None)
                    else s
                    for s in v.sources
                ),
            )
            for v in expected.values
        ),
    )
    with runtime.evidence() as evidence:
        assert evidence.freeze_selection(legacy).created
        assert evidence.selection(legacy.company_id, legacy.id) is None

    # Zelfde filing, valuta, periode en netto bedrag, pas later geïmporteerd.
    importeer("70", "20")
    revision = ScriptDirectory("migrations").get_revision("0057")
    assert revision
    with runtime._sessions.begin() as session:
        if bewijs == "onbekend":
            session.execute(
                text(
                    "UPDATE evidence.imports SET parameters=parameters - 'registered_at' "
                    "WHERE dataset='esef' AND delivery_id=ANY(:ids)"
                ),
                {"ids": list(selected.delivery_ids)},
            )
        revision.module.backfill(session)
    with runtime.evidence() as evidence:
        restored = evidence.snapshot(legacy.company_id, legacy.id)
    # Dezelfde kasstroom over 2024 komt ook voor in de eerste versie van _setup,
    # met een andere registratiedag. Alleen de posten over 2025 zijn eenduidig.
    verwacht = tuple(
        replace(v, sources=tuple(replace(s, available_on=None) for s in v.sources))
        if v.concept in {"leasebetalingen", "operationele_kasstroom", "inkoop_eigen_aandelen"}
        and v.period
        and (v.period.label == "2024" or bewijs == "onbekend")
        else v
        for v in expected.values
    )
    assert restored == replace(expected.freeze(), values=verwacht)
    _controleer_beschikbaarheid(restored, bewijs == "tijdig")


@pytest.mark.parametrize("tijdig, fout_eerst", [(False, False), (False, True), (True, False)])
def test_mislukte_herimport_dateert_geen_inkoop(
    runtime: Runtime, tijdig: bool, fout_eerst: bool
) -> None:
    security_id, register = _setup(runtime)
    filing = _filing(
        "60",
        _Y2024,
        fact("PaymentsToAcquireOrRedeemEntitysShares", "60", _Y2025),
        fact("ProceedsFromIssuingShares", "10", _Y2025),
        fact("PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities", "7", _Y2025),
        fact("CashFlowsFromUsedInOperatingActivities", "90", _Y2025),
    )
    vroeg, laat = date(2026, 11, 26), date(2026, 11, 28)
    juist, fout = (vroeg, laat) if tijdig else (laat, vroeg)
    for mislukt in (fout_eerst, not fout_eerst):
        dag = fout if mislukt else juist
        register.add(
            register_filing("25", "2025-12-28", f"{dag} 10:00:00", errors=int(mislukt)), filing
        )
        _import_esef(runtime, register, security_id, datetime.now(UTC), failed=mislukt)

    nieuw = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, security_id, laat, datetime.now(UTC)
    )
    inkoop = next(
        v
        for v in nieuw.values
        if v.concept == "inkoop_eigen_aandelen" and v.period and v.period.label == "2025"
    )
    assert (inkoop.currency, inkoop.sources[0].gross_buyback) == ("EUR", Decimal(60))
    assert inkoop.sources[0].available_on == juist
    _controleer_beschikbaarheid(nieuw.freeze(), tijdig)

    # Ook een eerder opgeslagen foutieve dag moet bij de migratie verdwijnen.
    oud = replace(
        nieuw,
        id=uuid4(),
        values=tuple(
            replace(
                v,
                sources=tuple(
                    replace(s, available_on=fout)
                    if s.source == "esef"
                    and (s.gross_buyback is not None or s.lease_outside_cfo is not None)
                    else s
                    for s in v.sources
                ),
            )
            for v in nieuw.values
        ),
    )
    with runtime.evidence() as evidence:
        evidence.add_selection(oud)
        assert evidence.freeze_selection(oud).created
    revision = ScriptDirectory("migrations").get_revision("0057")
    assert revision
    with runtime._sessions.begin() as session:
        revision.module.backfill(session)
    with runtime.evidence() as evidence:
        hersteld = evidence.snapshot(oud.company_id, oud.id)
        assert evidence.selection(oud.company_id, oud.id) == replace(nieuw, id=oud.id)
    assert hersteld == replace(nieuw.freeze(), id=oud.id)
    _controleer_beschikbaarheid(hersteld, tijdig)


def _controleer_beschikbaarheid(snapshot: Snapshot, tijdig: bool) -> None:
    markt = markt_snapshot()
    posten = tuple(
        use_cases._analysewaarde(v)
        for v in snapshot.analysis_values
        if v.concept in {"leasebetalingen", "operationele_kasstroom", "inkoop_eigen_aandelen"}
    )
    bron = replace(markt, waarden=(*markt.waarden, *posten))
    assert ("2025" in kasbasis(bron)) == tijdig
    invoer = basis()
    invoer["uitkeringen"] = {
        "waarde": {
            "inkoop": {
                "bedrag": 60,
                "valuta": "EUR",
                "periode": "2025",
                "grondslag": "gerealiseerd",
                "bron": "Jaarverslag 2025",
            }
        },
        "reden": "Inkoop vóór aftrek van uitgifte",
    }
    rekeninvoer, opgelost = los_op(invoer, bron, PROFIEL)
    uitvoer = bereken_run(rekeninvoer, opgelost)
    inkoop = cast(Document, cast(Document, uitvoer["uitkeringsrendement"])["inkoop"])
    assert inkoop["waarde"] == (Decimal("0.6") if tijdig else None)
    run = Run(
        uuid4(),
        uuid4(),
        snapshot.id,
        None,
        invoer,
        opgelost,
        uitvoer,
        CALCULATION_VERSION,
        "3.0",
        "",
        _NOW,
    )
    assert (GEEN_INKOOP in aannames_in_beeld(run, snapshot, set()).overige_waarschuwingen) == tijdig
