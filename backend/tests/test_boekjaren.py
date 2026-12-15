"""Boekjaren uit ESEF en EODHD, met synthetische bronwaarden.

Risico: een verkeerd boekjaar, waarmee de kerncijfers stil het verkeerde jaar tonen. Het
label is het kalenderjaar met de meeste dagen (begin en einde inclusief); bij gelijkspel het
jaar van de einddatum. Wijken twee filings af over hetzelfde jaar, dan telt de nieuwste.
"""

import json
from dataclasses import replace
from datetime import UTC, date, datetime, time
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest

from aimm.application.evidence import Evidence
from aimm.evidence.contracts import (
    CalculationCurrency,
    FinancialObservation,
    ImportPoging,
    NormalizedFacts,
    ReportReference,
    SourceListings,
)
from aimm.normalization.api import (
    derive_fiscal_years,
    sec_delivery,
    select_reports,
    selected_reports,
)
from aimm.normalization.mapping import delivery_extract, eodhd_year_currencies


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
    now = datetime.now(UTC)
    record = Mock(delivery_id=uuid4(), outcome="published", fetched_at=now)
    store.financial_candidates.side_effect = lambda _, dataset: (
        ((record, now),) if dataset == "fundamentals" else ()
    )
    store.delivery_extract.return_value = delivery_extract(
        "fundamentals",
        _fundamentals(
            *(f"{year}-12-31" for year in range(2020, 2026)), income_currency=income_currency
        ),
        None,
    )
    evidence = Evidence(store, Mock())

    result = evidence.calculation_currency(SourceListings(None, uuid4()), day)

    assert result == expected
    store.facts.assert_not_called()


def _filing(end: date) -> ReportReference:
    return ReportReference(end.isoformat(), end, datetime.combine(end, time(), UTC), "register")


def test_bronkeuze_weigert_andere_cik_en_rapport_buiten_importvenster() -> None:
    sec = Mock(provider_code="123", fact_count=1, delivery_id=uuid4())
    assert sec_delivery(sec, "123") == sec.delivery_id
    assert sec_delivery(sec, "456") is None
    end = date(2025, 12, 31)
    old = Mock(report=_filing(date(2024, 12, 31)), outcome="published")
    current = Mock(report=_filing(end), outcome="published", period_from=end, period_to=end)
    assert selected_reports([old, current], end) == (current,)


def test_selectie_telt_vijf_jaarverslagen_ook_over_de_jaargrens() -> None:
    years = [_filing(date(year, 12, 31)) for year in range(2021, 2025)]
    years.append(_filing(date(2026, 1, 1)))
    reports = [
        _filing(date(2020, 12, 31)),
        *years,
        _filing(date(2025, 12, 31)),  # oudere deponering voor het boekjaar van 1 januari
        _filing(date(2025, 9, 30)),
        _filing(date(2026, 3, 31)),
    ]

    assert select_reports(reports, date(2026, 12, 8), date(2025, 12, 31)) == years


@pytest.mark.parametrize("with_fundamentals", [True, False])
def test_eerder_geimporteerd_kwartaal_telt_niet_in_de_actuele_selectie(
    with_fundamentals: bool,
) -> None:
    annual, quarter = _filing(date(2025, 12, 31)), _filing(date(2026, 3, 31))
    listing = uuid4()
    eodhd = uuid4() if with_fundamentals else None
    annual_fact = _flow(date(2025, 1, 1), annual.period_end, annual.source_id)
    if with_fundamentals:
        annual_fact = replace(annual_fact, concept="balanstotaal", period_start=None)
    quarter_fact = replace(
        _flow(date(2026, 1, 1), quarter.period_end, quarter.source_id), period_kind="kwartaal"
    )
    store = Mock()
    now = datetime.now(UTC)
    record = Mock(delivery_id=uuid4(), outcome="published", fetched_at=now)
    store.financial_candidates.side_effect = lambda _, dataset: (
        ((record, now),) if dataset == "fundamentals" else ()
    )
    store.delivery_extract.return_value = delivery_extract(
        "fundamentals", _fundamentals("2025-12-31"), None
    )
    store.report_imports.return_value = [
        Mock(
            report=report,
            outcome="published",
            period_from=annual.period_end,
            period_to=quarter.period_end,
            delivery_id=uuid4(),
            normalization_version=None,
        )
        for report in (annual, quarter)
    ]
    facts = {
        record.delivery_id: NormalizedFacts(financials=(flow,))
        for record, flow in zip(
            store.report_imports.return_value, (annual_fact, quarter_fact), strict=True
        )
    }
    store.facts.side_effect = lambda delivery_id, _: facts[delivery_id]
    store.import_pogingen.return_value = tuple(
        ImportPoging(
            listing,
            "esef",
            report.source_id,
            "esef",
            report.registered_at,
            report.registered_at,
            report.period_end,
            "published",
            None,
        )
        for report in (annual, quarter)
    )
    evidence = Evidence(store, Mock())

    assert evidence.report_year_end(SourceListings(listing, eodhd)) == annual.period_end
    content = evidence.reports(listing, "esef", eodhd_listing_id=eodhd)
    attempts = evidence.import_pogingen((listing,), eodhd_listing_id=eodhd)

    assert [record.report for record in content.imports] == [annual]
    assert content.financials == (annual_fact,)
    assert [attempt.period_to for attempt in attempts] == [annual.period_end]
