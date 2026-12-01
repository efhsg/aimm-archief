"""Nulkwartalen (esef-leidend-4): pure functies, synthetische bedragen; Meetbare acceptatie
1-6 van `.ai/features/nulkwartalen`.

Risico's: een kwartaal zonder waarde dat als nul telt terwijl het jaar niet sluit, het begrip
negatief kan zijn, een keuze of documentwaarde meespeelt of het jaaranker alleen uit EODHD
komt; en een afgeleide nul die R3 of het snapshot anders behandelt dan als nul met haar bronnen.
"""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal

import pytest
from test_kwartalen_automatisch import (
    _status,
    esef,
    rounding,
    run,
)

from aimm.evidence.contracts import FinancialObservation, SourceValue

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


@pytest.mark.parametrize("q3", ["459000000"])  # verschil 0 en 1,5 mln (de marge)
def test_ma1_ma2_ontbrekende_kwartalen_zijn_afgeleid_nul_als_de_jaarsom_sluit(q3: str) -> None:
    found, taken, statuses = run(dividend(q3), rounding(_TAG))

    assert _status(found, "betaald_dividend", "2025") == [
        "afgeleid",
        "leidend",
        "leidend",
        "afgeleid",
    ]
    notice = found["betaald_dividend", "2025-Q1"].notice
    assert notice is not None and "jaaranker" in notice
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
