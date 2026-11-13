"""Voorgesteld boekjaarlabel (redesign 1): pure functie, synthetische ESEF-waarden.

Risico: een verkeerd voorgevuld label, dat de gebruiker met één klik bevestigt en waarmee de
kerncijfers stil het verkeerde jaar tonen. Het label is het kalenderjaar met de meeste dagen
(begin en einde inclusief); bij gelijkspel het jaar van de einddatum.
"""

from datetime import date
from decimal import Decimal

import pytest

from aimm.evidence.api import propose_fiscal_years
from aimm.evidence.contracts import FinancialObservation


@pytest.mark.parametrize(
    ("start", "end", "label"),
    [
        (date(2019, 12, 30), date(2021, 1, 3), "2020"),
        (date(2021, 1, 4), date(2022, 1, 2), "2021"),
        (date(2024, 12, 30), date(2025, 12, 28), "2025"),
        (date(2023, 7, 2), date(2024, 7, 1), "2024"),  # 183 dagen in elk jaar
    ],
)
def test_label_is_het_jaar_met_de_meeste_dagen(start: date, end: date, label: str) -> None:
    flow = FinancialObservation(
        "netto_omzet", "boekjaar", end, Decimal(1), "bedrag", "EUR", "X", start, "A"
    )
    (proposal,) = propose_fiscal_years((), (flow,))
    assert (proposal.start, proposal.end, proposal.label) == (start, end, label)
