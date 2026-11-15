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
    _observation_id,
    _record,
    _scalar,
    _security,
    _upload,
)

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.contracts import Choice, FiscalPeriodInput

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
    - resultaat_voor_belasting: document 2895 (één bron, alleen document);
    - capex_totaal: alleen EODHD (leidend, telt zonder keuze; esef-leidend-2).
    """
    eodhd = FakeEodhd()
    security_id = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _import(runtime, eodhd, security_id, "1000.00")
    _calendar(runtime, security_id, date(2025, 12, 31))
    document_id = _upload(client, security_id)
    observations: dict[str, UUID] = {}
    for name, concept, value, position in (
        ("omzet", "netto_omzet", "999", "1"),
        ("kas10", "operationele_kasstroom", "10", "1"),
        ("kas11", "operationele_kasstroom", "11", "2"),
        ("liquide", "liquide_middelen", "1000", "1"),
        ("voor_belasting", "resultaat_voor_belasting", "2895", "2"),
    ):
        status, out, err = _record(
            runtime, capsys, security_id, str(document_id), "--positie", position,
            concept=concept, value=value,
        )  # fmt: skip
        assert status == 0, err
        observations[name] = _observation_id(out)
    return security_id, eodhd, observations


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


def _choice_id(out: str) -> UUID:
    return UUID(out.split("keuze ", 1)[1].split(":", 1)[0])


def _choices(runtime: Runtime, security_id: UUID) -> tuple[Choice, ...]:
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        return evidence.choices(company_id)


def _counts(url: str) -> object:
    """Keuzes, intrekkingen van keuzes en snapshots."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.choices), "
        "(SELECT count(*) FROM evidence.choice_withdrawals), "
        "(SELECT count(*) FROM evidence.snapshots)]",
    )


def _below(report: str, line: str) -> list[str]:
    """De ingesprongen regels direct onder `line`."""
    lines = report.splitlines()
    start = lines.index(line) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i].startswith("  ")), len(lines))
    return lines[start:end]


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
        f"Effect {UUID(int=9)} bestaat niet": ("keuze", "vastleggen", str(UUID(int=9)),
            "--begrip", "netto_omzet", "--periode", "2025", "--bron", "document",
            "--reden", "x"),
        "Onbekend begrip 'omzet'": ("--begrip", "omzet"),
        "Periode '2024' staat niet in de actuele kalender": ("--periode", "2024"),
        "Geen ESEF-waarde voor netto_omzet boekjaar 2025": ("--bron", "esef"),
        "liquide_middelen boekjaar 2025 is bevestigd; geen keuze nodig": (
            "--begrip", "liquide_middelen", "--bron", "eodhd"),
        "capex_totaal boekjaar 2025 is leidend: de EODHD-waarde telt automatisch; "
        "geen keuze nodig": (
            "--begrip", "capex_totaal", "--bron", "eodhd"),
        "document heeft meer dan één waarde voor operationele_kasstroom boekjaar 2025": (
            "--begrip", "operationele_kasstroom"),
        "Geen document-waarde met oorsprong onbekend": (
            "--begrip", "operationele_kasstroom", "--oorsprong", "onbekend"),
        "Reden is verplicht": ("--reden", " "),
    }  # fmt: skip
    results = {
        reason: _cli(runtime, capsys, *argv)
        if argv[0] == "keuze"
        else _choose(runtime, capsys, security_id, *argv)
        for reason, argv in refused.items()
    }
    after_refusals = _counts(test_database_url)

    first = _choose(runtime, capsys, security_id)
    kas = _choose(
        runtime, capsys, security_id, "--oorsprong", kas10, concept="operationele_kasstroom"
    )
    second = _choose(runtime, capsys, security_id, source="eodhd", reason="leverancier")
    first_id, second_id = _choice_id(first[1]), _choice_id(second[1])
    _, replaced, _ = _cli(runtime, capsys, "bevestiging", str(security_id))
    withdraw_second = (str(security_id), str(second_id), "--reden", "toch het document")
    elsewhere = _cli(
        runtime, capsys, "keuze", "intrekken", str(other), str(second_id), "--reden", "x"
    )
    withdrawn = _cli(runtime, capsys, "keuze", "intrekken", *withdraw_second)
    again = _cli(runtime, capsys, "keuze", "intrekken", *withdraw_second)
    _, restored, _ = _cli(runtime, capsys, "bevestiging", str(security_id))
    only = _choose(runtime, capsys, security_id, concept="resultaat_voor_belasting")
    for name in ("omzet", "voor_belasting"):
        observation = (str(security_id), str(observations[name]), "--reden", "tikfout")
        assert _cli(runtime, capsys, "waarneming", "intrekken", *observation)[0] == 0
    _, expired, _ = _cli(runtime, capsys, "bevestiging", str(security_id))

    for reason, (status, out, err) in results.items():
        assert (status, out) == (1, ""), reason
        assert reason in err, (reason, err)
    assert after_refusals == [0, 0, 0]
    assert (first[0], kas[0], second[0]) == (0, 0, 0), (first[2], kas[2], second[2])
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
    assert first[1] == (
        f"Vastgelegd: keuze {first_id}: netto_omzet boekjaar 2025 (2024-12-30 t/m 2025-12-28) "
        f"document 999 EUR — waarneming {observations['omzet']}, bron.txt passage 1, "
        "reden: jaarverslag p. 3\n"
    )
    assert (stored[_choice_id(kas[1])].value, stored[_choice_id(kas[1])].origin) == (
        Decimal(10),
        kas10,
    )
    revenue = "netto_omzet boekjaar 2025: conflict — eodhd 1000.00, document 999"
    assert _below(replaced, revenue)[-1] == (
        f"  gekozen: eodhd 1000.00 EUR — keuze {second_id}: leverancier"
    )
    assert elsewhere[0] == 1
    assert "hoort bij een andere onderneming dan dit effect" in elsewhere[2]
    assert withdrawn[0] == 0
    assert withdrawn[1].rstrip().endswith("reden: toch het document")
    assert (again[0], f"Keuze {second_id} is al ingetrokken" in again[2]) == (1, True)
    assert _below(restored, revenue)[-1] == (
        f"  gekozen: document 999 EUR — keuze {first_id}: jaarverslag p. 3"
    )
    # Zonder documentwaarde is netto_omzet een leidende EODHD-jaarwaarde (esef-leidend-2).
    revenue_now = "netto_omzet boekjaar 2025: leidend — EODHD telt automatisch, zonder keuze"
    assert _below(expired, revenue_now)[-1] == f"  keuze {first_id} vervallen"
    # De ingetrokken waarneming was de enige bron: de keuze staat er toch, als vervallen.
    assert only[0] == 0, only[2]
    assert _below(expired, "resultaat_voor_belasting boekjaar 2025: ontbrekend") == [
        f"  keuze {_choice_id(only[1])} vervallen",
        "  toepassing: telt niet; aandacht nodig: vervallen keuze",
    ]
    assert _counts(test_database_url) == [4, 1, 0]


def test_herimport_gelijk_aan_het_document_toont_een_conflict_naast_de_keuze(
    runtime: Runtime, client: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    security_id, eodhd, _ = _setup(runtime, client, capsys)
    chosen = _choose(runtime, capsys, security_id, source="eodhd", reason="leverancier")
    _import(runtime, eodhd, security_id, "1000.00", revenue="999.00")  # nu gelijk aan document
    _, report, _ = _cli(runtime, capsys, "bevestiging", str(security_id))
    document = _choose(runtime, capsys, security_id, reason="toch het document")

    assert chosen[0] == 0, chosen[2]
    revenue = (
        "netto_omzet boekjaar 2025: conflict — gekozen eodhd 1000.00 EUR; "
        "nu eodhd 999.00 EUR, document 999 EUR"
    )
    assert _below(report, revenue)[-1] == (
        f"  gekozen: eodhd 1000.00 EUR — keuze {_choice_id(chosen[1])}: leverancier"
    )
    assert document[0] == 0, document[2]  # het conflict is te kiezen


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
    _, report, _ = _cli(runtime, capsys, "bevestiging", str(security_id))
    cash = next(line for line in report.splitlines() if line.startswith("liquide_middelen op"))
    delivery = _below(report, cash)[0].split("levering ", 1)[1].split(",", 1)[0]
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

    assert cash.startswith("liquide_middelen op 2025-12-28: conflict")
    for status, _, err in (without, by_delivery):
        assert status == 1
        assert "EODHD heeft meer dan één waarde voor liquide_middelen boekjaar 2025" in err
        assert quarterly in err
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
    assert _choose(runtime, capsys, security_id)[0] == 0

    make = ("snapshot", "maken", effect, "--peildatum", _PEILDATUM)
    first = _cli(runtime, capsys, *make)
    first_id = UUID(first[1].split()[1])
    _, first_shown, _ = _cli(runtime, capsys, "snapshot", "toon", effect, str(first_id))
    same = _cli(runtime, capsys, *make)
    chosen = _choose(
        runtime, capsys, security_id, concept="operationele_kasstroom", source="eodhd",
        reason="leverancier",
    )  # fmt: skip
    second = _cli(runtime, capsys, *make)
    second_id = UUID(second[1].split()[1])
    _, second_shown, _ = _cli(runtime, capsys, "snapshot", "toon", effect, str(second_id))
    _import(runtime, eodhd, security_id, "1234.00")
    _, confirmation, _ = _cli(runtime, capsys, "bevestiging", effect)
    third = _cli(runtime, capsys, *make)
    third_id = UUID(third[1].split()[1])
    _, third_shown, _ = _cli(runtime, capsys, "snapshot", "toon", effect, str(third_id))
    _, listed, _ = _cli(runtime, capsys, "snapshot", "toon", effect)
    _, first_again, _ = _cli(runtime, capsys, "snapshot", "toon", effect, str(first_id))
    future = _cli(runtime, capsys, "snapshot", "maken", effect, "--peildatum", "2999-01-01")

    assert first[0] == 0, first[2]
    assert first[1].startswith(f"Snapshot {first_id} (nieuw): peildatum {_PEILDATUM}, ")
    assert "catalogusversie 5, onvolledig" in first[1]
    values = first_shown.split("Opgenomen waarden (", 1)[1].split("Volledigheid:", 1)[0]
    lines = values.splitlines()[1:]
    # Elke EODHD-jaarwaarde telt (esef-leidend-2); niet het conflict zonder keuze en niet
    # de documentwaarde als enige bron.
    assert len(lines) == 22
    choice_id = _choices(runtime, security_id)[0].id
    assert lines[0] == (
        f"  netto_omzet boekjaar 2025: 999 EUR — keuze {choice_id}: jaarverslag p. 3 "
        f"(document 999 (waarneming {observations['omzet']}, bron.txt passage 1))"
    )
    [cash] = [line for line in lines if line.startswith("  liquide_middelen ")]
    assert cash.startswith("  liquide_middelen op 2025-12-28: 1000.00 EUR — bevestigd: eodhd ")
    assert f"document 1000 (waarneming {observations['liquide']}, bron.txt passage 1)" in cash
    [capex] = [line for line in lines if line.startswith("  capex_totaal ")]
    assert capex.startswith("  capex_totaal boekjaar 2025: 1000.00 EUR — bevestigd: eodhd 1000.00 ")
    assert capex.endswith("Financials.Cash_Flow.yearly.2025-12-31.capitalExpenditures)")
    assert "operationele_kasstroom" not in values
    assert "resultaat_voor_belasting" not in values
    assert "netto_omzet (V) kalender: ontbrekend — boekjaarkalender: 1 afgesloten" in first[1]
    assert same[1].startswith(f"Snapshot {first_id} (bestaand): ")
    assert chosen[0] == 0, chosen[2]
    assert second[1].startswith(f"Snapshot {second_id} (nieuw): ")
    assert second_id != first_id
    assert (
        "operationele_kasstroom (V) boekjaar 2025: ongeldig — waarde niet bevestigd tegen het "
        "document"
    ) in second[1]
    # Herimport: de keuze blijft, de bevestiging toont het conflict naast de keuze.
    cash = "operationele_kasstroom boekjaar 2025: conflict"
    [cash_line] = [line for line in confirmation.splitlines() if line.startswith(cash)]
    under = _below(confirmation, cash_line)
    assert under[0].startswith("  eodhd 1234.00 EUR — levering ")
    assert under[-1].startswith("  gekozen: eodhd 1000.00 EUR — keuze ")
    assert third[1].startswith(f"Snapshot {third_id} (nieuw): ")
    assert len({first_id, second_id, third_id}) == 3
    assert "  operationele_kasstroom boekjaar 2025: 1000.00 EUR — keuze " in third_shown
    assert second_shown.replace(str(second_id), "") != third_shown.replace(str(third_id), "")
    assert first_again == first_shown
    assert [line.split(":")[0].strip() for line in listed.splitlines()[1:]] == [
        str(first_id),
        str(second_id),
        str(third_id),
    ]
    old_value = _scalar(
        test_database_url,
        "SELECT count(*) FROM evidence.financial_observations WHERE concept = "
        "'operationele_kasstroom' AND value = 1000.00",
    )
    assert old_value == 1
    assert future[0] == 1
    assert "Peildatum 2999-01-01 ligt in de toekomst" in future[2]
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
    flow = _choose(runtime, capsys, security_id)
    stock = _choose(
        runtime, capsys, security_id, "--oorsprong", str(observations["liquide"]),
        concept="liquide_middelen",
    )  # fmt: skip
    flow_id, stock_id = _choice_id(flow[1]), _choice_id(stock[1])

    def record(end: date, source: str) -> None:
        period = FiscalPeriodInput("boekjaar", "2025", _YEAR[2], end, source, date(2025, 12, 31))
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security_id, period)

    record(_YEAR[3], "jaarverslag 2025, p. 2, opnieuw")
    _, same, _ = _cli(runtime, capsys, "bevestiging", effect)
    record(date(2026, 1, 3), "correctie: 53 weken")
    _, corrected, _ = _cli(runtime, capsys, "bevestiging", effect)
    made = _cli(runtime, capsys, "snapshot", "maken", effect, "--peildatum", _PEILDATUM)

    assert (flow[0], stock[0], made[0]) == (0, 0, 0), (flow[2], stock[2], made[2])
    # Dezelfde datums opnieuw vastgelegd: beide keuzes gelden.
    assert f"  gekozen: document 999 EUR — keuze {flow_id}: jaarverslag p. 3" in same
    assert f"  gekozen: document 1000 EUR — keuze {stock_id}: jaarverslag p. 3" in same
    assert "vervallen" not in same
    # Andere datums: beide keuzes vervallen; het snapshot neemt niets op de oude datums op.
    for line, choice_id in (
        ("netto_omzet boekjaar 2025: ontbrekend", flow_id),
        ("liquide_middelen op 2025-12-28: ontbrekend", stock_id),
    ):
        assert _below(corrected, line) == [
            f"  keuze {choice_id} vervallen",
            "  toepassing: telt niet; aandacht nodig: vervallen keuze",
        ]
    [snapshot] = use_cases.snapshots(runtime.securities, runtime.evidence, security_id)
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
        withdrawn = _cli(
            app, capsys, "keuze", "intrekken", str(security_id), str(_choice_id(choice[1])),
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
