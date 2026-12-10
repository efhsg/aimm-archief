"""Boekjaren uit ESEF en EODHD tegen PostgreSQL, met nepleverancier en
nepregister.

Risico's: EODHD dat een ESEF-boekjaar verdringt of niet aan een boekjaar koppelt, bedragen
in de oude sectievaluta, boekjaren van een andere onderneming en een leespad dat een
leverancier of register aanroept of willekeurig een notering kiest.
"""

import json
import socket
import urllib.request
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import NoReturn
from uuid import UUID

import pytest
from test_esef_import_integration import FakeRegister, register_filing
from test_esef_normalization import LEI, fact, xbrl
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _client, _scalar, _upload

from aimm.application import cli, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import (
    NORMALIZATION_VERSION,
    CalculationCurrency,
    ChoiceInput,
    Confirmation,
    ImportResult,
    NormalizedFacts,
    ObservationInput,
    SnapshotValue,
)
from aimm.evidence.normalization import normalize
from aimm.securities.contracts import CreateSecurity, ListingInput, ProviderIdentifierInput

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 8, 12, tzinfo=UTC)
_FROM = date(2026, 1, 1)


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path))
    yield runtime
    runtime.dispose()


def _security(
    runtime: Runtime, request: CreateSecurity = AHOLD, *listings: tuple[tuple[str, str], ...]
) -> UUID:
    """Een effect met per notering de gegeven (leverancier, code)-identifiers."""
    inputs = tuple(
        ListingInput(
            "XAMS" if n == 0 else "XBRU",
            request.listings[0].symbol,
            "EUR",
            Decimal(1),
            tuple(ProviderIdentifierInput(p, c, _FROM) for p, c in identifiers),
        )
        for n, identifiers in enumerate(listings or ((),))
    )
    return use_cases.create_security(runtime.securities, replace(request, listings=inputs)).id


def _confirmations(view: use_cases.ConfirmationView) -> dict[tuple[str, object], Confirmation]:
    return {
        (c.concept, c.period.label if c.period is not None else c.on_date): c
        for c in view.result.confirmations
    }


def _cli(runtime: Runtime, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    status = cli._run_confirmation(runtime, cli._parser().parse_args(argv))
    out, err = capsys.readouterr()
    return status, out, err


# --- Bevestiging via de CLI na een EODHD- en een ESEF-import ----------------------------

_EODHD_CODE = "VRZN.AS"


def _filing() -> bytes:
    """Filing 25 over boekjaar 2025, met 2024 als vergelijkende cijfers. Geen echte data."""
    year_2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"
    return xbrl(
        fact("Revenue", "1000", year_2025),
        fact("Revenue", "900", "2024-01-01T00:00:00/2024-12-30T00:00:00"),
        fact("ProfitLossBeforeTax", "50", year_2025),
        fact("CashAndCashEquivalents", "999", "2025-12-29T00:00:00"),
    ).encode()


def _import_fundamentals(runtime: Runtime, eodhd: FakeEodhd, security: UUID) -> ImportResult:
    return use_cases.import_eodhd(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", eodhd),
        security_id=security,
        dataset="fundamentals",
        force=True,
        now=_NOW,
    )


def _import_esef(runtime: Runtime, register: FakeRegister, security: UUID) -> None:
    outcomes = use_cases.import_reports(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EsefSource(register, "http://gleif.test/api/v1", "http://filings.test"),
        security_id=security,
        force=True,
        report_id=None,
        now=_NOW,
    )
    assert outcomes and not any(o.failed for o in outcomes)


def test_bevestiging_na_import_zonder_netwerk_en_per_onderneming(
    runtime: Runtime, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    eodhd = FakeEodhd()
    payload = fundamentals_payload(["2025-12-31"], ["2025-03-31"])
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())
    register = FakeRegister()
    register.add(register_filing("25", "2025-12-28"), _filing())
    ahold = _security(runtime, AHOLD, (("eodhd", _EODHD_CODE), ("esef", LEI)))
    asml = _security(runtime, ASML, (("eodhd", "ASML.AS"),))
    _import_fundamentals(runtime, eodhd, ahold)
    _import_esef(runtime, register, ahold)
    # Vanaf hier geblokkeerd en geteld: het transport dat de CLI werkelijk kan gebruiken
    # (zoals read_code in scripts/verify-esef-live.sh); PostgreSQL loopt via libpq.
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    status, _, _ = _cli(runtime, capsys, "bevestiging", str(ahold))
    asml_status, _, _ = _cli(runtime, capsys, "bevestiging", str(asml))
    view = use_cases.confirmation(runtime.securities, runtime.evidence, ahold, _NOW)
    asml_view = use_cases.confirmation(runtime.securities, runtime.evidence, asml, _NOW)

    assert [(p.label, p.start, p.end) for p in view.calendar] == [
        ("2024", date(2024, 1, 1), date(2024, 12, 29)),
        ("2025", date(2024, 12, 30), date(2025, 12, 28)),
    ]
    assert (status, asml_status) == (0, 0)
    found = _confirmations(view)
    # EODHD koppelt zonder opgeslagen sleutel: 31 december ligt 3 dagen van het ESEF-einde.
    revenue = found["netto_omzet", "2025"]
    assert revenue.status == "bevestigd"
    assert {(v.source, v.observation.value) for v in revenue.values} == {
        ("esef", Decimal(1000)),
        ("eodhd", Decimal(1000)),
    }
    # ESEF leidend: EODHD wijkt af en is informatief; alleen ESEF telt ook.
    cash = found["liquide_middelen", date(2025, 12, 28)]
    assert (cash.status, cash.automatic) == ("leidend", True)
    assert cash.notice is not None
    profit = found["resultaat_voor_belasting", "2025"]
    assert (profit.status, profit.automatic) == ("leidend", True)
    assert found["netto_omzet", "2024"].status == "leidend"
    # Kwartalen worden niet opgeslagen: de EODHD-kwartaalwaarden koppelen niet.
    assert {(v.source, v.observation.period_kind) for v in view.result.uncoupled} == {
        ("eodhd", "kwartaal")
    }
    assert calls == []
    assert (len(eodhd.urls), len(register.urls)) == (1, 2)
    assert asml_view.missing == ("esef",)
    assert (asml_view.calendar, asml_view.result.confirmations) == ((), ())


def _report_2024(register: FakeRegister) -> None:
    year = "2024-01-01T00:00:00/2025-01-01T00:00:00"
    filing = xbrl(
        fact("Revenue", "900", year),
        fact("Assets", "999", "2025-01-01T00:00:00"),
        fact("ProfitLoss", "50", year),
    ).encode()
    register.add(register_filing("24", "2024-12-31"), filing)


def _normalize_v5(
    dataset: str, raw: str, _currency: str, _unit: Decimal = Decimal(1)
) -> NormalizedFacts:
    facts = normalize("fundamentals", raw, "USD")
    assert dataset == "fundamentals"
    sections = json.loads(raw)["Financials"]
    return replace(
        facts,
        financials=tuple(
            replace(f, currency=sections[f.source_path.split(".")[1]]["currency_symbol"])
            if f.currency is not None
            else f
            for f in facts.financials
        ),
    )


def _choose_cash_flow_with_old_section_currency(runtime: Runtime, security_id: UUID) -> UUID:
    document = _upload(_client(runtime), security_id, b"Operationele kasstroom: 1250 GBP.")
    concept = "operationele_kasstroom"
    use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput(concept, "2024", "1250", "GBP", UUID(document), 1, "Jaarverslag"),
        _NOW,
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    choice = use_cases.record_choice(
        runtime.securities,
        runtime.evidence,
        security_id,
        ChoiceInput(concept, "2024", "eodhd", "Destijds met de sectievaluta"),
        _NOW,
    )
    assert choice.currency == "GBP"
    return choice.id


def _record_missing_profit_before_tax(runtime: Runtime, security_id: UUID) -> None:
    document = _upload(_client(runtime), security_id, b"Resultaat voor belasting: 1500 GBP.")
    recorded = use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput(
            "resultaat_voor_belasting", "2025", "1500", "GBP", UUID(document), 1, "Jaarverslag"
        ),
        _NOW,
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    updated = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, _NOW.date(), _NOW
    ).snapshot
    assert recorded.period_end == date(2025, 12, 31)
    assert any(
        v.concept == "resultaat_voor_belasting"
        and v.period is not None
        and v.period.label == "2025"
        and v.value == Decimal(1500)
        for v in updated.values
    )


@pytest.mark.parametrize("with_esef", [True, False], ids=["register-loopt-achter", "zonder-esef"])
def test_snapshot_gebruikt_eodhd_jaareinde_en_hernormaliseert_opgeslagen_rijvaluta(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, with_esef: bool
) -> None:
    listings = (("eodhd", _EODHD_CODE), ("esef", LEI)) if with_esef else (("eodhd", _EODHD_CODE),)
    security_id = _security(runtime, AHOLD, listings)
    eodhd = FakeEodhd()
    ends = ["2024-12-31", "2025-12-31", "2026-12-31"]
    payload = fundamentals_payload(ends, [])
    for section in payload["Financials"].values():
        section["currency_symbol"] = "USD"
        for row in section["yearly"].values():
            row["currency_symbol"] = "GBP"
    for end in ends:
        payload["Financials"]["Balance_Sheet"]["yearly"][end]["totalAssets"] = "1000"
    cash_flow = payload["Financials"]["Cash_Flow"]
    cash_flow["currency_symbol"] = "GBP"
    cash_flow["yearly"]["2024-12-31"]["currency_symbol"] = "EUR"
    payload["Financials"]["Income_Statement"]["yearly"]["2025-12-31"]["totalRevenue"] = (
        "26940200000"
    )
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())

    old_choice = None
    if with_esef:
        register = FakeRegister()
        _report_2024(register)
        _import_esef(runtime, register, security_id)
    with monkeypatch.context() as legacy:
        legacy.setattr("aimm.evidence.api.NORMALIZATION_VERSION", NORMALIZATION_VERSION - 1)
        legacy.setattr("aimm.evidence.api.normalize", _normalize_v5)
        old = _import_fundamentals(runtime, eodhd, security_id)
        if with_esef:
            old_choice = _choose_cash_flow_with_old_section_currency(runtime, security_id)
    assert old.record is not None and old.record.normalization_version == NORMALIZATION_VERSION - 1

    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, _NOW.date(), _NOW
    ).snapshot

    assert snapshot.currency is not None
    assert snapshot.currency.calculation == CalculationCurrency("GBP", "2025", "EODHD")
    revenue = {
        v.period.label: v for v in snapshot.values if v.concept == "netto_omzet" and v.period
    }
    row = revenue["2025"]
    assert (row.value, row.currency) == (Decimal("26940200000"), "GBP")
    assert [source.source for source in row.sources] == ["eodhd"]
    if with_esef:
        assert (revenue["2024"].value, revenue["2024"].currency) == (Decimal(900), "EUR")
        assert [source.source for source in revenue["2024"].sources] == ["esef"]
        assert all(v.choice_id != old_choice for v in snapshot.values)
    assert any(
        c.concept == "resultaat_voor_belasting"
        and c.period is not None
        and c.period.label == "2025"
        and c.status == "ontbrekend"
        for c in snapshot.completeness.combinations
    )
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, _NOW)
    assert [year.source.split(":")[0] for year in view.calendar] == [
        "ESEF" if with_esef else "EODHD", "EODHD", "EODHD",
    ]  # fmt: skip
    assert _confirmations(view)["netto_omzet", "2025"].status == "leidend"
    with runtime.evidence() as evidence:
        assert evidence.fiscal_years(security_id) == view.calendar
        status = evidence.status(old.status.listing_id, "fundamentals", _NOW)
    assert status.last_success is not None
    assert status.last_success.delivery_id == old.record.delivery_id
    assert status.last_success.normalization_version == NORMALIZATION_VERSION
    assert status.last_success.request_count == 0
    assert len(eodhd.urls) == 1

    _record_missing_profit_before_tax(runtime, security_id)


@pytest.mark.parametrize("esef_currency", ["EUR", "USD"], ids=["voorrang", "valutaterugval"])
def test_latere_esef_filing_neemt_voorrang_bij_bruikbare_omzet(
    runtime: Runtime, esef_currency: str
) -> None:
    security_id = _security(runtime, AHOLD, (("eodhd", "AI.PA"), ("esef", LEI)))
    eodhd, register = FakeEodhd(), FakeRegister()
    _report_2024(register)
    _import_esef(runtime, register, security_id)
    end = "2025-12-31"
    payload = fundamentals_payload([end], [])
    payload["Financials"]["Balance_Sheet"]["yearly"][end]["totalAssets"] = "50000000000"
    payload["Financials"]["Income_Statement"]["yearly"][end]["totalRevenue"] = "26940200000"
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())
    _import_fundamentals(runtime, eodhd, security_id)
    document = _upload(_client(runtime), security_id, b"Omzet 26700000000 EUR.")
    concept = "netto_omzet"
    observation = use_cases.record_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        ObservationInput(concept, "2025", "26700000000", "EUR", UUID(document), 1, "Jaarverslag"),
        _NOW,
        marktbegrip_lock=runtime.marktbegrip_lock,
    )
    choice = use_cases.record_choice(
        runtime.securities, runtime.evidence, security_id,
        ChoiceInput(concept, "2025", "eodhd", "EODHD bij documentconflict"), _NOW,
    )  # fmt: skip

    def revenue() -> list[SnapshotValue]:
        snapshot = use_cases.make_snapshot(
            runtime.securities, runtime.evidence, security_id, _NOW.date(), _NOW
        ).snapshot
        return [v for v in snapshot.values if v.concept == concept and v.period == choice.target]

    (before,) = revenue()
    assert before.choice_id == choice.id
    year = "2025-01-01T00:00:00/2026-01-01T00:00:00"
    filing = xbrl(
        fact("Revenue", "26940000000", year, unit=f"iso4217:{esef_currency}"),
        fact("Assets", "50000000000", "2026-01-01T00:00:00"),
        fact("ProfitLoss", "5000000000", year),
    ).encode()
    register.add(register_filing("25", end), filing)
    _import_esef(runtime, register, security_id)

    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, _NOW)
    row = next(r for r in view.overview.rows if r.concept == concept and r.period == choice.target)
    assert row.current is not None and row.current.choice == choice
    if esef_currency == "USD":
        assert not row.current.expired
        assert revenue() == [before]
        return
    assert row.current.expired
    assert (row.status, row.choice_needed) == ("conflict", True)
    assert {v.value.source for v in row.values if v.choosable} == {"esef", "document"}
    assert revenue() == []
    use_cases.withdraw_observation(
        runtime.securities,
        runtime.evidence,
        security_id,
        observation.id,
        "Verkeerde omzetregel",
    )
    (after,) = revenue()
    assert (after.value, after.choice_id) == (Decimal("26940000000"), None)
    assert [(s.source, s.origin) for s in after.sources] == [("esef", "25")]


def test_bevestiging_leest_diageo_2022_in_gbp_zonder_opslag(
    runtime: Runtime,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    security_id = _security(runtime, AHOLD, (("eodhd", "DGE.LSE"),))
    eodhd = FakeEodhd()
    payload = fundamentals_payload(["2022-06-30", "2025-06-30"], [])
    for section in payload["Financials"].values():
        section["currency_symbol"] = "USD"
        section["yearly"]["2022-06-30"]["currency_symbol"] = "GBP"
        section["yearly"]["2025-06-30"]["currency_symbol"] = "USD"
    assets = payload["Financials"]["Balance_Sheet"]["yearly"]
    for row in assets.values():
        row["totalAssets"] = "1000"
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())
    with monkeypatch.context() as legacy:
        legacy.setattr("aimm.evidence.api.NORMALIZATION_VERSION", NORMALIZATION_VERSION - 1)
        legacy.setattr("aimm.evidence.api.normalize", _normalize_v5)
        old = _import_fundamentals(runtime, eodhd, security_id)
    counts = (
        "SELECT ARRAY[(SELECT count(*) FROM evidence.imports), "
        "(SELECT count(*) FROM evidence.financial_observations)]"
    )
    before = _scalar(test_database_url, counts)

    response = _client(runtime).get(
        f"/api/v1/securities/{security_id}/confirmation", headers=_HEADERS
    )

    assert response.status_code == 200, response.text
    (revenue,) = [
        row
        for row in response.json()["rows"]
        if row["concept"] == "netto_omzet" and (row["period"] or {}).get("end") == "2022-06-30"
    ]
    (value,) = revenue["values"]
    assert value["currency"] == "GBP"
    assert value["source_path"] == "Financials.Income_Statement.yearly.2022-06-30.totalRevenue"
    assert old.record is not None and value["origin"] == str(old.record.delivery_id)
    assert _scalar(test_database_url, counts) == before
    assert len(eodhd.urls) == 1
