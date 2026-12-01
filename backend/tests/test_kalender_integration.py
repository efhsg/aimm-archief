"""Boekjaarkalender en bevestiging (F2.9) tegen PostgreSQL, met nepleverancier en nepregister.

Risico's: een ongeldige of overlappende periode die toch wordt opgeslagen (ook via twee
gelijktijdige schrijvers of een correctie), een correctie die de historie wist, een
kalender die tussen ondernemingen lekt, en een leespad dat een leverancier of het register
aanroept of willekeurig een notering kiest.
"""

import json
import socket
import threading
import time
import urllib.request
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import NoReturn
from uuid import UUID

import pytest
from sqlalchemy import create_engine, text
from test_esef_import_integration import FakeRegister, register_filing
from test_esef_normalization import LEI, fact, xbrl
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_security_identity import AHOLD, ASML

from aimm.application import cli, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    Confirmation,
    FinancialPeriodKind,
    FiscalPeriod,
    FiscalPeriodInput,
    InvalidFiscalPeriodError,
)
from aimm.securities.contracts import CreateSecurity, ListingInput, ProviderIdentifierInput

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 8, 12, tzinfo=UTC)
_FROM = date(2026, 1, 1)


@pytest.fixture
def runtime(test_database_url: str) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url))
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


def _legacy_identifier(url: str, security_id: UUID, exchange: str, code: str) -> None:
    """Bestaande gegevens van vóór de regel per effect: een tweede geldige
    `eodhd`-identifier, rechtstreeks opgeslagen omdat Securities hem nu weigert."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO securities.provider_identifiers"
                    " (id, listing_id, provider, code, valid_from)"
                    " SELECT gen_random_uuid(), id, 'eodhd', :code, :valid_from"
                    " FROM securities.listings"
                    " WHERE security_id = :security_id AND exchange = :exchange"
                ),
                {
                    "code": code,
                    "valid_from": _FROM,
                    "security_id": security_id,
                    "exchange": exchange,
                },
            )
    finally:
        engine.dispose()


def _record(  # noqa: PLR0913, PLR0917 — de periodevelden blijven expliciet
    runtime: Runtime,
    security_id: UUID,
    kind: FinancialPeriodKind,
    label: str,
    start: date,
    end: date,
    key: date | None = None,
    source: str = "ESEF filing 25",
) -> FiscalPeriod:
    return use_cases.record_fiscal_period(
        runtime.securities,
        runtime.evidence,
        security_id,
        FiscalPeriodInput(kind, label, start, end, source, key),
    )


def _calendar(runtime: Runtime, security_id: UUID) -> list[tuple[str, str, date, date]]:
    view = use_cases.fiscal_calendar(runtime.securities, runtime.evidence, security_id, _NOW)
    return [(p.kind, p.label, p.start, p.end) for p in view.calendar]


def _scalar(url: str, query: str) -> object:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return connection.execute(text(query)).scalar_one()
    finally:
        engine.dispose()


def _rows(url: str) -> object:
    return _scalar(url, "SELECT count(*) FROM evidence.fiscal_periods")


def _confirmations(view: use_cases.ConfirmationView) -> dict[tuple[str, object], Confirmation]:
    return {
        (c.concept, c.period.label if c.period is not None else c.on_date): c
        for c in view.result.confirmations
    }


def _cli(runtime: Runtime, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    status = cli._run_calendar(runtime, cli._parser().parse_args(argv))
    out, err = capsys.readouterr()
    return status, out, err


def test_kalender_slaat_op_weigert_met_reden_en_bewaart_de_historie(
    runtime: Runtime, test_database_url: str
) -> None:
    security_id = _security(runtime)
    _record(runtime, security_id, "boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29))
    week53 = (date(2024, 12, 30), date(2026, 1, 4))
    _record(runtime, security_id, "boekjaar", "2025", *week53, key=date(2025, 12, 31))
    _record(runtime, security_id, "kwartaal", "2025-Q1", date(2024, 12, 30), date(2025, 4, 20))
    stored = _calendar(runtime, security_id)
    rows = _rows(test_database_url)

    refused: dict[str, tuple[FinancialPeriodKind, str, date, date, date | None, str]] = {
        "einde": ("boekjaar", "2026", date(2026, 12, 31), date(2026, 1, 1), None, "x"),
        "dagen": (
            "boekjaar",
            "2026",
            date(2026, 1, 5),
            date(2026, 12, 27),
            None,
            "x",
        ),
        "soort": (
            "boekjaar",
            "2026-Q1",
            date(2026, 1, 5),
            date(2027, 1, 3),
            None,
            "x",
        ),
        "overlapt": ("boekjaar", "2026", date(2025, 12, 1), date(2026, 11, 29), None, "x"),
        "binnen": (
            "kwartaal",
            "2024-Q1",
            date(2023, 12, 25),
            date(2024, 3, 31),
            None,
            "x",
        ),
        "hoort": (
            "boekjaar",
            "2026",
            date(2026, 1, 5),
            date(2027, 1, 3),
            date(2025, 12, 31),
            "x",
        ),
        "Bron": ("boekjaar", "2026", date(2026, 1, 5), date(2027, 1, 3), None, " "),
    }
    # Per geval één woord dat aangeeft welke regel gold.
    for word, (kind, label, start, end, key, source) in refused.items():
        with pytest.raises(InvalidFiscalPeriodError, match=word):
            _record(runtime, security_id, kind, label, start, end, key, source)
    unchanged = (_calendar(runtime, security_id), _rows(test_database_url))

    _record(runtime, security_id, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28))

    assert stored == [
        ("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29)),
        ("boekjaar", "2025", *week53),
        ("kwartaal", "2025-Q1", date(2024, 12, 30), date(2025, 4, 20)),
    ]
    assert unchanged == (stored, rows)
    assert _calendar(runtime, security_id)[1] == (
        "boekjaar",
        "2025",
        date(2024, 12, 30),
        date(2025, 12, 28),
    )
    assert (
        _scalar(
            test_database_url, "SELECT count(*) FROM evidence.fiscal_periods WHERE label = '2025'"
        )
        == 2
    )
    privileges = _scalar(
        test_database_url,
        "SELECT array[has_table_privilege('aimm_app', 'evidence.fiscal_periods', 'INSERT'), "
        "has_table_privilege('aimm_app', 'evidence.fiscal_periods', 'UPDATE'), "
        "has_table_privilege('aimm_app', 'evidence.fiscal_periods', 'DELETE')]",
    )
    assert privileges == [True, False, False]


def test_boekjaar_dat_een_vastgelegd_kwartaal_buiten_zich_laat_wordt_geweigerd(
    runtime: Runtime, test_database_url: str
) -> None:
    security_id = _security(runtime)
    _record(runtime, security_id, "kwartaal", "2025-Q1", date(2024, 12, 30), date(2025, 4, 20))
    shifted = (date(2025, 1, 6), date(2026, 1, 4))

    with pytest.raises(InvalidFiscalPeriodError, match="binnen"):
        _record(runtime, security_id, "boekjaar", "2025", *shifted)
    _record(runtime, security_id, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28))
    before = (_calendar(runtime, security_id), _rows(test_database_url))
    with pytest.raises(InvalidFiscalPeriodError, match="binnen"):
        _record(runtime, security_id, "boekjaar", "2025", *shifted)

    assert before[1] == 2
    assert (_calendar(runtime, security_id), _rows(test_database_url)) == before


def test_elke_onderneming_heeft_haar_eigen_kalender(runtime: Runtime) -> None:
    ahold = _security(runtime, AHOLD)
    asml = _security(runtime, ASML)
    key = date(2025, 12, 31)
    _record(runtime, ahold, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), key)
    _record(runtime, asml, "boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31), key, "ASML")

    assert _calendar(runtime, ahold) == [
        ("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28))
    ]
    assert _calendar(runtime, asml) == [("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31))]


def test_twee_gelijktijdige_schrijvers_met_overlappende_boekjaren(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    security_id = _security(runtime)
    original = PostgresEvidenceStore.fiscal_periods

    def slow(store: PostgresEvidenceStore, company_id: UUID) -> list[FiscalPeriod]:
        periods = original(store, company_id)
        time.sleep(0.5)  # zonder lock lezen beide schrijvers hier een lege kalender
        return periods

    monkeypatch.setattr(PostgresEvidenceStore, "fiscal_periods", slow)
    start = threading.Barrier(2)
    outcomes: list[str] = []

    def write(label: str, begin: date, end: date) -> None:
        start.wait()
        try:
            _record(runtime, security_id, "boekjaar", label, begin, end)
            outcomes.append("vastgelegd")
        except InvalidFiscalPeriodError:
            outcomes.append("geweigerd")

    writers = [
        threading.Thread(target=write, args=("2025", date(2024, 12, 30), date(2025, 12, 28))),
        threading.Thread(target=write, args=("2026", date(2025, 6, 30), date(2026, 6, 28))),
    ]
    for writer in writers:
        writer.start()
    for writer in writers:
        writer.join(30)

    assert sorted(outcomes) == ["geweigerd", "vastgelegd"]
    assert _rows(test_database_url) == 1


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


def _import_both(
    runtime: Runtime, eodhd: FakeEodhd, register: FakeRegister, security: UUID
) -> None:
    use_cases.import_eodhd(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", eodhd),
        security_id=security,
        dataset="fundamentals",
        force=True,
        now=_NOW,
    )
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
    assert [o.failed for o in outcomes] == [False]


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
    _import_both(runtime, eodhd, register, ahold)
    # Vanaf hier geblokkeerd en geteld: het transport dat de CLI werkelijk kan gebruiken
    # (zoals read_code in scripts/verify-esef-live.sh); PostgreSQL loopt via libpq.
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    proposals = use_cases.fiscal_calendar(runtime.securities, runtime.evidence, ahold, _NOW)
    key = date(2025, 12, 31)
    _record(runtime, ahold, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), key)
    _record(
        runtime,
        ahold,
        "kwartaal",
        "2025-Q1",
        date(2024, 12, 30),
        date(2025, 4, 20),
        date(2025, 3, 31),
    )
    _record(runtime, asml, "boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31), key, "ASML")
    status, _, _ = _cli(runtime, capsys, "bevestiging", str(ahold))
    asml_status, _, _ = _cli(runtime, capsys, "bevestiging", str(asml))
    view = use_cases.confirmation(runtime.securities, runtime.evidence, ahold, _NOW)
    asml_view = use_cases.confirmation(runtime.securities, runtime.evidence, asml, _NOW)

    assert [(p.start, p.end, p.report_ids) for p in proposals.proposals] == [
        (date(2024, 1, 1), date(2024, 12, 29), ("25",)),
        (date(2024, 12, 30), date(2025, 12, 28), ("25",)),
    ]
    assert (status, asml_status) == (0, 0)
    found = _confirmations(view)
    revenue = found["netto_omzet", "2025"]
    assert revenue.status == "bevestigd"
    assert next((v.source, v.origin, v.observation.value) for v in revenue.values) == (
        "esef",
        "25",
        Decimal(1000),
    )
    # ESEF leidend: EODHD wijkt af en is informatief; alleen ESEF telt ook.
    cash = found["liquide_middelen", date(2025, 12, 28)]
    assert (cash.status, cash.automatic) == ("leidend", True)
    assert cash.notice is not None
    profit = found["resultaat_voor_belasting", "2025"]
    assert (profit.status, profit.automatic) == ("leidend", True)
    assert found["netto_omzet", "2025-Q1"].status == "één bron"
    assert found["liquide_middelen", date(2025, 4, 20)].status == "één bron"
    [uncoupled] = view.result.uncoupled
    assert (uncoupled.source, uncoupled.origin, uncoupled.observation.value) == (
        "esef",
        "25",
        Decimal(900),
    )
    assert uncoupled.observation.period_start == date(2024, 1, 1)
    assert calls == []
    assert (len(eodhd.urls), len(register.urls)) == (1, 2)
    assert asml_view.missing == ("esef",)
    assert (asml_view.result.confirmations, asml_view.result.uncoupled) == ((), ())


def test_ambigue_slotkoersnotering_laat_valutabegrippen_leeg_met_reden(
    runtime: Runtime, capsys: pytest.CaptureFixture[str], test_database_url: str
) -> None:
    security_id = _security(runtime, AHOLD, (("eodhd", "AD.AS"),), ())
    _legacy_identifier(test_database_url, security_id, "XBRU", "AD.BR")

    status, out, err = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert status == 0, err
    assert "slotkoersnotering" in out
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, _NOW)
    rows = [
        r
        for r in view.overview.rows
        if r.concept in {"risicovrije_rente", "erp", "impliciet_indexrendement"}
    ]
    assert len(rows) == 3
    assert all(not r.values and r.reason and "slotkoersnotering" in r.reason for r in rows)


def test_twee_noteringen_elk_met_een_bron_geven_beide_bronwaarden_in_het_snapshot(
    runtime: Runtime, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """ESEF op de ene notering en EODHD op de andere: Evidence leest elke bron van haar
    eigen notering, en het snapshot bewaart beide bronwaarden met hun eigen oorsprong."""
    eodhd = FakeEodhd()
    eodhd.answers["fundamentals"] = (
        200,
        json.dumps(fundamentals_payload(["2025-12-31"], [])).encode(),
    )
    register = FakeRegister()
    register.add(register_filing("25", "2025-12-28"), _filing())
    security = _security(runtime, AHOLD, (("esef", LEI),), (("eodhd", _EODHD_CODE),))
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", eodhd),
        security_id=security,
        dataset="fundamentals",
        force=True,
        now=_NOW,
    )
    assert imported.record is not None
    delivery = str(imported.record.delivery_id)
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
    assert [o.failed for o in outcomes] == [False]
    _record(
        runtime,
        security,
        "boekjaar",
        "2025",
        date(2024, 12, 30),
        date(2025, 12, 28),
        date(2025, 12, 31),
    )
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    status, _, _ = _cli(runtime, capsys, "bevestiging", str(security))
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security, _NOW)
    made = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security, date(2026, 3, 31), _NOW
    )

    assert status == 0
    assert view.missing == ()  # geen bron ontbreekt
    revenue = _confirmations(view)["netto_omzet", "2025"]
    assert revenue.status == "bevestigd"
    assert [(v.source, v.origin, v.observation.value) for v in revenue.values] == [
        ("esef", "25", Decimal(1000)),
        ("eodhd", delivery, Decimal(1000)),
    ]
    (value,) = (v for v in made.snapshot.values if v.concept == "netto_omzet")
    assert value.origin == "bevestigd"
    assert value.value == Decimal(1000)
    assert [(s.source, s.origin, s.source_path) for s in value.sources] == [
        ("esef", "25", "25 ifrs-full:Revenue 2024-12-30T00:00:00/2025-12-29T00:00:00"),
        ("eodhd", delivery, "Financials.Income_Statement.yearly.2025-12-31.totalRevenue"),
    ]
    assert calls == []
    assert (len(eodhd.urls), len(register.urls)) == (1, 2)
