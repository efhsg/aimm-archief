"""Keuze en snapshot (F2.9) tegen PostgreSQL, met de EODHD-fixture en zonder netwerk.

Risico's: een ongeldige keuze die toch wordt opgeslagen, een keuze die door een herimport
verandert of daarna zonder zichtbaar conflict blijft staan, een conflict dat niet te kiezen
is, een vervallen keuze die uit de bevestiging verdwijnt of meetelt, een vervangen keuze die
meetelt, een keuze op een gecorrigeerde kalenderperiode die meetelt, een snapshot dat
verandert of dubbel ontstaat, een leespad dat een leverancier aanroept, en wijzig- of
wisrechten voor `aimm_app`.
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
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import (
    _YEAR,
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
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.catalog import CATALOG_VERSION
from aimm.evidence.contracts import Choice, FiscalPeriodInput, OverviewRow, Snapshot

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
    `quarter_cash` ook een kwartaalrij op dezelfde datum, met die liquide middelen."""
    payload: dict[str, Any] = fundamentals_payload([_KEY], [] if quarter_cash is None else [_KEY])
    financials = payload["Financials"]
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
        runtime.evidence,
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

    - netto_omzet: document 999 (conflict);
    - operationele_kasstroom: document 10 en 11 (conflict, twee documentwaarden);
    - liquide_middelen: document 1000 (bevestigd);
    - resultaat_voor_belasting: document 2895 voor kwartaal 2025-Q1 (één bron, alleen
      document; een documentjaar alleen is leidend, esef-leidend-5);
    - capex_totaal: alleen EODHD (leidend, telt zonder keuze; esef-leidend-2).
    """
    eodhd = FakeEodhd()
    security_id = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _import(runtime, eodhd, security_id, "1000.00")
    _calendar(runtime, security_id, date(2025, 12, 31))
    document_id = _upload(client, security_id)
    names = {
        ("netto_omzet", Decimal(999)): "omzet",
        ("operationele_kasstroom", Decimal(10)): "kas10",
        ("operationele_kasstroom", Decimal(11)): "kas11",
        ("liquide_middelen", Decimal(1000)): "liquide",
        ("resultaat_voor_belasting", Decimal(2895)): "voor_belasting",
    }
    for concept, value in names:
        position = "2" if value in {Decimal(11), Decimal(2895)} else "1"
        period = "2025-Q1" if concept == "resultaat_voor_belasting" else "2025"
        status, _, err = _record(
            runtime, capsys, security_id, str(document_id), "--positie", position,
            concept=concept, value=str(value), period=period,
        )  # fmt: skip
        assert status == 0, err
    return (
        security_id,
        eodhd,
        {names[o.concept, o.value]: o.id for o in _observations(runtime, security_id)},
    )


def _choose(  # noqa: PLR0913 — de keuzevelden blijven expliciet
    runtime: Runtime,
    capsys: pytest.CaptureFixture[str],
    security_id: UUID,
    *extra: str,
    concept: str = "netto_omzet",
    source: str = "document",
    reason: str = "jaarverslag p. 3",
) -> tuple[int, str, str]:
    return _cli(
        runtime, capsys, "keuze", "vastleggen", str(security_id), "--begrip", concept,
        "--periode", "2025", "--bron", source, "--reden", reason, *extra,
    )  # fmt: skip


def _choices(runtime: Runtime, security_id: UUID) -> tuple[Choice, ...]:
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        return evidence.choices(company_id)


def _chosen(
    runtime: Runtime,
    capsys: pytest.CaptureFixture[str],
    security_id: UUID,
    *extra: str,
    **fields: str,
) -> UUID:
    """`keuze vastleggen` met exit 0; het ID van de nieuwe keuze."""
    before = {c.id for c in _choices(runtime, security_id)}
    status, _, err = _choose(runtime, capsys, security_id, *extra, **fields)
    assert status == 0, err
    (new,) = {c.id for c in _choices(runtime, security_id)} - before
    return new


def _rows(runtime: Runtime, security_id: UUID) -> dict[tuple[str, object], OverviewRow]:
    """Het overzicht van de bevestiging per (begrip, periodelabel of datum)."""
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, _NOW)
    return {
        (r.concept, r.period.label if r.period is not None else r.on_date): r
        for r in view.overview.rows
    }


def _current(row: OverviewRow) -> tuple[UUID, bool] | None:
    """Het ID van de actuele keuze en of die is vervallen."""
    return None if row.current is None else (row.current.choice.id, row.current.expired)


def _snapshots(runtime: Runtime, security_id: UUID) -> tuple[Snapshot, ...]:
    return use_cases.snapshots(runtime.securities, runtime.evidence, security_id)


def _counts(url: str) -> object:
    """Keuzes, intrekkingen van keuzes en snapshots."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.choices), "
        "(SELECT count(*) FROM evidence.choice_withdrawals), "
        "(SELECT count(*) FROM evidence.snapshots)]",
    )


_STAND = date(2025, 12, 28)


def test_keuze_vastleggen_weigeren_vervangen_intrekken_en_vervallen(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id, _, observations = _setup(runtime, client, capsys)
    other = _security(runtime, ASML)
    kas10 = str(observations["kas10"])

    refused: dict[str, tuple[str, ...]] = {
        "periode buiten de kalender": ("--periode", "2024"),
        "bron zonder waarde": ("--bron", "esef"),
        "bevestigd": ("--begrip", "liquide_middelen", "--bron", "eodhd"),
        "leidend": ("--begrip", "capex_totaal", "--bron", "eodhd"),
        "twee documentwaarden zonder oorsprong": ("--begrip", "operationele_kasstroom"),
        "onbekende oorsprong": ("--begrip", "operationele_kasstroom", "--oorsprong", "onbekend"),
        "geen reden": ("--reden", " "),
    }
    results = {case: _choose(runtime, capsys, security_id, *argv) for case, argv in refused.items()}
    after_refusals = _counts(test_database_url)

    first_id = _chosen(runtime, capsys, security_id)
    kas_id = _chosen(
        runtime, capsys, security_id, "--oorsprong", kas10, concept="operationele_kasstroom"
    )
    second_id = _chosen(runtime, capsys, security_id, source="eodhd", reason="leverancier")
    replaced = _rows(runtime, security_id)["netto_omzet", "2025"]
    withdraw_second = (str(security_id), str(second_id), "--reden", "toch het document")
    elsewhere = _cli(
        runtime, capsys, "keuze", "intrekken", str(other), str(second_id), "--reden", "x"
    )
    withdrawn = _cli(runtime, capsys, "keuze", "intrekken", *withdraw_second)
    again = _cli(runtime, capsys, "keuze", "intrekken", *withdraw_second)
    restored = _rows(runtime, security_id)["netto_omzet", "2025"]
    only_id = _chosen(
        runtime, capsys, security_id, "--periode", "2025-Q1", concept="resultaat_voor_belasting"
    )
    for name in ("omzet", "voor_belasting"):
        observation = (str(security_id), str(observations[name]), "--reden", "tikfout")
        assert _cli(runtime, capsys, "waarneming", "intrekken", *observation)[0] == 0
    expired = _rows(runtime, security_id)

    assert {case: (status, out, bool(err)) for case, (status, out, err) in results.items()} == {
        case: (1, "", True) for case in refused
    }
    assert after_refusals == [0, 0, 0]
    stored = {c.id: c for c in _choices(runtime, security_id)}
    chosen = stored[first_id]
    assert (
        chosen.concept, chosen.period_kind, chosen.period_label, chosen.period_start,
        chosen.period_end, chosen.value, chosen.unit, chosen.currency, chosen.source,
        chosen.origin, chosen.source_path, chosen.reason,
    ) == (
        "netto_omzet", "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28),
        Decimal(999), "bedrag", "EUR", "document", str(observations["omzet"]),
        "bron.txt passage 1", "jaarverslag p. 3",
    )  # fmt: skip
    assert (stored[kas_id].value, stored[kas_id].origin) == (Decimal(10), kas10)
    assert (replaced.status, _current(replaced)) == ("conflict", (second_id, False))
    assert (elsewhere[0], withdrawn[0], again[0]) == (1, 0, 1)
    assert stored[second_id].withdrawal_reason == "toch het document"
    assert _current(restored) == (first_id, False)
    # Zonder documentwaarde is netto_omzet een leidende EODHD-jaarwaarde (esef-leidend-2).
    revenue = expired["netto_omzet", "2025"]
    assert (revenue.status, _current(revenue)) == ("leidend", (first_id, True))
    # De ingetrokken waarneming was de enige bron: de keuze staat er toch, als vervallen.
    before_tax = expired["resultaat_voor_belasting", "2025-Q1"]
    assert (before_tax.status, _current(before_tax), before_tax.usable) == (
        "ontbrekend",
        (only_id, True),
        False,
    )
    assert before_tax.attention is not None
    assert _counts(test_database_url) == [4, 1, 0]


def test_jaar_en_kwartaalstand_uit_een_levering_zijn_te_kiezen_op_bronpad(
    runtime: Runtime, client: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    security_id, eodhd, _ = _setup(runtime, client, capsys)
    use_cases.record_fiscal_period(
        runtime.securities, runtime.evidence, security_id,
        FiscalPeriodInput("kwartaal", "2025-Q4", date(2025, 10, 6), date(2025, 12, 28),
                          "kwartaalbericht", date(2025, 12, 31)),
    )  # fmt: skip
    _import(runtime, eodhd, security_id, "1000.00", quarter_cash="999.00")
    cash = _rows(runtime, security_id)["liquide_middelen", _STAND]
    (delivery,) = {v.value.origin for v in cash.values if v.value.source == "eodhd"}
    quarterly = f"Financials.Balance_Sheet.quarterly.{_KEY}.cash"

    def choose(*origin: str) -> tuple[int, str, str]:
        return _choose(
            runtime, capsys, security_id, *origin, concept="liquide_middelen", source="eodhd"
        )

    without, by_delivery, by_path = (
        choose(),
        choose("--oorsprong", delivery),
        choose("--oorsprong", quarterly),
    )

    assert cash.status == "conflict"
    # Twee EODHD-waarden uit één levering: alleen het bronpad maakt de keuze eenduidig.
    assert (without[0], by_delivery[0]) == (1, 1)
    assert by_path[0] == 0, by_path[2]
    [stored] = _choices(runtime, security_id)
    assert (stored.value, stored.origin, stored.source_path) == (
        Decimal("999.00"), delivery, quarterly,
    )  # fmt: skip


def test_snapshot_neemt_keuzes_en_bevestigd_op_en_blijft_onveranderd_na_herimport(  # noqa: PLR0915 — één keten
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
    choice_id = _chosen(runtime, capsys, security_id)

    make = ("snapshot", "maken", effect, "--peildatum", _PEILDATUM)
    first = _cli(runtime, capsys, *make)
    [first_snapshot] = _snapshots(runtime, security_id)
    same = _cli(runtime, capsys, *make)
    after_same = _snapshots(runtime, security_id)
    _chosen(
        runtime, capsys, security_id, concept="operationele_kasstroom", source="eodhd",
        reason="leverancier",
    )  # fmt: skip
    second = _cli(runtime, capsys, *make)
    _import(runtime, eodhd, security_id, "1234.00")
    flow = _rows(runtime, security_id)["operationele_kasstroom", "2025"]
    third = _cli(runtime, capsys, *make)
    listed = _snapshots(runtime, security_id)
    future = _cli(runtime, capsys, "snapshot", "maken", effect, "--peildatum", "2999-01-01")

    assert (first[0], same[0], second[0], third[0]) == (0, 0, 0, 0), (first[2], second[2])
    assert after_same == (first_snapshot,)  # dezelfde inhoud: het bestaande snapshot
    assert (first_snapshot.reference_date, first_snapshot.catalog_version) == (
        date.fromisoformat(_PEILDATUM),
        CATALOG_VERSION,
    )
    assert first_snapshot.outcome == "onvolledig"
    values = {
        (v.concept, v.period.label if v.period is not None else v.on_date): v
        for v in first_snapshot.values
    }
    # Elke EODHD-jaarwaarde telt (esef-leidend-2); niet het conflict zonder keuze en niet
    # de documentwaarde als enige bron. Daarbij de afgeleide bruto schuld zonder leases.
    assert len(values) == 24
    debt = values["bruto_schuld_zonder_leases", _STAND]
    assert (debt.value, debt.origin) == (Decimal("0.00"), "afgeleid")
    revenue = values["netto_omzet", "2025"]
    assert (revenue.value, revenue.origin, revenue.choice_id) == (Decimal(999), "keuze", choice_id)
    assert [(s.source, s.origin) for s in revenue.sources] == [
        ("document", str(observations["omzet"]))
    ]
    cash = values["liquide_middelen", _STAND]
    assert (cash.value, cash.origin) == (Decimal("1000.00"), "bevestigd")
    assert {s.source for s in cash.sources} == {"eodhd", "document"}
    assert ("document", str(observations["liquide"])) in {
        (s.source, s.origin) for s in cash.sources
    }
    capex = values["capex_totaal", "2025"]
    assert (capex.value, capex.origin) == (Decimal("1000.00"), "bevestigd")
    [capex_source] = capex.sources
    assert capex_source.source == "eodhd"
    assert capex_source.source_path.endswith(".capitalExpenditures")
    assert not {"operationele_kasstroom", "resultaat_voor_belasting"} & {k[0] for k in values}
    gaps = {
        c.status
        for c in first_snapshot.completeness.combinations
        if c.concept == "netto_omzet" and c.period is None and c.on_date is None
    }
    assert gaps == {"ontbrekend"}  # de kalender mist boekjaren
    first_id, second_snapshot, third_snapshot = listed[0].id, listed[1], listed[2]
    assert [
        c.status
        for c in second_snapshot.completeness.combinations
        if c.concept == "operationele_kasstroom"
        and c.period is not None
        and c.period.label == "2025"
    ] == ["ongeldig"]  # gekozen EODHD-waarde zonder gelijke documentwaarde
    # Herimport: de keuze blijft, de bevestiging toont het conflict naast de keuze.
    assert flow.status == "conflict"
    assert [v.value.observation.value for v in flow.values if v.value.source == "eodhd"] == [
        Decimal("1234.00")
    ]
    assert flow.current is not None
    assert (flow.current.choice.value, flow.current.expired) == (Decimal("1000.00"), False)
    assert len({first_id, second_snapshot.id, third_snapshot.id}) == 3
    kas = next(v for v in third_snapshot.values if v.concept == "operationele_kasstroom")
    assert (kas.value, kas.origin) == (Decimal("1000.00"), "keuze")
    assert (second_snapshot.values, second_snapshot.completeness) != (
        third_snapshot.values,
        third_snapshot.completeness,
    )
    assert use_cases.snapshot(runtime.securities, runtime.evidence, security_id, first_id) == (
        first_snapshot
    )
    old_value = _scalar(
        test_database_url,
        "SELECT count(*) FROM evidence.financial_observations WHERE concept = "
        "'operationele_kasstroom' AND value = 1000.00",
    )
    assert old_value == 1
    assert future[0] == 1  # peildatum in de toekomst
    assert _counts(test_database_url) == [2, 0, 3]
    assert calls == []
    assert len(eodhd.urls) == 2  # alleen de twee expliciete imports


def test_keuze_vervalt_als_de_kalender_haar_periode_corrigeert(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id, _, observations = _setup(runtime, client, capsys)
    effect = str(security_id)
    # Een tweede documentwaarde maakt de stand liquide_middelen een conflict, dus te kiezen.
    assert _record(
        runtime, capsys, security_id, str(_upload(client, security_id)),
        concept="liquide_middelen", value="1001",
    )[0] == 0  # fmt: skip
    flow_id = _chosen(runtime, capsys, security_id)
    stock_id = _chosen(
        runtime, capsys, security_id, "--oorsprong", str(observations["liquide"]),
        concept="liquide_middelen",
    )  # fmt: skip

    def record(end: date, source: str) -> None:
        period = FiscalPeriodInput("boekjaar", "2025", _YEAR[2], end, source, date(2025, 12, 31))
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security_id, period)

    def current() -> dict[UUID, tuple[str, bool, bool]]:
        """Per actuele keuze: status van de combinatie, vervallen en bruikbaar.

        Niet via `_rows`: na de correctie delen de oude en de nieuwe periode het label 2025.
        """
        view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, _NOW)
        return {
            row.current.choice.id: (row.status, row.current.expired, row.usable)
            for row in view.overview.rows
            if row.current is not None
        }

    record(_YEAR[3], "jaarverslag 2025, p. 2, opnieuw")
    same = current()
    record(date(2026, 1, 3), "correctie: 53 weken")
    corrected = current()
    made = _cli(runtime, capsys, "snapshot", "maken", effect, "--peildatum", _PEILDATUM)

    assert made[0] == 0, made[2]
    # Dezelfde datums opnieuw vastgelegd: beide keuzes gelden.
    assert same == {flow_id: ("conflict", False, True), stock_id: ("conflict", False, True)}
    # Andere datums: beide keuzes vervallen; het snapshot neemt niets op de oude datums op.
    assert corrected == {
        flow_id: ("ontbrekend", True, False),
        stock_id: ("ontbrekend", True, False),
    }
    [snapshot] = _snapshots(runtime, security_id)
    old = (_YEAR[2], _YEAR[3])
    assert [
        v for v in snapshot.values
        if v.on_date == _YEAR[3] or (v.period is not None and (v.period.start, v.period.end) == old)
    ] == []  # fmt: skip
    assert [v.choice_id for v in snapshot.values if v.choice_id is not None] == []
    assert _counts(test_database_url) == [2, 0, 1]


def test_als_aimm_app_kiezen_en_snapshot_maken_nooit_wijzigen_of_wissen(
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
        choice = _choose(app, capsys, security_id)
        (chosen,) = _choices(runtime, security_id)
        withdrawn = _cli(
            app, capsys, "keuze", "intrekken", str(security_id), str(chosen.id),
            "--reden", "proef",
        )  # fmt: skip
        made = _cli(app, capsys, "snapshot", "maken", str(security_id))
    finally:
        app.dispose()
    engine = create_engine(url, hide_parameters=True)
    refused: list[str] = []
    try:
        for statement in (
            "UPDATE evidence.choices SET reason = 'x'",
            "DELETE FROM evidence.choices",
            "UPDATE evidence.choice_withdrawals SET reason = 'x'",
            "DELETE FROM evidence.choice_withdrawals",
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

    assert (choice[0], withdrawn[0], made[0]) == (0, 0, 0), (choice[2], withdrawn[2], made[2])
    assert len(refused) == 6
    assert _counts(test_database_url) == [1, 1, 1]
