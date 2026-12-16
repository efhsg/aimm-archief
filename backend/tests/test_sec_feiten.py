"""10-K-selectie en bewijs voor afwezige posten uit een ingekorte Company Facts-levering."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aimm.analytics.analyse import snapshot_invoer
from aimm.analytics.rapportinvoer import kasbasis
from aimm.evidence.contracts import (
    DeliveryExtract,
    FinancialObservation,
    FiscalPeriod,
    NormalizedFacts,
    SourceListings,
    SourceValue,
)
from aimm.normalization.api import (
    FiscalSources,
    SelectionDocuments,
    SelectionInputs,
    normalize,
    quote_currency,
    sec_extract,
)
from aimm.normalization.completeness import confirm
from aimm.normalization.mapping import sec_contract_signal, sec_filings, sec_financials

PRETAX = (
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterest"
    "AndIncomeLossFromEquityMethodInvestments"
)
PRETAX_ALT = (
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"
)
ACCESSION = "0000798354-26-000009"
PREVIOUS_ACCESSION = "0000798354-25-000010"
LEASE_SCHEDULE = "FinanceLeaseLiabilityPaymentsDueNextTwelveMonths"
VIE_MINORITY = "NoncontrollingInterestInVariableInterestEntity"
YEAR = FiscalPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31), "EODHD: 2025-12-31")


def fact(value: int, **overrides: object) -> dict[str, object]:
    return {
        "end": "2025-12-31",
        "accn": ACCESSION,
        "form": "10-K",
        "filed": "2026-02-17",
        "val": value,
    } | overrides


def previous_fact(value: int, **overrides: object) -> dict[str, object]:
    return fact(value, end="2024-12-31", accn=PREVIOUS_ACCESSION, filed="2025-02-20") | overrides


def companyfacts(**tags: list[dict[str, object]]) -> str:
    return json.dumps(
        {"facts": {"us-gaap": {tag: {"units": {"USD": rows}} for tag, rows in tags.items()}}}
    )


@pytest.mark.parametrize("tijdig,lease_eerst", [(False, True), (False, False), (True, True)])
def test_leaseaflossing_vereist_eenduidige_indieningsdag(tijdig: bool, lease_eerst: bool) -> None:
    assets = {"Assets": [fact(100, filed="2026-02-16")]}
    lease = {
        "FinanceLeasePrincipalPayments": [
            fact(5, start="2025-01-01", filed="2026-02-16" if tijdig else "2026-02-28")
        ]
    }
    tags = lease | assets if lease_eerst else assets | lease
    fiscal = FiscalSources(
        None,
        None,
        NormalizedFacts(),
        DeliveryExtract(year_currencies={YEAR.end: "USD"}),
        {},
        uuid4(),
        sec_extract(companyfacts(**tags)),
    )
    prices = normalize("eod", '[{"date":"2026-02-27","close":50}]', "USD")
    day = date(2026, 3, 1)
    basis = fiscal.selection_basis(day, (), {}, (), lambda *_: prices)
    listing = uuid4()
    inputs = SelectionInputs(
        company_id=uuid4(),
        now=datetime(2026, 3, 1, tzinfo=UTC),
        basis=basis,
        currency=quote_currency(SourceListings(None, listing, "USD"), basis.state.calculation),
        closes=((uuid4(), prices.prices[0], 1),),
        shares=(),
        market=(),
        fiscal=fiscal,
        document_dates={},
        reports=(),
        obligations={},
        listing_id=listing,
        security_id=None,
        facts=lambda *_: prices,
        load_documents=lambda *_: SelectionDocuments({}, {}, lambda _: ()),
    )
    snapshot = inputs.select(uuid4()).freeze()
    (source,) = next(v.sources for v in snapshot.values if v.concept == "leasebetalingen")
    assert source.value == 5 and source.lease_outside_cfo is True
    assert source.available_on == (date(2026, 2, 16) if tijdig else None)
    assert ("2025" in kasbasis(snapshot_invoer(snapshot))) == tijdig


def test_nieuwste_10k_en_eerste_passende_tag_tellen() -> None:
    payload = companyfacts(**{
        PRETAX: [
            fact(1, start="2025-01-01", filed="2026-01-01", accn="ouder"),
            fact(2, start="2025-01-01", filed="2026-03-01", accn="amendement", form="10-K/A"),
            fact(3, start="2025-01-09", end="2026-01-08", filed="2026-04-01", accn="buiten marge"),
            fact(4, start="2025-10-01", filed="2026-05-01", accn="kwartaal"),
            fact(5, start="2025-01-01", filed="2026-06-01", accn="segment",
                 dimensions={"regio": "VS"}),
            fact(4_264_000_000, start="2025-01-04", end="2026-01-03"),
        ],
        PRETAX_ALT: [fact(6, start="2025-01-01")],
    })  # fmt: skip

    values = {
        row.concept: row for row in sec_financials(sec_filings(payload), YEAR, YEAR.end, "USD")
    }

    pretax = values["resultaat_voor_belasting"]
    assert pretax.value == Decimal(4_264_000_000)
    assert (pretax.period_start, pretax.provider_key) == (YEAR.start, YEAR.end)
    assert pretax.report_id == ACCESSION and PRETAX in pretax.source_path
    assert values["betaalde_rente_buiten_cfo"].value == 0


_SEC_ZEROS = {
    "voorraden": 0,
    "leasebetalingen": 0,
    "bruto_schuld_totaal": 0,  # geen lening- of leasetag: nul met melding
}
_CLOSED_BALANCE = {
    "LiabilitiesAndStockholdersEquity": [fact(100)],
    "Liabilities": [fact(40)],
    "StockholdersEquity": [fact(60)],
}


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ({"ShortTermInvestments": [fact(0)]},
         _SEC_ZEROS | {"kortlopende_beleggingen": 0, "minderheidsbelangen": 0}),
        ({}, _SEC_ZEROS | {"minderheidsbelangen": 0}),
        ({"InventoryNet": [fact(15)], "MarketableSecuritiesCurrent": [fact(7)],
          "MinorityInterest": [fact(17)],
          "FinanceLeasePrincipalPayments": [fact(5, start="2025-01-01")]},
         {"voorraden": 15, "kortlopende_beleggingen": 7, "minderheidsbelangen": 17,
          "leasebetalingen": 5, "leaseaflossingen": 5}),
        ({"InventoryFinishedGoods": [fact(15)], "OtherSecuritiesCurrent": [fact(7)],
          "NoncontrollingInterestInEquity": [fact(17)], "FinanceLeaseLiability": [fact(5)]},
         {"bruto_schuld_totaal": 5}),
        (_CLOSED_BALANCE | {VIE_MINORITY: [fact(34)]}, _SEC_ZEROS | {"minderheidsbelangen": 34}),
        (_CLOSED_BALANCE | {VIE_MINORITY: [fact(34)],
          "Liabilities": [fact(40, end="2025-12-30"),
                          fact(40, accn="andere-10-K", filed="2026-02-16")]},
         _SEC_ZEROS),
        (_CLOSED_BALANCE | {VIE_MINORITY: [fact(34)], "Liabilities": [fact(39)]}, _SEC_ZEROS),
        (_CLOSED_BALANCE | {VIE_MINORITY: [fact(34)], "MinorityInterest": [fact(17)]},
         _SEC_ZEROS | {"minderheidsbelangen": 17}),
    ],
)  # fmt: skip
def test_ongemapt_bewijs_van_aanwezigheid_blokkeert_een_nul(
    tags: dict[str, list[dict[str, object]]],
    expected: dict[str, int],
) -> None:
    payload = companyfacts(Assets=[fact(100), fact(10, end="2024-12-31")], **tags)
    rows = sec_financials(sec_filings(payload), YEAR, YEAR.end, "USD")

    assert {row.concept: row.value for row in rows} == expected | {"betaalde_rente_buiten_cfo": 0}
    assert all(f"10-K {ACCESSION}" in row.source_path for row in rows)
    for row in rows:
        if row.concept == "leasebetalingen":
            assert row.lease_outside_cfo is ("FinanceLeasePrincipalPayments" in tags)
    for row in rows:
        if row.concept == "minderheidsbelangen" and row.value:
            tag = "MinorityInterest" if "MinorityInterest" in tags else VIE_MINORITY
            assert row.source_path == f"10-K {ACCESSION} · us-gaap:{tag} · {YEAR.end}"


def test_standen_komen_uit_een_10k_met_de_balans() -> None:
    end = date(2023, 12, 31)
    year = FiscalPeriod("boekjaar", "2023", date(2023, 1, 1), end, "EODHD: 2023-12-31")
    late = {
        PRETAX: [fact(42, start="2023-01-01", end="2023-12-31")],
        "StockholdersEquity": [fact(100), fact(10, end="2023-12-31")],
    }
    payload = companyfacts(
        **late,
        Assets=[previous_fact(100)],
        MinorityInterest=[previous_fact(17, end="2023-12-31")],
    )
    values = {row.concept: row for row in sec_financials(sec_filings(payload), year, end, "USD")}

    minority = values["minderheidsbelangen"]
    assert (minority.value, minority.report_id) == (Decimal(17), PREVIOUS_ACCESSION)
    assert minority.source_path == f"10-K {PREVIOUS_ACCESSION} · us-gaap:MinorityInterest · {end}"
    inventory = values["voorraden"]
    assert inventory.value == 0 and inventory.source_path.startswith(f"10-K {PREVIOUS_ACCESSION} ·")
    assert values["resultaat_voor_belasting"].report_id == ACCESSION

    rows = sec_financials(sec_filings(companyfacts(**late)), year, end, "USD")
    assert "voorraden" not in {row.concept for row in rows}


@pytest.mark.parametrize(
    ("source", "offset", "with_total", "expected"),
    [
        ("EODHD", 3, True, True),
        ("EODHD", 3, False, False),
        ("EODHD", 7, True, True),
        ("EODHD", 8, True, False),
        ("ESEF", 0, True, True),
        ("ESEF", 3, True, False),
    ],
)
def test_aandelenstand_komt_van_de_eigen_balansdatum(
    source: str, offset: int, with_total: bool, expected: bool
) -> None:
    end = date(2024, 1, 28)
    calendar_end = end + timedelta(days=offset)
    year = FiscalPeriod(
        "boekjaar", "2024", date(2023, 1, 30), calendar_end, f"{source}: {calendar_end}"
    )
    later_end = "2025-01-26"
    own_balance = {"end": str(end), "filed": "2024-02-21"}
    later_balance = {"end": later_end, "accn": ACCESSION, "filed": "2025-02-26"}
    own_shares = previous_fact(2_464_000_000, **own_balance)
    if not with_total:
        own_shares["dimensions"] = {"klasse": "A"}
    tag = "CommonStockSharesOutstanding"
    payload = json.loads(
        companyfacts(
            Assets=[
                previous_fact(100, **own_balance),
                fact(120, **later_balance),
            ]
        )
    )
    payload["facts"]["us-gaap"][tag] = {
        "units": {
            "shares": [
                own_shares,
                fact(24_643_000_000, **(later_balance | {"end": str(end)})),
            ]
        }
    }
    values = {
        row.concept: row
        for row in sec_financials(sec_filings(json.dumps(payload)), year, calendar_end, "USD")
    }

    if not expected:
        assert "aandelen_uitstaand" not in values
    else:
        shares = values["aandelen_uitstaand"]
        assert (shares.value, shares.unit, shares.currency) == (
            Decimal(2_464_000_000),
            "aantal",
            None,
        )
        assert (shares.period_start, shares.provider_key, shares.report_id) == (
            None,
            end,
            PREVIOUS_ACCESSION,
        )
        assert shares.source_path == f"10-K {PREVIOUS_ACCESSION} · us-gaap:{tag} · {end}"


def test_geen_10k_geeft_geen_bewezen_nul() -> None:
    payload = companyfacts(Assets=[fact(100, form="20-F"), fact(100, form="10-K/A")])
    assert sec_financials(sec_filings(payload), YEAR, YEAR.end, "USD") == ()


@pytest.mark.parametrize("schedule", [345_000_000, None], ids=["met-plan", "zonder-plan"])
def test_leaseafleiding_gebruikt_alleen_het_plan_uit_de_vorige_10k(schedule: int | None) -> None:
    planned = [
        fact(999, end="2024-12-31"),  # vergelijkend feit uit de 10-K van het doeljaar
        previous_fact(888, end="2024-12-23"),  # buiten de balansdatummarge
        previous_fact(777, start="2024-01-01"),  # geen balansfeit
    ]
    if schedule is not None:
        planned.append(previous_fact(schedule))
    payload = companyfacts(
        Assets=[previous_fact(100)],
        FinanceLeaseLiability=[fact(1_000)],
        FinanceLeasePrincipalPayments=[fact(-1, start="2025-01-01")],
        **{LEASE_SCHEDULE: planned},
    )

    values = sec_financials(sec_filings(payload), YEAR, YEAR.end, "USD")

    leases = {
        row.concept: row for row in values if row.concept in ("leasebetalingen", "leaseaflossingen")
    }
    if schedule is None:
        assert not leases
        return
    assert leases.keys() == {"leasebetalingen", "leaseaflossingen"}
    for row in leases.values():
        assert (row.value, row.currency) == (Decimal(schedule), "USD")
        assert (row.period_start, row.provider_key) == (YEAR.start, YEAR.end)
        assert row.report_id == PREVIOUS_ACCESSION
        assert row.source_path == (
            f"10-K {PREVIOUS_ACCESSION} · us-gaap:{LEASE_SCHEDULE} · "
            "2024-12-31 · toen geplande betalingen"
        )


@pytest.mark.parametrize(
    ("tags", "expected", "signal"),
    [
        ({"ContractWithCustomerLiabilityCurrent": [fact(40)],
          "DeferredRevenueCurrent": [fact(30)]}, 40, True),
        ({"DeferredRevenueCurrent": [fact(30)]}, 30, True),
        ({"ContractWithCustomerLiability": [fact(70)]}, None, True),
        ({}, None, False),
    ],
)  # fmt: skip
def test_contractverplichtingen_eerst_contracttag_en_anders_alleen_een_bronsignaal(
    tags: dict[str, list[dict[str, object]]], expected: int | None, signal: bool
) -> None:
    filings = sec_filings(companyfacts(Assets=[fact(100)], **tags))
    rows = {row.concept: row.value for row in sec_financials(filings, YEAR, YEAR.end, "USD")}

    assert rows.get("contractverplichtingen") == expected
    assert sec_contract_signal(filings, YEAR.end) is signal


@pytest.mark.parametrize("tag", ["InterestIncomeOther", "InterestIncomeOperating"])
def test_rentebaten_uit_de_10k_tellen_naast_afwijkend_eodhd(tag: str) -> None:
    """GOOGL 2025: 10-K-rentebaten 4,337 mrd, EODHD `interestIncome` 28,12 mrd (AF-13)."""
    filings = sec_filings(companyfacts(**{tag: [fact(4_337_000_000, start="2025-01-01")]}))
    sec = [
        SourceValue("sec", "S1", row)
        for row in sec_financials(filings, YEAR, YEAR.end, "USD")
        if row.concept == "rentebaten"
    ]
    eodhd = SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            "rentebaten", "boekjaar", YEAR.end, Decimal(28_120_000_000), "bedrag", "USD",
            "L1 interestIncome", YEAR.start,
        ),
    )  # fmt: skip

    result = confirm((YEAR,), [*sec, eodhd], currency="USD")

    (found,) = [c for c in result.confirmations if c.concept == "rentebaten"]
    if tag == "InterestIncomeOperating":  # geen passende tag: EODHD telt
        assert not sec and found.values == (eodhd,) and found.status == "leidend"
        assert found.notice == "EODHD 28120000000 USD telt zonder document"
        return
    assert found.values[0].source == "sec" and found.status == "conflict"
    assert f"us-gaap:{tag}" in found.values[0].observation.source_path
    assert found.notice == "SEC 4337000000 USD telt; EODHD wijkt af: 28120000000 USD"


@pytest.mark.parametrize("eodhd_bedrag", [15_234_000_000, 15_000_000_000])
def test_betaald_dividend_uit_de_10k_staaft_of_telt_naast_eodhd(eodhd_bedrag: int) -> None:
    """AF-11: de 10-K levert betaald dividend met haar indieningsdatum; een gelijke
    EODHD-waarde bevestigt, een afwijkende is een melding."""
    filings = sec_filings(
        companyfacts(PaymentsOfDividends=[fact(15_234_000_000, start="2025-01-01")])
    )
    sec = [
        SourceValue("sec", "S1", row)
        for row in sec_financials(filings, YEAR, YEAR.end, "USD")
        if row.concept == "betaald_dividend"
    ]
    eodhd = SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            "betaald_dividend", "boekjaar", YEAR.end, Decimal(eodhd_bedrag), "bedrag", "USD",
            "L1 dividendsPaid", YEAR.start,
        ),
    )  # fmt: skip

    result = confirm((YEAR,), [*sec, eodhd], currency="USD")

    (found,) = [c for c in result.confirmations if c.concept == "betaald_dividend"]
    assert found.values[0].source == "sec" and found.values[0].observation.report_id == ACCESSION
    assert found.values[0].observation.value == Decimal(15_234_000_000)
    gelijk = eodhd_bedrag == 15_234_000_000
    assert found.status == ("bevestigd" if gelijk else "conflict")
    assert (found.notice is None) is gelijk
