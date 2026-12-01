"""Boekjaren uit ESEF (kalender-weg): pure functie, synthetische ESEF-waarden.

Risico: een verkeerd boekjaar, waarmee de kerncijfers stil het verkeerde jaar tonen. Het
label is het kalenderjaar met de meeste dagen (begin en einde inclusief); bij gelijkspel het
jaar van de einddatum. Wijken twee filings af over hetzelfde jaar, dan telt de nieuwste.
"""

from datetime import date
from decimal import Decimal

import pytest

from aimm.evidence.api import derive_fiscal_years
from aimm.evidence.contracts import FinancialObservation


def _flow(start: date, end: date, filing: str) -> FinancialObservation:
    return FinancialObservation(
        "netto_omzet", "boekjaar", end, Decimal(1), "bedrag", "EUR", "X", start, filing
    )


@pytest.mark.parametrize(
    ("start", "end", "label"),
    [
        (date(2019, 12, 30), date(2021, 1, 3), "2020"),
        (date(2023, 7, 2), date(2024, 7, 1), "2024"),  # 183 dagen in elk jaar
    ],
)
def test_label_is_het_jaar_met_de_meeste_dagen(start: date, end: date, label: str) -> None:
    (year,) = derive_fiscal_years((_flow(start, end, "A"),), {"A": end})
    assert (year.kind, year.start, year.end, year.label) == ("boekjaar", start, end, label)


def test_bij_afwijkende_filings_telt_de_nieuwste_met_melding() -> None:
    old = _flow(date(2024, 1, 1), date(2024, 12, 29), "A")
    new = _flow(date(2024, 1, 1), date(2024, 12, 31), "B")
    half_year = _flow(date(2025, 1, 1), date(2025, 6, 30), "B")

    (year,) = derive_fiscal_years(
        (old, new, half_year), {"A": date(2024, 12, 29), "B": date(2025, 12, 31)}
    )

    assert (year.label, year.end) == ("2024", date(2024, 12, 31))
    assert year.source.startswith("ESEF: B; wijkt af van 2024-01-01 t/m 2024-12-29 uit A")
