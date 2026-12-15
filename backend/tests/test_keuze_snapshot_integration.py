"""Snapshot volgens besluit D2 (bronvolgorde zonder keuzes) tegen PostgreSQL, met de
EODHD-fixture en zonder netwerk.

Risico's: een lager geplaatste bron die telt terwijl een hogere er is, een verschil zonder
melding, een snapshot dat verandert of dubbel ontstaat, een leespad dat een leverancier
aanroept, en wijzig- of wisrechten voor `aimm_app`.
"""

import json
import socket
import urllib.request
from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_security_identity import AHOLD
from test_waarneming_integration import (
    _app_url,
    _calendar,
    _cli,
    _client,
    _observations,
    _record,
    _scalar,
    _security,
    _upload,
)

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import OverviewRow, Snapshot
from aimm.normalization.catalog import CATALOG_VERSION
from aimm.sources.adapters.eodhd import EodhdClient

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 10, 12, tzinfo=UTC)
_KEY = "2025-12-31"
_PEILDATUM = "2026-03-31"


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _fundamentals(
    cash_flow: str = "1000.00", revenue: str = "1000.00", quarter_cash: str | None = None
) -> bytes:
    """Alle gemapte velden 1000.00 voor boekjaar 2025; kasstroom en omzet apart. Met
    `quarter_cash` ook een kwartaalrij op dezelfde datum, met die liquide middelen. De
    schulddelen zijn 0, zodat het totaal precies de leases bevat (afleiding bruto schuld)."""
    payload: dict[str, Any] = fundamentals_payload([_KEY], [] if quarter_cash is None else [_KEY])
    financials = payload["Financials"]
    financials["Balance_Sheet"]["yearly"][_KEY] |= {
        "longTermDebt": "0.00",
        "shortLongTermDebt": "0.00",
    }
    financials["Cash_Flow"]["yearly"][_KEY]["totalCashFromOperatingActivities"] = cash_flow
    financials["Income_Statement"]["yearly"][_KEY]["totalRevenue"] = revenue
    if quarter_cash is not None:
        financials["Balance_Sheet"]["quarterly"][_KEY]["cash"] = quarter_cash
    return json.dumps(payload).encode()


def _import(
    runtime: Runtime, eodhd: FakeEodhd, security_id: UUID, cash_flow: str, **fields: str
) -> None:
    eodhd.answers["fundamentals"] = (200, _fundamentals(cash_flow, **fields))
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", eodhd),
        security_id=security_id,
        dataset="fundamentals",
        force=True,
        now=_NOW,
    )
    assert imported.record is not None
    assert imported.record.outcome == "published"


def _setup(
    runtime: Runtime, client: TestClient, capsys: pytest.CaptureFixture[str]
) -> tuple[UUID, FakeEodhd, dict[str, UUID]]:
    """EODHD (alles 1000.00) en documentwaarden voor boekjaar 2025:

    - netto_omzet: document 990 (verschil meer dan 0,5%; het document telt);
    - operationele_kasstroom: document 10 en 11 (verschil binnen de documenten);
    - liquide_middelen: document 1000 (bevestigd);
    - capex_totaal: alleen EODHD (telt, met melding).
    """
    eodhd = FakeEodhd()
    security_id = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _import(runtime, eodhd, security_id, "1000.00")
    _calendar(runtime, security_id)
    document_id = _upload(client, security_id)
    names = {
        ("netto_omzet", Decimal(990)): "omzet",
        ("operationele_kasstroom", Decimal(10)): "kas10",
        ("operationele_kasstroom", Decimal(11)): "kas11",
        ("liquide_middelen", Decimal(1000)): "liquide",
    }
    for concept, value in names:
        position = "2" if value == Decimal(11) else "1"
        status, _, err = _record(
            runtime, capsys, security_id, str(document_id), "--positie", position,
            concept=concept, value=str(value),
        )  # fmt: skip
        assert status == 0, err
    return (
        security_id,
        eodhd,
        {names[o.concept, o.value]: o.id for o in _observations(runtime, security_id)},
    )


def _rows(runtime: Runtime, security_id: UUID) -> dict[tuple[str, object], OverviewRow]:
    """Het overzicht van de bevestiging per (begrip, periodelabel of datum)."""
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, _NOW)
    return {
        (r.concept, r.period.label if r.period is not None else r.on_date): r
        for r in view.overview.rows
    }


def _snapshots(runtime: Runtime, security_id: UUID) -> tuple[Snapshot, ...]:
    return use_cases.snapshots(runtime.securities, runtime.evidence, security_id)


def _count(url: str) -> object:
    return _scalar(url, "SELECT count(*) FROM evidence.snapshots")


_STAND = date(2025, 12, 28)


def test_snapshot_neemt_de_bronvolgorde_op_en_blijft_onveranderd_na_herimport(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    security_id, eodhd, observations = _setup(runtime, client, capsys)
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    # Het leespad doet geen request; de herimport loopt via de nep-transport van de fixture.
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)
    effect = str(security_id)
    rows = _rows(runtime, security_id)
    make = ("snapshot", "maken", effect, "--peildatum", _PEILDATUM)
    first = _cli(runtime, capsys, *make)
    [first_snapshot] = _snapshots(runtime, security_id)
    same = _cli(runtime, capsys, *make)
    after_same = _snapshots(runtime, security_id)
    _import(runtime, eodhd, security_id, "1234.00")
    second = _cli(runtime, capsys, *make)
    listed = _snapshots(runtime, security_id)
    future = _cli(runtime, capsys, "snapshot", "maken", effect, "--peildatum", "2999-01-01")

    assert (first[0], same[0], second[0]) == (0, 0, 0), (first[2], second[2])
    assert after_same == (first_snapshot,)  # dezelfde inhoud: het bestaande snapshot
    assert (first_snapshot.reference_date, first_snapshot.catalog_version) == (
        date.fromisoformat(_PEILDATUM),
        CATALOG_VERSION,
    )
    values = {
        (v.concept, v.period.label if v.period is not None else v.on_date): v
        for v in first_snapshot.values
    }
    assert {v.origin for v in values.values()} <= {"bevestigd", "afgeleid"}
    debt = values["bruto_schuld_zonder_leases", _STAND]
    assert (debt.value, debt.origin) == (Decimal("0.00"), "afgeleid")
    # Document gaat voor EODHD; het verschil is een melding.
    revenue = values["netto_omzet", "2025"]
    assert revenue.value == Decimal(990)
    assert [(s.source, s.origin) for s in revenue.sources] == [
        ("document", str(observations["omzet"]))
    ]
    omzet = rows["netto_omzet", "2025"]
    assert "EODHD wijkt af: 1000.00 EUR" in (omzet.notice or "")
    # Twee documentwaarden: één telt, de andere staat in de melding.
    kas = values["operationele_kasstroom", "2025"]
    assert kas.value in {Decimal(10), Decimal(11)}
    assert "document wijkt af" in (rows["operationele_kasstroom", "2025"].notice or "")
    cash = values["liquide_middelen", _STAND]
    assert (cash.value, cash.origin) == (Decimal("1000.00"), "bevestigd")
    assert {s.source for s in cash.sources} == {"eodhd", "document"}
    capex = values["capex_totaal", "2025"]
    assert capex.value == Decimal("1000.00")
    [capex_source] = capex.sources
    assert capex_source.source == "eodhd"
    assert capex_source.source_path.endswith(".capitalExpenditures")
    assert "telt zonder document" in (rows["capex_totaal", "2025"].notice or "")
    # Herimport: een nieuw snapshot, het eerste blijft onveranderd.
    first_id, second_snapshot = listed[0].id, listed[1]
    assert first_id != second_snapshot.id
    assert use_cases.snapshot(runtime.securities, runtime.evidence, security_id, first_id) == (
        first_snapshot
    )
    assert future[0] == 1  # peildatum in de toekomst
    assert _count(test_database_url) == 2
    assert calls == []
    assert len(eodhd.urls) == 2  # alleen de twee expliciete imports


def test_als_aimm_app_snapshot_maken_nooit_wijzigen_of_wissen(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
    tmp_path: Path,
) -> None:
    security_id, _, _ = _setup(runtime, client, capsys)
    url = _app_url(test_database_url)
    app = Runtime(Settings(database_url=url, documents_dir=tmp_path / "docs"))
    try:
        made = _cli(app, capsys, "snapshot", "maken", str(security_id))
    finally:
        app.dispose()
    engine = create_engine(url, hide_parameters=True)
    refused: list[str] = []
    try:
        for statement in (
            "UPDATE evidence.snapshots SET outcome = 'volledig'",
            "DELETE FROM evidence.snapshots",
        ):
            with (
                pytest.raises(ProgrammingError, match="permission denied"),
                engine.begin() as connection,
            ):
                assert connection.execute(text("SELECT current_user")).scalar() == "aimm_app"
                connection.execute(text(statement))
            refused.append(statement)
    finally:
        engine.dispose()

    assert made[0] == 0, made[2]
    assert len(refused) == 2
    assert _count(test_database_url) == 1
