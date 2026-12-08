"""Boekjaren uit ESEF en EODHD, met synthetische bronwaarden.

Risico: een verkeerd boekjaar, waarmee de kerncijfers stil het verkeerde jaar tonen. Het
label is het kalenderjaar met de meeste dagen (begin en einde inclusief); bij gelijkspel het
jaar van de einddatum. Wijken twee filings af over hetzelfde jaar, dan telt de nieuwste.
"""

import json
from datetime import date
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest

from aimm.evidence.api import Evidence, derive_fiscal_years
from aimm.evidence.contracts import CalculationCurrency, FinancialObservation, SourceListings
from aimm.evidence.normalization import eodhd_year_currencies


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


def _fundamentals(*year_ends: str, income_currency: str = "GBP") -> str:
    return json.dumps(
        {
            "General": {},
            "Financials": {
                "Balance_Sheet": {
                    "yearly": {
                        end: {"totalAssets": "1000", "currency_symbol": "GBP"} for end in year_ends
                    }
                },
                "Income_Statement": {
                    "yearly": {
                        end: {"netIncome": "0", "currency_symbol": income_currency}
                        for end in year_ends
                    }
                    | {"2022-06-30": {"netIncome": "20", "currency_symbol": "GBP"}}
                },
            },
        }
    )


def test_eodhd_boekjaar_vraagt_beide_jaarstaten() -> None:
    years = eodhd_year_currencies(_fundamentals("2024-02-29"))

    (year,) = derive_fiscal_years((), {}, years)

    assert (year.start, year.end, year.label, year.source) == (
        date(2023, 3, 1), date(2024, 2, 29), "2023", "EODHD: 2024-02-29",
    )  # fmt: skip


def test_eodhd_beperkt_de_boekjaren_alleen_zonder_esef() -> None:
    year_ends = [date(2020, 12, 30), *(date(year, 12, 31) for year in range(2021, 2026))]
    esef_end = date(2019, 12, 31)
    esef = _flow(date(2019, 1, 1), esef_end, "A")

    without_esef = derive_fiscal_years((), {}, reversed(year_ends))
    with_esef = derive_fiscal_years((esef,), {"A": esef_end}, reversed(year_ends))

    assert [year.end for year in without_esef] == year_ends[1:]
    assert without_esef[0].start == date(2020, 12, 31)
    assert [year.end for year in with_esef] == [esef_end, *year_ends]


def test_eodhd_vult_pas_aan_na_de_marge_en_voorkomt_opeenvolgende_dubbele_labels() -> None:
    end = date(2024, 6, 30)
    esef = _flow(date(2023, 7, 3), end, "A")  # evenveel dagen in 2023 en 2024
    years = eodhd_year_currencies(
        _fundamentals("2023-06-30", "2024-06-30", "2024-07-07", "2025-06-30", "2026-06-30")
    )

    calendar = derive_fiscal_years((esef,), {"A": end}, years)

    assert [(p.label, p.start, p.end) for p in calendar] == [
        ("2024", date(2023, 7, 3), end),
        ("2025", date(2024, 7, 1), date(2025, 6, 30)),
        ("2026", date(2025, 7, 1), date(2026, 6, 30)),
    ]


@pytest.mark.parametrize(
    ("day", "income_currency", "expected"),
    [
        (date(2025, 12, 1), "GBP", CalculationCurrency("GBP", "2024", "EODHD")),
        (date(2021, 12, 1), "GBP", CalculationCurrency("GBP", "2020", "EODHD")),
        (date(2020, 12, 31), "USD", CalculationCurrency(None, "2020", "EODHD")),
        (date(2020, 12, 30), "GBP", CalculationCurrency(None, None)),
    ],
)
def test_rekenvaluta_uit_beide_eodhd_jaarrijen_op_peildatum(
    day: date, income_currency: str, expected: CalculationCurrency
) -> None:
    store = Mock()
    store.last_import.return_value = Mock(delivery_id=uuid4())
    store.delivery_payload.return_value = _fundamentals(
        *(f"{year}-12-31" for year in range(2020, 2026)), income_currency=income_currency
    )
    evidence = Evidence(store, Mock())

    result = evidence.calculation_currency(SourceListings(None, uuid4()), day)

    assert result == expected
