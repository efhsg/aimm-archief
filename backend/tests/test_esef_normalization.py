"""Normalisatie van een ESEF-rapportage (xBRL-JSON) met synthetische feiten; geen echte filing.

Risico's: een verkeerde periode of valuta, een dimensionaal of vreemd feit dat meetelt, een
halfjaar als boekjaar, een stil gekozen waarde bij strijdige feiten, en een afgeleide of
standaardwaarde voor een ontbrekend begrip.
"""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest

from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import InvalidDeliveryError, ReportReference
from aimm.evidence.normalization import normalize

IFRS = "https://xbrl.ifrs.org/taxonomy/2024-03-27/ifrs-full"
NAMESPACES = {
    "ifrs-full": IFRS,
    "iso4217": "http://www.xbrl.org/2003/iso4217",
    "scheme": "http://standards.iso.org/iso/17442",
    "vrzn": "http://vrzn.example/2025",
}
LEI = "724500VRZN00000000X1"
YEAR = "2024-12-30T00:00:00/2025-12-29T00:00:00"
END = "2025-12-29T00:00:00"

# Eén feit per concept uit de tabel: (begrip, concept, soort).
SINGLE = [
    ("netto_omzet", "Revenue", "stroom"),
    ("brutomarge", "GrossProfit", "stroom"),
    ("bedrijfsresultaat_ifrs", "ProfitLossFromOperatingActivities", "stroom"),
    ("aandelengebaseerde_beloning", "AdjustmentsForSharebasedPayments", "stroom"),
    ("rentebaten", "RevenueFromInterest", "stroom"),
    ("resultaat_voor_belasting", "ProfitLossBeforeTax", "stroom"),
    ("belastinglast", "IncomeTaxExpenseContinuingOperations", "stroom"),
    ("nettowinst_gewone_aandeelhouders", "ProfitLossAttributableToOwnersOfParent", "stroom"),
    ("resultaat_beeindigde_activiteiten", "ProfitLossFromDiscontinuedOperations", "stroom"),
    ("operationele_kasstroom", "CashFlowsFromUsedInOperatingActivities", "stroom"),
    (
        "capex_totaal",
        "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
        "stroom",
    ),
    ("leasebetalingen", "PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities", "stroom"),
    ("betaald_dividend", "DividendsPaidClassifiedAsFinancingActivities", "stroom"),
    ("opname_schuld", "ProceedsFromBorrowingsClassifiedAsFinancingActivities", "stroom"),
    ("aflossing_schuld", "RepaymentsOfBorrowingsClassifiedAsFinancingActivities", "stroom"),
    (
        "liquide_middelen",
        "CashAndCashEquivalentsIfDifferentFromStatementOfFinancialPosition",
        "stand",
    ),
    ("kortlopende_beleggingen", "OtherCurrentFinancialAssets", "stand"),
    ("voorraden", "Inventories", "stand"),
    ("handelsvorderingen", "TradeAndOtherCurrentReceivables", "stand"),
    ("schulden_aan_leveranciers", "TradeAndOtherCurrentPayables", "stand"),
    ("eigen_vermogen", "EquityAttributableToOwnersOfParent", "stand"),
]


def fact(
    concept: str,
    value: str | None,
    period: str = YEAR,
    unit: str | None = "iso4217:EUR",
    **extra: str,
) -> dict[str, Any]:
    """Een numeriek feit in de vorm van xBRL-JSON; `concept` zonder voorvoegsel is IFRS."""
    dimensions = {
        "concept": concept if ":" in concept else f"ifrs-full:{concept}",
        "entity": f"scheme:{LEI}",
        "period": period,
        **extra,
    }
    if unit is not None:
        dimensions["unit"] = unit
    return {"value": value, "decimals": -6, "dimensions": dimensions}


def xbrl(*facts: dict[str, Any], namespaces: dict[str, str] = NAMESPACES) -> str:
    return json.dumps(
        {
            "documentInfo": {
                "documentType": "https://xbrl.org/2021/xbrl-json",
                "namespaces": namespaces,
            },
            "facts": {f"f-{n}": item for n, item in enumerate(facts, 1)},
        }
    )


def full_report() -> list[dict[str, Any]]:
    """Elk concept uit de tabel met een eigen waarde (n miljoen), plus beide rentedelen."""
    facts = [
        fact(concept, f"{n}000000.0", YEAR if kind == "stroom" else END)
        for n, (_, concept, kind) in enumerate(SINGLE, 1)
    ]
    facts += [
        fact("InterestExpense", "300000000"),
        fact("InterestExpenseOnLeaseLiabilities", "465"),
    ]
    return facts


def esef(*facts: dict[str, Any], currency: str = "EUR") -> dict[str, Any]:
    """Waarnemingen per begrip: (periode-begin, periode-einde, waarde, valuta, bronpad)."""
    found = normalize("esef", xbrl(*facts), currency).financials
    assert len({o.concept for o in found}) == len(found), "één waarneming per begrip"
    return {
        o.concept: (o.period_start, o.provider_key, o.value, o.currency, o.source_path)
        for o in found
    }


def test_elk_concept_uit_de_tabel_geeft_een_waarneming_met_inclusieve_periode() -> None:
    found = normalize("esef", xbrl(*full_report()), "EUR").financials

    assert len(found) == 23
    assert {o.period_kind for o in found} == {"boekjaar"}
    assert {(o.unit, o.currency, o.report_id) for o in found} == {("bedrag", "EUR", None)}
    by_concept = {o.concept: o for o in found}
    for n, (concept, tag, kind) in enumerate(SINGLE, 1):
        observation = by_concept[concept]
        assert observation.value == Decimal(f"{n}000000.0")
        assert observation.provider_key == date(2025, 12, 28)
        assert observation.period_start == (date(2024, 12, 30) if kind == "stroom" else None)
        assert observation.source_path == f"ifrs-full:{tag} {YEAR if kind == 'stroom' else END}"
    interest = by_concept["rentelasten_totaal"]
    assert interest.value == Decimal(300000465)
    assert interest.source_path == (
        f"ifrs-full:InterestExpense {YEAR} + ifrs-full:InterestExpenseOnLeaseLiabilities {YEAR}"
    )
    # De leaserente telt ook los, uit hetzelfde feit.
    lease_interest = by_concept["leaserente"]
    assert lease_interest.value == Decimal(465)
    assert lease_interest.source_path == f"ifrs-full:InterestExpenseOnLeaseLiabilities {YEAR}"


def test_dimensie_niet_gemapt_concept_nil_en_aandeleninkoop_geven_geen_waarneming() -> None:
    found = esef(
        fact("Revenue", "100", **{"ifrs-full:SegmentsAxis": "vrzn:EuropeMember"}),
        fact("CostOfSales", "60"),
        fact("Inventories", None, END),
        fact("PaymentsToAcquireOrRedeemEntitysShares", "40"),
        # De netto mutatie van kortlopende schuld is geen opname of aflossing.
        fact("CashFlowsFromUsedInIncreaseDecreaseInCurrentBorrowings", "-1278000000"),
    )

    assert found == {}


def test_alleen_een_expliciete_nul_geeft_een_nulwaarneming() -> None:
    found = esef(
        fact("ProfitLossFromDiscontinuedOperations", "0"),
        fact("InterestExpenseOnLeaseLiabilities", None),
    )

    assert found == {
        "resultaat_beeindigde_activiteiten": (
            date(2024, 12, 30),
            date(2025, 12, 28),
            Decimal(0),
            "EUR",
            f"ifrs-full:ProfitLossFromDiscontinuedOperations {YEAR}",
        )
    }


def test_som_alleen_compleet_en_kas_valt_alleen_terug_als_kas_zonder_blokkade_ontbreekt() -> None:
    cash = "CashAndCashEquivalents"
    restricted = "CashAndCashEquivalentsIfDifferentFromStatementOfFinancialPosition"
    without_lease_interest = esef(fact("InterestExpense", "300"), fact(cash, "50", END))
    both = esef(fact(cash, "50", END), fact(restricted, "45", END))
    restricted_nil = esef(fact(cash, "50", END), fact(restricted, None, END))

    assert set(without_lease_interest) == {"liquide_middelen"}
    assert without_lease_interest["liquide_middelen"][2] == Decimal(50)
    assert both["liquide_middelen"][2] == Decimal(45)
    # Een aanwezig nil-feit ontbreekt niet: geen terugval op de kas.
    assert restricted_nil == {}


P2024 = "2024-01-01T00:00:00/2024-12-30T00:00:00"
_OPERATIONS = "CashFlowsFromUsedInOperations"
_BEFORE_WC = "CashFlowsFromUsedInOperationsBeforeChangesInWorkingCapital"


def test_mutatie_werkkapitaal_is_het_verschil_alleen_met_beide_concepten() -> None:
    # Ahold 2025 en 2024 (decimals -6). `only_one` heeft per periode maar één concept.
    both = normalize(
        "esef",
        xbrl(
            fact(_OPERATIONS, "7488000000"),
            fact(_BEFORE_WC, "7325000000"),
            fact(_OPERATIONS, "6693000000", P2024),
            fact(_BEFORE_WC, "6703000000", P2024),
        ),
        "EUR",
    ).financials
    only_one = esef(fact(_OPERATIONS, "6693000000", P2024), fact(_BEFORE_WC, "7325000000"))
    other_currency = esef(
        fact(_OPERATIONS, "7488000000"), fact(_BEFORE_WC, "7325000000", unit="iso4217:USD")
    )

    assert {(o.provider_key, o.value) for o in both} == {
        (date(2025, 12, 28), Decimal(163000000)),
        (date(2024, 12, 29), Decimal(-10000000)),
    }
    assert {o.concept for o in both} == {"mutatie_werkkapitaal"}
    assert next(o for o in both if o.value > 0).source_path == (
        f"ifrs-full:{_OPERATIONS} {YEAR} - ifrs-full:{_BEFORE_WC} {YEAR}"
    )
    assert only_one == {}
    assert other_currency == {}


def test_herhaald_feit_telt_een_keer_en_valuta_komt_alleen_uit_het_feit() -> None:
    found = esef(
        fact("Revenue", "92352000000.0"),
        fact("Revenue", "92352000000.0"),
        fact("Revenue", "92352000000.0"),
        currency="USD",
    )

    assert found == {
        "netto_omzet": (
            date(2024, 12, 30),
            date(2025, 12, 28),
            Decimal("92352000000.0"),
            "EUR",
            f"ifrs-full:Revenue {YEAR}",
        )
    }


def test_ander_voorvoegsel_telt_maar_gelijknamig_concept_uit_andere_namespace_niet() -> None:
    renamed = {**NAMESPACES, "ifrs": IFRS}
    del renamed["ifrs-full"]

    other_prefix = normalize("esef", xbrl(fact("ifrs:Revenue", "100"), namespaces=renamed), "EUR")
    extension = normalize(
        "esef",
        xbrl(
            fact("ifrs-full:Revenue", "100"),
            namespaces={**NAMESPACES, "ifrs-full": "http://vrzn.example/2025"},
        ),
        "EUR",
    )

    assert [(o.concept, o.value) for o in other_prefix.financials] == [
        ("netto_omzet", Decimal(100))
    ]
    assert extension.financials == ()


def test_alleen_een_jaarduur_telt_ook_van_53_weken() -> None:
    found = normalize(
        "esef",
        xbrl(
            fact("Revenue", "100"),
            fact("Revenue", "48", "2025-06-30T00:00:00/2025-12-29T00:00:00"),
            fact("GrossProfit", "30", "2024-01-01T00:00:00/2025-01-01T00:00:00"),  # 53 weken
            fact("GrossProfit", "28", "2023-01-01T00:00:00/2024-01-01T00:00:00"),  # kalenderjaar
        ),
        "EUR",
    ).financials

    assert sorted((o.concept, o.period_start, o.provider_key, o.value) for o in found) == [
        ("brutomarge", date(2023, 1, 1), date(2023, 12, 31), Decimal(28)),
        ("brutomarge", date(2024, 1, 1), date(2024, 12, 31), Decimal(30)),
        ("netto_omzet", date(2024, 12, 30), date(2025, 12, 28), Decimal(100)),
    ]


@pytest.mark.parametrize(
    ("facts", "where"),
    [
        ([fact("Revenue", "100"), fact("Revenue", "101")], r"facts\.f-2\b.*waarden"),
        (
            [
                fact("Revenue", "100"),
                fact("Revenue", "99", "2024-12-29T00:00:00/2025-12-29T00:00:00"),
            ],
            r"facts\.f-2\b.*jaarduren",
        ),
        (
            [fact("Revenue", "100", "2025-12-29T00:00:00/2024-12-30T00:00:00")],
            r"facts\.f-1\.dimensions\.period",
        ),
        ([fact("Revenue", "veel")], r"facts\.f-1\.value"),
        ([fact("Revenue", "100", unit=None)], r"facts\.f-1\.dimensions\.unit"),
        ([fact("Revenue", "100", unit="iso4217:XYZ")], r"facts\.f-1\.dimensions\.unit"),
        ([fact("Revenue", "100", unit="vrzn:EUR")], r"facts\.f-1\.dimensions\.unit"),
    ],
)
def test_ongeldige_levering_noemt_de_vindplaats(facts: list[dict[str, Any]], where: str) -> None:
    with pytest.raises(InvalidDeliveryError, match=where):
        normalize("esef", xbrl(*facts), "EUR")


def test_ruwe_levering_bewaart_gemapt_geldbedrag_zonder_eenheid_en_blijft_ongeldig() -> None:
    """De adapter laat tekstblokken weg, maar geen gemapt concept zonder eenheid: dat zou een
    ongeldige levering stil geldig maken."""
    document = xbrl(fact("Revenue", "100", unit=None), fact("GrossProfit", "40"))
    reference = ReportReference(
        "1", date(2025, 12, 28), datetime(2026, 3, 1, tzinfo=UTC), "x", "http://test/f.json"
    )
    delivery = EsefSource(lambda _: (200, document.encode())).fetch_report(reference)

    assert len(json.loads(delivery.payload)["facts"]) == 2
    with pytest.raises(InvalidDeliveryError, match=r"facts\.f-1\.dimensions\.unit"):
        normalize("esef", delivery.payload, "EUR")
