"""Boekjaarkalender en bevestiging (F2.9) tegen PostgreSQL, met nepleverancier en nepregister.

Risico's: een ongeldige of overlappende periode die toch wordt opgeslagen (ook via twee
gelijktijdige schrijvers of een correctie), een correctie die de historie wist, een
kalender die tussen ondernemingen lekt, en een leespad dat een leverancier of het register
aanroept of willekeurig een notering kiest.
"""

import json
import socket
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
        "overlapt": ("boekjaar", "2026", date(2025, 12, 1), date(2026, 11, 29), None, "x")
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
