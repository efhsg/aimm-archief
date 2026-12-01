"""Boekjaren uit ESEF en bevestiging (F2.9) tegen PostgreSQL, met nepleverancier en
nepregister.

Risico's: boekjaren die niet uit de ESEF-filings komen, EODHD dat niet aan het boekjaar
koppelt, een onderneming die de boekjaren van een andere ziet, en een leespad dat een
leverancier of het register aanroept of willekeurig een notering kiest.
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
from aimm.evidence.contracts import Confirmation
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
