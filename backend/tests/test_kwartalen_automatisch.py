"""Kwartalen via kalendervoorstel en jaarsom (esef-leidend-3): pure functies, synthetische
bedragen; Meetbare acceptatie 1-6, 8 en 9 van `.ai/features/kwartalen-automatisch`.

Risico's: een kwartaal dat zonder bewezen totaal automatisch telt (ook bij een jaaranker
van alleen EODHD, twee gelijke kwartalen of een controleblokkade), een afrondingsverschil
dat de jaarsom of R3 ten onrechte laat falen of slagen, een kwartaalvoorstel met verkeerde
datums of dat een bestaand kwartaal overlapt, en een kalendertekort over kwartalen die
niet meer vereist zijn.
"""

import json
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from aimm.evidence.api import QUARTER_RULE_MONTHS, QUARTER_RULE_WEEKS, propose_quarters
from aimm.evidence.completeness import (
    EsefRounding,
    check_completeness,
    confirm,
    current_choices,
    snapshot_observations,
    snapshot_rulings,
    snapshot_values,
    with_annual_sum,
)
from aimm.evidence.contracts import (
    Choice,
    CompletenessInput,
    Confirmation,
    FilingCheck,
    FinancialObservation,
    FiscalPeriod,
    ManualObservation,
    SnapshotValue,
    SourceKind,
    SourceValue,
)
from aimm.evidence.normalization import esef_rounding

_COMPANY = uuid4()
_NOW = datetime(2026, 11, 15, tzinfo=UTC)
PEILDATUM = date(2026, 11, 15)
P2024 = "2024-01-01T00:00:00/2024-12-30T00:00:00"
P2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"


def _year(label: str, start: date, end: date) -> FiscalPeriod:
    return FiscalPeriod(_COMPANY, "boekjaar", label, start, end, "ESEF", None, _NOW)


Y2024 = _year("2024", date(2024, 1, 1), date(2024, 12, 29))
Y2025 = _year("2025", date(2024, 12, 30), date(2025, 12, 28))


def _confirmed(*years: FiscalPeriod) -> tuple[FiscalPeriod, ...]:
    """De boekjaren met hun voorgestelde kwartalen, bevestigd zonder EODHD-sleutel."""
    quarters = tuple(
        FiscalPeriod(_COMPANY, "kwartaal", p.label, p.start, p.end, p.rule, None, _NOW)
        for p in propose_quarters(years)
    )
    return (*years, *quarters)


CALENDAR = _confirmed(Y2024, Y2025)
# EODHD-kwartaalsleutels zijn kalenderkwartaaleinden.
_KEYS = {
    "2024": (date(2024, 3, 31), date(2024, 6, 30), date(2024, 9, 30), date(2024, 12, 31)),
    "2025": (date(2025, 3, 31), date(2025, 6, 30), date(2025, 9, 30), date(2025, 12, 31)),
}
_PATHS = {"2024": f"ifrs-full:Revenue {P2024}", "2025": f"ifrs-full:Revenue {P2025}"}


def esef(concept: str, ifrs: str, amount: str, year: FiscalPeriod = Y2025) -> SourceValue:
    """Een ESEF-jaarwaarde met het bronpad van `_esef`: filing, concept en periode."""
    path = _PATHS[year.label].replace("Revenue", ifrs)
    return SourceValue(
        "esef",
        "F1",
        FinancialObservation(
            concept, "boekjaar", year.end, Decimal(amount), "bedrag", "EUR", f"F1 {path}",
            period_start=year.start, report_id="F1",
        ),
    )  # fmt: skip


def eodhd_year(concept: str, amount: str, year: FiscalPeriod = Y2025) -> SourceValue:
    key = date(int(year.label), 12, 31)
    return SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            concept, "boekjaar", key, Decimal(amount), "bedrag", "EUR", f"L1 {concept} {key}"
        ),
    )


def quarters(concept: str, amounts: Sequence[str], year: str = "2025") -> list[SourceValue]:
    """EODHD-kwartaalwaarden op kalenderkwartaalsleutels; zonder periodebegin, zoals EODHD."""
    return [
        SourceValue(
            "eodhd",
            "L1",
            FinancialObservation(
                concept, "kwartaal", key, Decimal(amount), "bedrag", "EUR", f"L1 {concept} {key}"
            ),
        )
        for key, amount in zip(_KEYS[year], amounts, strict=False)
    ]


def rounding(concept: str = "Revenue", year: str = "2025", decimals: int = -6) -> EsefRounding:
    """De afronding zoals `esef_rounding` haar uit de opgeslagen filing leest."""
    item = {
        "value": "1",
        "decimals": decimals,
        "dimensions": {
            "concept": f"ifrs-full:{concept}",
            "entity": "scheme:LEI1",
            "period": P2024 if year == "2024" else P2025,
            "unit": "iso4217:EUR",
        },
    }
    namespaces = {"ifrs-full": "https://xbrl.ifrs.org/taxonomy/2024-03-27/ifrs-full"}
    payload = {"documentInfo": {"namespaces": namespaces}, "facts": {"f1": item}}
    return esef_rounding(json.dumps(payload), "F1")


def run(  # noqa: PLR0913 — de invoer blijft expliciet
    values: list[SourceValue],
    esef_round: EsefRounding | None = None,
    *,
    choices: Sequence[Choice] = (),
    checks: Sequence[FilingCheck] = (),
    manual: Sequence[ManualObservation] = (),
    calendar: tuple[FiscalPeriod, ...] = CALENDAR,
    reference_date: date = PEILDATUM,
) -> tuple[dict[tuple[str, object], Confirmation], tuple[SnapshotValue, ...], dict[object, str]]:
    """Bevestiging met jaarsom, wat een nieuw snapshot opneemt en zijn volledigheid."""
    current = current_choices(choices, (), calendar)
    result = with_annual_sum(
        confirm(calendar, values, manual, checks),
        current,
        calendar,
        reference_date=reference_date,
        checks=checks,
        rounding=esef_round,
    )
    taken = snapshot_values(result.confirmations, current)
    completeness = check_completeness(
        CompletenessInput(
            _COMPANY,
            reference_date,
            tuple(p.period for p in calendar),
            snapshot_observations(taken, current, checks, esef_round),
            snapshot_rulings(result.confirmations, current),
        )
    )
    found: dict[tuple[str, object], Confirmation] = {
        (c.concept, c.period.label if c.period is not None else c.on_date): c
        for c in result.confirmations
    }
    statuses: dict[object, str] = {
        (c.concept, c.period.label): c.status for c in completeness.combinations if c.period
    }
    return found, taken, statuses


def _status(found: dict[tuple[str, object], Confirmation], concept: str, year: str) -> list[str]:
    return [found[concept, f"{year}-Q{n}"].status for n in range(1, 5)]


# --- Kalendervoorstel (Meetbare acceptatie 1, 2 en 9) ------------------------------------


def test_ma1_kwartaalvoorstellen_volgen_weken_of_maanden() -> None:
    weekly = propose_quarters([Y2025])
    long_year = propose_quarters([_year("2020", date(2019, 12, 30), date(2021, 1, 3))])
    monthly = propose_quarters([_year("2025", date(2025, 1, 1), date(2025, 12, 31))])

    assert [(p.label, p.start, p.end) for p in weekly] == [
        ("2025-Q1", date(2024, 12, 30), date(2025, 3, 30)),
        ("2025-Q2", date(2025, 3, 31), date(2025, 6, 29)),
        ("2025-Q3", date(2025, 6, 30), date(2025, 9, 28)),
        ("2025-Q4", date(2025, 9, 29), date(2025, 12, 28)),
    ]
    assert {(p.year, p.rule) for p in weekly} == {("2025", QUARTER_RULE_WEEKS)}
    q4 = long_year[-1]
    assert (q4.start, q4.end, (q4.end - q4.start).days + 1) == (
        date(2020, 9, 28),
        date(2021, 1, 3),
        98,
    )
    assert [(p.start, p.end) for p in monthly] == [
        (date(2025, 1, 1), date(2025, 3, 31)),
        (date(2025, 4, 1), date(2025, 6, 30)),
        (date(2025, 7, 1), date(2025, 9, 30)),
        (date(2025, 10, 1), date(2025, 12, 31)),
    ]
    assert {p.rule for p in monthly} == {QUARTER_RULE_MONTHS}


# --- Jaarsom (Meetbare acceptatie 3, 4 en 8) ---------------------------------------------

_AHOLD_2025 = ["23276000000", "23092000000", "22494000000", "23490000000"]  # som 92352000000


def test_ma3_kwartalen_die_optellen_tot_het_esef_jaar_zijn_leidend_en_tellen() -> None:
    values = [esef("netto_omzet", "Revenue", "92352000000"), *quarters("netto_omzet", _AHOLD_2025)]

    found, taken, statuses = run(values, rounding())

    assert _status(found, "netto_omzet", "2025") == ["leidend"] * 4
    notice = found["netto_omzet", "2025-Q1"].notice
    assert notice is not None and "jaarsom" in notice
    counted = [v for v in taken if v.period is not None and v.period.kind == "kwartaal"]
    assert [(v.period.label, v.origin) for v in counted if v.period is not None] == [
        (f"2025-Q{n}", "bevestigd") for n in range(1, 5)
    ]
    assert {statuses["netto_omzet", f"2025-Q{n}"] for n in range(1, 5)} == {"beschikbaar"}


def _revenue(annual: str, amounts: Sequence[str], year: FiscalPeriod = Y2025) -> list[SourceValue]:
    return [
        esef("netto_omzet", "Revenue", annual, year),
        *quarters("netto_omzet", amounts, year.label),
    ]


@pytest.mark.parametrize(
    ("last", "esef_round", "expected"),
    [("23492500000", True, "leidend"), ("23492500001", True, "één bron")],
)
def test_de_marge_is_de_som_van_de_halve_afrondingseenheden(
    last: str, esef_round: bool, expected: str
) -> None:
    values = _revenue("92352000000", [*_AHOLD_2025[:3], last])

    found, _, _ = run(values, rounding() if esef_round else None)

    assert _status(found, "netto_omzet", "2025") == [expected] * 4


def _document_quarter(label: str, amount: str) -> ManualObservation:
    period = next(p for p in CALENDAR if p.label == label)
    return ManualObservation(
        id=uuid4(), company_id=_COMPANY, concept="netto_omzet", period_kind="kwartaal",
        period_label=label, period_start=period.start, period_end=period.end,
        value=Decimal(amount), unit="bedrag", currency="EUR", document_id=uuid4(),
        document_security_id=uuid4(), filename="kwartaalbericht.pdf",
        media_type="application/pdf", position=1, reason="synthetisch", recorded_at=_NOW,
    )  # fmt: skip


def test_ma8_jaaranker_van_alleen_eodhd_of_twee_gelijke_kwartalen_blijft_een_bron() -> None:
    eodhd_only, _, _ = run([eodhd_year("netto_omzet", "92352000000"),
                            *quarters("netto_omzet", _AHOLD_2025)])  # fmt: skip
    equal = ["23000000000", "23000000000", "23176000000", "23176000000"]  # som 92352000000
    twins, _, _ = run(_revenue("92352000000", equal), rounding())

    assert eodhd_only["netto_omzet", "2025"].status == "leidend"  # het jaar telt wel
    assert _status(eodhd_only, "netto_omzet", "2025") == ["één bron"] * 4
    assert _status(twins, "netto_omzet", "2025") == ["één bron"] * 4


def _choice(source: SourceKind, amount: str, origin: str) -> Choice:
    return Choice(
        id=UUID(int=7), company_id=_COMPANY, concept="netto_omzet", period_kind="boekjaar",
        period_label="2025", period_start=Y2025.start, period_end=Y2025.end,
        value=Decimal(amount), unit="bedrag", currency="EUR", source=source, origin=origin,
        source_path=f"{origin} pad", reason="proef", recorded_at=_NOW,
    )  # fmt: skip


@pytest.mark.parametrize(
    ("extra", "expected"),
    [("keuze", "één bron")],
)
def test_ma8_een_kwartaal_met_keuze_houdt_het_jaar_een_bron(extra: str, expected: str) -> None:
    """Q1 heeft naast de EODHD-waarde een keuze: alle vier blijven zoals ze waren, ook als de
    som met de gekozen waarde zou aansluiten (R4-F1). Met een gelijke documentwaarde is Q1
    `bevestigd` en tellen de andere via de gemengde jaarsom (esef-leidend-6)."""
    values = _revenue("92352000000", _AHOLD_2025)
    q1 = next(p for p in CALENDAR if p.label == "2025-Q1")
    choice = replace(
        _choice("eodhd", "23276000000", "L1"), period_kind="kwartaal", period_label="2025-Q1",
        period_start=q1.start, period_end=q1.end if extra == "keuze" else q1.end.replace(day=1),
    )  # fmt: skip
    manual = [_document_quarter("2025-Q1", "23276000000")] if extra == "document" else []
    choices = [] if extra == "document" else [choice]

    found, _, _ = run(values, rounding(), choices=choices, manual=manual)

    assert [found["netto_omzet", f"2025-Q{n}"].status for n in range(2, 5)] == [expected] * 3


# --- Esef-leidend-5: documentkwartalen via de jaarsom ------------------------------------


def test_esef_afronding_per_feit_de_nauwkeurigste_en_zonder_decimals_nul() -> None:
    def item(concept: str, decimals: int | None, **extra: str) -> dict[str, object]:
        dimensions = {"concept": f"ifrs-full:{concept}", "entity": "scheme:L", "period": P2025,
                      "unit": "iso4217:EUR"} | extra  # fmt: skip
        found: dict[str, object] = {"value": "1", "dimensions": dimensions}
        return found if decimals is None else found | {"decimals": decimals}

    namespaces = {"ifrs-full": "https://xbrl.ifrs.org/taxonomy/2024-03-27/ifrs-full"}
    facts = {
        "a": item("Revenue", -6),
        "b": item("Revenue", -3),
        "c": item("GrossProfit", None),
        "d": item("Inventories", -6, **{"ifrs-full:Segment": "x"}),  # dimensionaal
    }
    payload = {"documentInfo": {"namespaces": namespaces}, "facts": facts}

    found = esef_rounding(json.dumps(payload), "F9")

    assert found == {
        ("F9", f"ifrs-full:Revenue {P2025}"): Decimal(500),
        ("F9", f"ifrs-full:GrossProfit {P2025}"): Decimal(0),
    }
    assert esef_rounding("geen json", "F9") == {}


# --- R3 met marge (Meetbare acceptatie 6) ------------------------------------------------


# --- Vereiste perioden (Meetbare acceptatie 5) -------------------------------------------
