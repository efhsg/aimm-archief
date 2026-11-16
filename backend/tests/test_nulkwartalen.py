"""Nulkwartalen (esef-leidend-4): pure functies, synthetische bedragen; Meetbare acceptatie
1-6 van `.ai/features/nulkwartalen`.

Risico's: een kwartaal zonder waarde dat als nul telt terwijl het jaar niet sluit, het begrip
negatief kan zijn, een keuze of documentwaarde meespeelt of het jaaranker alleen uit EODHD
komt; en een afgeleide nul die R3, het overzicht of het snapshot anders behandelt dan als nul
met haar bronnen.
"""

from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from test_kwartalen_automatisch import (
    CALENDAR,
    PEILDATUM,
    _choice,
    _document_quarter,
    _status,
    eodhd_year,
    esef,
    rounding,
    run,
)

from aimm.evidence.completeness import confirm, current_choices, overview, with_annual_sum
from aimm.evidence.contracts import Choice, FinancialObservation, ManualObservation, SourceValue

_KEYS = (date(2025, 3, 31), date(2025, 6, 30), date(2025, 9, 30), date(2025, 12, 31))
_TAG = "DividendsPaidClassifiedAsFinancingActivities"


def present(amounts: Mapping[int, str], concept: str = "betaald_dividend") -> list[SourceValue]:
    """EODHD-kwartaalwaarden voor alleen de genoemde kwartalen (1-4)."""
    return [
        SourceValue(
            "eodhd",
            "L1",
            FinancialObservation(
                concept, "kwartaal", _KEYS[n - 1], Decimal(amount), "bedrag", "EUR",
                f"L1 {concept} {_KEYS[n - 1]}",
            ),
        )
        for n, amount in amounts.items()
    ]  # fmt: skip


def dividend(q3: str = "459000000") -> list[SourceValue]:
    """Ahold 2025: ESEF-jaar 1070 mln (decimals -6), EODHD alleen Q2 en Q3."""
    return [
        esef("betaald_dividend", _TAG, "1070000000"),
        *present({2: "611000000", 3: q3}),
    ]


@pytest.mark.parametrize("q3", ["459000000", "460500000"])  # verschil 0 en 1,5 mln (de marge)
def test_ma1_ma2_ontbrekende_kwartalen_zijn_afgeleid_nul_als_de_jaarsom_sluit(q3: str) -> None:
    found, taken, statuses = run(dividend(q3), rounding(_TAG))

    assert _status(found, "betaald_dividend", "2025") == [
        "afgeleid",
        "leidend",
        "leidend",
        "afgeleid",
    ]
    notice = found["betaald_dividend", "2025-Q1"].notice
    assert notice is not None
    assert "jaaranker boekjaar 2025 is 1070000000" in notice
    assert "marge 1500000" in notice
    assert "nul voor de ontbrekende kwartalen (2025-Q1, 2025-Q4)" in notice
    quarters = {
        v.period.label: v
        for v in taken
        if v.concept == "betaald_dividend" and v.period is not None and v.period.kind == "kwartaal"
    }
    assert {label: (v.origin, v.value) for label, v in quarters.items()} == {
        "2025-Q1": ("afgeleid", Decimal(0)),
        "2025-Q2": ("bevestigd", Decimal(611000000)),
        "2025-Q3": ("bevestigd", Decimal(q3)),
        "2025-Q4": ("afgeleid", Decimal(0)),
    }
    assert [(s.source, s.value) for s in quarters["2025-Q1"].sources] == [
        ("esef", Decimal(1070000000)),
        ("eodhd", Decimal(611000000)),
        ("eodhd", Decimal(q3)),
    ]
    # R3 telt de afgeleide nul als nul: alle vier beschikbaar.
    assert {statuses["betaald_dividend", f"2025-Q{n}"] for n in range(1, 5)} == {"beschikbaar"}


def test_ma2_buiten_de_marge_geen_afgeleide_nul() -> None:
    found, taken, statuses = run(dividend("462000000"), rounding(_TAG))  # verschil 3 mln

    assert [found["betaald_dividend", f"2025-Q{n}"].status for n in (2, 3)] == ["één bron"] * 2
    assert ("betaald_dividend", "2025-Q1") not in found
    assert not [v for v in taken if v.origin == "afgeleid"]
    assert statuses["betaald_dividend", "2025-Q1"] == "ontbrekend"


def test_ma3_een_vrij_begrip_krijgt_geen_afgeleide_nul() -> None:
    tag = "IncreaseDecreaseInWorkingCapital"
    values = [
        esef("mutatie_werkkapitaal", tag, "1070000000"),
        *present({2: "611000000", 3: "459000000"}, "mutatie_werkkapitaal"),
    ]

    found, _, _ = run(values, rounding(tag))

    assert ("mutatie_werkkapitaal", "2025-Q1") not in found
    assert found["mutatie_werkkapitaal", "2025-Q2"].status == "één bron"


@pytest.mark.parametrize("case", ["keuze", "document", "eodhd-jaar"])
def test_ma4_keuze_documentwaarde_of_eodhd_jaaranker_geeft_esef_leidend_3(case: str) -> None:
    values = dividend()
    choices: list[Choice] = []
    manual: list[ManualObservation] = []
    if case == "keuze":
        q2 = next(p for p in CALENDAR if p.label == "2025-Q2")
        choices = [
            replace(
                _choice("eodhd", "611000000", "L1"), concept="betaald_dividend",
                period_kind="kwartaal", period_label=q2.label, period_start=q2.start,
                period_end=q2.end,
            )
        ]  # fmt: skip
    elif case == "document":
        manual = [replace(_document_quarter("2025-Q1", "0"), concept="betaald_dividend")]
    else:
        values = [eodhd_year("betaald_dividend", "1070000000"), *values[1:]]

    found, taken, _ = run(values, rounding(_TAG), choices=choices, manual=manual)

    assert not [c for c in found.values() if c.status == "afgeleid"]
    assert not [v for v in taken if v.origin == "afgeleid"]
    assert found["betaald_dividend", "2025-Q3"].status == "één bron"


def test_ma5_een_esef_jaar_nul_zonder_kwartalen_geeft_vier_afgeleide_nullen() -> None:
    found, taken, statuses = run([esef("betaald_dividend", _TAG, "0")], rounding(_TAG))

    assert _status(found, "betaald_dividend", "2025") == ["afgeleid"] * 4
    zeros = [v for v in taken if v.origin == "afgeleid"]
    assert [(v.value, [s.source for s in v.sources]) for v in zeros] == [(Decimal(0), ["esef"])] * 4
    assert {statuses["betaald_dividend", f"2025-Q{n}"] for n in range(1, 5)} == {"beschikbaar"}


def test_het_overzicht_toont_een_afgeleide_nul_als_bruikbaar_zonder_bronwaarde() -> None:
    current = current_choices((), (), CALENDAR)
    result = with_annual_sum(
        confirm(CALENDAR, dividend()),
        current,
        CALENDAR,
        reference_date=PEILDATUM,
        rounding=rounding(_TAG),
    )

    shown = overview(CALENDAR, result, (), (), current, reference_date=PEILDATUM)

    q1 = next(
        r
        for r in shown.rows
        if r.concept == "betaald_dividend" and r.period is not None and r.period.label == "2025-Q1"
    )
    assert (q1.status, q1.values, q1.usable, q1.attention, q1.automatic) == (
        "afgeleid",
        (),
        True,
        None,
        False,
    )
