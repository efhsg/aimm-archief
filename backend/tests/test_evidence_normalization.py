"""Normalisatie en EODHD-adapter zonder database: stille rekenfouten en sleutellekken."""

import json
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.api import provider_request
from aimm.evidence.contracts import Dataset, InvalidDeliveryError
from aimm.evidence.normalization import normalize


def test_prices_are_parsed_as_exact_decimals_and_empty_stays_empty() -> None:
    payload = (
        '[{"date":"2024-01-03","open":10.1,"high":"10.20","low":null,'
        '"close":58.784000000000006,"adjusted_close":19.2959,"volume":2564000000},'
        '{"date":"2024-01-02","open":"","close":"7","adjusted_close":0.1,"volume":0}]'
    )

    prices = normalize("eod", payload, "EUR").prices

    assert [p.trade_date.isoformat() for p in prices] == ["2024-01-02", "2024-01-03"]
    later = prices[1]
    assert later.close == Decimal("58.784000000000006")  # via float: 58.784000000000006 of ruis
    assert later.adjusted_close == Decimal("19.2959")
    assert later.high == Decimal("10.20")
    assert later.volume == Decimal(2564000000)
    assert later.low is None
    assert prices[0].open is None
    assert prices[0].adjusted_close == Decimal("0.1")  # float(0.1) is niet exact 0.1
    assert {p.currency for p in prices} == {"EUR"}


def test_dividend_uses_unadjusted_value_and_listing_currency_only_when_missing() -> None:
    payload = (
        '[{"date":"2016-07-18","value":1.21411,"unadjustedValue":1.14269,"currency":"USD",'
        '"period":"Special","declarationDate":null,"recordDate":null,"paymentDate":"2016-07-21"},'
        '{"date":"2017-04-18","value":0.57,"unadjustedValue":null,"currency":null}]'
    )

    special, final = normalize("div", payload, "EUR").capital_actions

    assert special.amount == Decimal("1.14269")
    assert special.currency == "USD"
    assert special.dividend_period == "Special"
    assert special.payment_date is not None
    assert special.record_date is None
    assert final.amount is None  # leeg blijft leeg, geen nul
    assert final.currency == "EUR"


def test_split_ratio_is_decimal_numerator_and_denominator() -> None:
    (split,) = normalize(
        "splits", '[{"date":"2016-07-18","split":"16.000000/17.000000"}]', "EUR"
    ).capital_actions
    assert (split.numerator, split.denominator) == (Decimal(16), Decimal(17))
    assert normalize("splits", "[]", "EUR").count == 0


def test_empty_dividend_list_is_no_dividend() -> None:
    assert normalize("div", "[]", "EUR").count == 0
    with pytest.raises(InvalidDeliveryError, match="JSON-lijst"):
        normalize("div", "{}", "EUR")


@pytest.mark.parametrize(
    ("dataset", "payload", "message"),
    [("eod", '[{"date":"2024-01-02","close":NaN}]', "getal"), ("fundamentals", "[]", "General")],
)
def test_invalid_delivery_is_refused_with_location(
    dataset: Dataset, payload: str, message: str
) -> None:
    with pytest.raises(InvalidDeliveryError, match=message):
        normalize(dataset, payload, "EUR")


# De mapping uit de spec (F2.7-normalisatie §2): begrip, sectie onder Financials en veld.
MAPPING = (
    ("netto_omzet", "Income_Statement", "totalRevenue"),
    ("brutomarge", "Income_Statement", "grossProfit"),
    ("bedrijfsresultaat_ifrs", "Income_Statement", "operatingIncome"),
    ("afschrijvingen_amortisatie", "Income_Statement", "depreciationAndAmortization"),
    ("rentelasten_totaal", "Income_Statement", "interestExpense"),
    ("rentebaten", "Income_Statement", "interestIncome"),
    ("belastinglast", "Income_Statement", "incomeTaxExpense"),
    ("nettowinst_gewone_aandeelhouders", "Income_Statement", "netIncome"),
    ("resultaat_beeindigde_activiteiten", "Income_Statement", "discontinuedOperations"),
    ("aandelengebaseerde_beloning", "Cash_Flow", "stockBasedCompensation"),
    ("operationele_kasstroom", "Cash_Flow", "totalCashFromOperatingActivities"),
    ("capex_totaal", "Cash_Flow", "capitalExpenditures"),
    ("mutatie_werkkapitaal", "Cash_Flow", "changeInWorkingCapital"),
    ("betaald_dividend", "Cash_Flow", "dividendsPaid"),
    ("inkoop_eigen_aandelen", "Cash_Flow", "salePurchaseOfStock"),
    ("liquide_middelen", "Balance_Sheet", "cash"),
    ("kortlopende_beleggingen", "Balance_Sheet", "shortTermInvestments"),
    ("leaseverplichtingen", "Balance_Sheet", "capitalLeaseObligations"),
    ("bruto_schuld_totaal", "Balance_Sheet", "shortLongTermDebtTotal"),
    ("voorraden", "Balance_Sheet", "inventory"),
    ("handelsvorderingen", "Balance_Sheet", "netReceivables"),
    ("schulden_aan_leveranciers", "Balance_Sheet", "accountsPayable"),
    ("eigen_vermogen", "Balance_Sheet", "totalStockholderEquity"),
)
# Velden die bewust geen waarneming geven (onbruikbaar of niet de gerapporteerde waarde).
UNMAPPED = {
    "Income_Statement": ("ebit", "taxProvision", "incomeBeforeTax", "minorityInterest"),
    "Cash_Flow": ("freeCashFlow", "depreciation", "netBorrowings"),
    "Balance_Sheet": ("shortTermDebt", "cashAndEquivalents"),
}


def fundamentals_payload(years: list[str], quarters: list[str]) -> dict[str, Any]:
    """Synthetische `fundamentals`: elk gemapt en een paar ongemapte velden "1000.00";
    `salePurchaseOfStock` als saldo "-1000.00". Geen echte leveringsdata."""

    def rows(keys: list[str], section: str) -> dict[str, object]:
        fields = [f for _, s, f in MAPPING if s == section] + list(UNMAPPED[section])
        return {
            key: {"date": key, "currency_symbol": "EUR"}
            | {f: "-1000.00" if f == "salePurchaseOfStock" else "1000.00" for f in fields}
            for key in keys
        }

    def shares(keys: list[str]) -> dict[str, object]:
        return {
            str(i): {"date": key[:4], "dateFormatted": key, "shares": 881000000}
            for i, key in enumerate(keys)
        }

    return {
        "General": {"Code": "VRZN", "CurrencyCode": "EUR"},
        "Highlights": {"EBITDA": 1},
        "Financials": {
            section: {
                "currency_symbol": "EUR",
                "yearly": rows(years, section),
                "quarterly": rows(quarters, section),
            }
            for section in UNMAPPED
        },
        "outstandingShares": {"annual": shares(years), "quarterly": shares(quarters)},
    }


def test_normalisatie_fundamentals_geeft_per_gemapt_veld_een_waarneming() -> None:
    payload = fundamentals_payload(["2025-12-31"], ["2025-09-30"])

    financials = normalize("fundamentals", json.dumps(payload), "USD").financials

    expected = {
        (concept, kind, key, f"Financials.{section}.{name}.{key}.{field}")
        for concept, section, field in MAPPING
        for name, kind, key in (
            ("yearly", "boekjaar", "2025-12-31"),
            ("quarterly", "kwartaal", "2025-09-30"),
        )
    } | {
        ("aandelen_uitstaand", "boekjaar", "2025-12-31", "outstandingShares.annual.0.shares"),
        ("aandelen_uitstaand", "kwartaal", "2025-09-30", "outstandingShares.quarterly.0.shares"),
    }
    found = [
        (f.concept, f.period_kind, f.provider_key.isoformat(), f.source_path) for f in financials
    ]
    assert sorted(found) == sorted(expected)  # geen ebit, taxProvision, incomeBeforeTax, …
    money = [f for f in financials if f.concept != "aandelen_uitstaand"]
    assert {(f.unit, f.currency) for f in money} == {("bedrag", "EUR")}  # niet de notering
    shares = [f for f in financials if f.concept == "aandelen_uitstaand"]
    assert {(f.unit, f.currency, f.value) for f in shares} == {("aantal", None, Decimal(881000000))}


def test_fundamentals_gebruikt_rijvaluta_en_slaat_een_rij_zonder_valuta_over() -> None:
    payload = {
        "General": {},
        "Financials": {
            "Income_Statement": {
                "currency_symbol": "USD",
                "yearly": {
                    "2022-06-30": {"totalRevenue": "250", "currency_symbol": "GBP"},
                    "2023-06-30": {"totalRevenue": "251"},
                },
            },
        },
    }

    (revenue,) = normalize("fundamentals", json.dumps(payload), "USD").financials

    assert (revenue.concept, revenue.provider_key, revenue.currency, revenue.value) == (
        "netto_omzet", date(2022, 6, 30), "GBP", Decimal(250),
    )  # fmt: skip


def test_normalisatie_fundamentals_teken_decimalen_nul_en_leeg() -> None:
    payload = fundamentals_payload(["2025-12-31"], [])
    payload["Financials"]["Cash_Flow"]["yearly"]["2025-12-31"] |= {
        "salePurchaseOfStock": "-100.00",
        "capitalExpenditures": "2564",
        "dividendsPaid": None,
        "stockBasedCompensation": "0.00",
        "changeInWorkingCapital": "",
    }

    found = {
        f.concept: f.value
        for f in normalize("fundamentals", json.dumps(payload), "EUR").financials
        if f.period_kind == "boekjaar" and f.source_path.startswith("Financials.Cash_Flow")
    }

    assert found["inkoop_eigen_aandelen"] == Decimal("100.00")  # netto inkoop, positief
    assert found["capex_totaal"] == Decimal(2564)
    assert found["aandelengebaseerde_beloning"] == Decimal(0)
    assert "betaald_dividend" not in found  # null: onbekend, geen nul
    assert "mutatie_werkkapitaal" not in found


def test_eodhd_client_sends_key_only_in_the_url_and_hides_it_in_the_answer() -> None:
    key = "geheime-sleutel-123"
    urls: list[str] = []

    def transport(url: str) -> tuple[int, bytes]:
        urls.append(url)
        return 401, f'{{"error":"onbekende sleutel {key}"}}'.encode()

    request = provider_request("div", "AD.AS", date(2026, 11, 3))
    response = EodhdClient(key, "https://eodhd.test/api/", transport).fetch(request)

    assert urls == [
        "https://eodhd.test/api/div/AD.AS?from=2016-01-01&fmt=json&api_token=geheime-sleutel-123"
    ]
    assert "api_token" not in request.parameters
    assert response.request_count == 1
    assert response.http_status == 401
    assert response.body is not None
    assert key.encode() not in response.body


def test_eodhd_client_network_error_does_not_echo_the_url() -> None:
    def transport(url: str) -> tuple[int, bytes]:
        raise OSError(f"kan {url} niet bereiken")

    request = provider_request("splits", "AD.AS", date(2026, 11, 3))
    response = EodhdClient("geheim", "https://eodhd.test/api", transport).fetch(request)

    assert response.body is None
    assert response.error is not None
    assert "eodhd.test" not in response.error


@pytest.mark.parametrize(
    ("total", "long_term", "short", "expected"),
    [(100, 80, 20, 107), (107, 80, 20, 107), (100, 80, None, 100), (0, 0, 0, 0)],
)
def test_lease_alleen_bij_aantoonbaar_exclusief_schuldtotaal(
    total: int, long_term: int, short: int | None, expected: int
) -> None:
    payload = fundamentals_payload([], ["2026-09-30"])
    row = payload["Financials"]["Balance_Sheet"]["quarterly"]["2026-09-30"]
    row.update(
        shortLongTermDebtTotal=total,
        longTermDebt=long_term,
        shortLongTermDebt=short,
        capitalLeaseObligations=7,
    )
    facts = normalize("fundamentals", json.dumps(payload), "EUR").financials
    (debt,) = (f for f in facts if f.concept == "bruto_schuld_totaal")
    assert debt.value == expected
    assert ("capitalLeaseObligations 7" in debt.source_path) == (expected != total)
