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
from uuid import UUID, uuid4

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


def _violations(url: str, security_id: UUID) -> list[tuple[str, int]]:
    """De alleen-lezen query van de gegevenscontrole uit de spec
    (sec-identifier-per-effect), beperkt tot één effect."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            rows = connection.execute(
                text(
                    "SELECT l.security_id, p.provider, count(*) AS geldig"
                    " FROM securities.provider_identifiers p"
                    " JOIN securities.listings l ON l.id = p.listing_id"
                    " WHERE p.valid_from <= current_date"
                    " AND (p.valid_until IS NULL OR p.valid_until >= current_date)"
                    " GROUP BY l.security_id, p.provider"
                    " HAVING count(*) > 1"
                )
            ).all()
    finally:
        engine.dispose()
    return [(row.provider, row.geldig) for row in rows if row.security_id == security_id]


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
        "na einde": ("boekjaar", "2026", date(2026, 12, 31), date(2026, 1, 1), None, "x"),
        "364 tot en met 371 dagen": (
            "boekjaar",
            "2026",
            date(2026, 1, 5),
            date(2026, 12, 27),
            None,
            "x",
        ),
        "past niet bij soort boekjaar": (
            "boekjaar",
            "2026-Q1",
            date(2026, 1, 5),
            date(2027, 1, 3),
            None,
            "x",
        ),
        "overlapt": ("boekjaar", "2026", date(2025, 12, 1), date(2026, 11, 29), None, "x"),
        "ligt niet binnen boekjaar 2024": (
            "kwartaal",
            "2024-Q1",
            date(2023, 12, 25),
            date(2024, 3, 31),
            None,
            "x",
        ),
        "hoort al bij boekjaar 2025": (
            "boekjaar",
            "2026",
            date(2026, 1, 5),
            date(2027, 1, 3),
            date(2025, 12, 31),
            "x",
        ),
        "Bron is verplicht": ("boekjaar", "2026", date(2026, 1, 5), date(2027, 1, 3), None, " "),
    }
    for reason, (kind, label, start, end, key, source) in refused.items():
        with pytest.raises(InvalidFiscalPeriodError, match=reason):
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

    with pytest.raises(InvalidFiscalPeriodError, match="ligt niet binnen boekjaar 2025"):
        _record(runtime, security_id, "boekjaar", "2025", *shifted)
    _record(runtime, security_id, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28))
    before = (_calendar(runtime, security_id), _rows(test_database_url))
    with pytest.raises(InvalidFiscalPeriodError, match="ligt niet binnen boekjaar 2025"):
        _record(runtime, security_id, "boekjaar", "2025", *shifted)

    assert before[1] == 2
    assert (_calendar(runtime, security_id), _rows(test_database_url)) == before


def test_elke_onderneming_heeft_haar_eigen_kalender(
    runtime: Runtime, capsys: pytest.CaptureFixture[str]
) -> None:
    ahold = _security(runtime, AHOLD)
    asml = _security(runtime, ASML)
    key = date(2025, 12, 31)
    _record(runtime, ahold, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), key)
    _record(runtime, asml, "boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31), key, "ASML")

    _, ahold_out, _ = _cli(runtime, capsys, "kalender", "toon", str(ahold))
    _, asml_out, _ = _cli(runtime, capsys, "kalender", "toon", str(asml))

    assert "boekjaar 2025: 2024-12-30 t/m 2025-12-28 (364 dagen), bron: ESEF filing 25" in ahold_out
    assert "2025-01-01" not in ahold_out
    assert "boekjaar 2025: 2025-01-01 t/m 2025-12-31 (365 dagen), bron: ASML" in asml_out
    assert "2024-12-30" not in asml_out


def test_onbekend_effect_geeft_een_fout_en_schrijft_niets(
    runtime: Runtime, test_database_url: str, capsys: pytest.CaptureFixture[str]
) -> None:
    unknown = str(uuid4())
    commands = [
        ("kalender", "toon", unknown),
        ("kalender", "vastleggen", unknown, "--soort", "boekjaar", "--label", "2025",
         "--begin", "2024-12-30", "--einde", "2025-12-28", "--bron", "ESEF filing 25"),
        ("bevestiging", unknown),
    ]  # fmt: skip

    results = [_cli(runtime, capsys, *argv) for argv in commands]

    assert [(status, out) for status, out, _ in results] == [(1, "")] * 3
    assert all(f"Effect {unknown} bestaat niet" in err for _, _, err in results)
    assert _rows(test_database_url) == 0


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

    _, proposal, _ = _cli(runtime, capsys, "kalender", "toon", str(ahold))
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
    status, report, _ = _cli(runtime, capsys, "bevestiging", str(ahold))
    asml_status, asml_report, _ = _cli(runtime, capsys, "bevestiging", str(asml))

    assert "boekjaar 2024-01-01 t/m 2024-12-29 (364 dagen), filing 25" in proposal
    assert "boekjaar 2024-12-30 t/m 2025-12-28 (364 dagen), filing 25" in proposal
    assert status == 0
    lines = report.splitlines()
    assert "netto_omzet boekjaar 2025: bevestigd" in lines
    assert (
        "  esef 1000 EUR — filing 25, 25 ifrs-full:Revenue 2024-12-30T00:00:00/2025-12-29T00:00:00"
        in lines
    )
    # ESEF leidend: EODHD wijkt af en is informatief; alleen ESEF telt ook.
    cash = lines.index(
        "liquide_middelen op 2025-12-28: leidend — ESEF telt automatisch, zonder keuze"
    )
    assert "  EODHD wijkt af, informatief: boekjaar 1000.00 EUR; ESEF 999 EUR telt" in lines[cash:]
    assert (
        "resultaat_voor_belasting boekjaar 2025: leidend — ESEF telt automatisch, zonder keuze"
        in lines
    )
    assert "netto_omzet kwartaal 2025-Q1: één bron" in lines
    assert "liquide_middelen op 2025-04-20: één bron" in lines
    uncoupled = lines.index("Niet gekoppeld (1):")
    assert lines[uncoupled + 1].startswith(
        "  netto_omzet boekjaar 2024-01-01 t/m 2024-12-29: esef 900 EUR — filing 25"
    )
    assert lines[-1].endswith("niet gekoppeld 1")
    assert calls == []
    assert (len(eodhd.urls), len(register.urls)) == (1, 2)
    assert asml_status == 0
    assert "ESEF ontbreekt: het effect heeft geen geldige esef-identifier" in asml_report
    assert asml_report.splitlines()[-1] == (
        "Totaal: leidend 0, bevestigd 0, conflict 0, één bron 0, niet gekoppeld 0"
    )


def test_twee_geldige_eodhd_identifiers_is_een_fout_zonder_request(
    runtime: Runtime, capsys: pytest.CaptureFixture[str], test_database_url: str
) -> None:
    security_id = _security(runtime, AHOLD, (("eodhd", "AD.AS"),), ())
    assert _violations(test_database_url, security_id) == []
    _legacy_identifier(test_database_url, security_id, "XBRU", "AD.BR")
    # De gegevenscontrole uit de spec vindt precies deze schending.
    assert _violations(test_database_url, security_id) == [("eodhd", 2)]

    status, out, err = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert (status, out) == (1, "")
    assert "heeft 2 geldige eodhd-identifiers; verwacht precies één" in err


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

    status, report, _ = _cli(runtime, capsys, "bevestiging", str(security))
    made = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security, date(2026, 3, 31), _NOW
    )

    assert status == 0
    lines = report.splitlines()
    revenue = lines.index("netto_omzet boekjaar 2025: bevestigd")
    assert lines[revenue + 1].startswith("  esef 1000 EUR — filing 25")
    assert lines[revenue + 2].startswith(f"  eodhd 1000.00 EUR — levering {delivery}")
    assert "geen geldige" not in report  # geen bron ontbreekt
    (value,) = (v for v in made.snapshot.values if v.concept == "netto_omzet")
    assert value.origin == "bevestigd"
    assert value.value == Decimal(1000)
    assert [(s.source, s.origin, s.source_path) for s in value.sources] == [
        ("esef", "25", "25 ifrs-full:Revenue 2024-12-30T00:00:00/2025-12-29T00:00:00"),
        ("eodhd", delivery, "Financials.Income_Statement.yearly.2025-12-31.totalRevenue"),
    ]
    assert calls == []
    assert (len(eodhd.urls), len(register.urls)) == (1, 2)
