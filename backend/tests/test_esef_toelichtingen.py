"""Afschrijvingen, minderheidsbelangen en netto inkoop uit een ESEF-filing; synthetisch, met
de getallen van Ahold 2025 (filing 23719).

Risico: een waarde die telt zonder haar eigen voorwaarde, zoals een afleiding met een
ontbrekende tag.
"""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from test_esef_normalization import END, NAMESPACES, YEAR, fact, xbrl

from aimm.evidence.contracts import InvalidDeliveryError
from aimm.normalization.mapping import normalize

PRIOR_END = "2024-12-30T00:00:00"
DA = "afschrijvingen_amortisatie"
Y2025, Y2024 = date(2025, 12, 28), date(2024, 12, 29)


def found(
    concept: str, *facts: dict[str, Any], namespaces: dict[str, str] = NAMESPACES
) -> dict[date, tuple[Decimal, str]]:
    """De waarnemingen van één begrip per einddatum: (waarde, bronpad)."""
    result = normalize("esef", xbrl(*facts, namespaces=namespaces), "EUR").financials
    return {o.provider_key: (o.value, o.source_path) for o in result if o.concept == concept}


def test_som_van_afschrijvingen_alleen_met_beide_delen() -> None:
    depreciation = fact("DepreciationExpense", "3000000000")

    both = found(DA, depreciation, fact("AmortisationExpense", "586000000"))

    assert both == {
        Y2025: (
            Decimal(3586000000),
            f"ifrs-full:DepreciationExpense {YEAR} + ifrs-full:AmortisationExpense {YEAR}",
        )
    }
    assert found(DA, depreciation) == {}


# Ahold: passiva 49.089 = eigen vermogen aandeelhouders 14.195 + lang 18.100 + kort 16.794.
BALANCE = (
    ("EquityAndLiabilities", "49089000000"),
    ("NoncurrentLiabilities", "18100000000"),
    ("CurrentLiabilities", "16794000000"),
    ("EquityAttributableToOwnersOfParent", "14195000000"),
)


def test_minderheidsbelangen_getagd_of_als_restant_van_de_balans() -> None:
    balance = [fact(concept, value, END) for concept, value in BALANCE]
    prior = [
        fact("EquityAndLiabilities", "51842000000", PRIOR_END),
        fact("NoncurrentLiabilities", "18992000000", PRIOR_END),
        fact("CurrentLiabilities", "17396000000", PRIOR_END),
        fact("EquityAttributableToOwnersOfParent", "15454000000", PRIOR_END),
    ]

    derived = found("minderheidsbelangen", *balance, *prior)
    tagged = found("minderheidsbelangen", *balance, fact("NoncontrollingInterests", "5", END))
    incomplete = found("minderheidsbelangen", *balance[:2], *balance[3:])

    assert {key: value for key, (value, _) in derived.items()} == {Y2025: 0, Y2024: 0}
    assert derived[Y2025][1] == " - ".join(f"ifrs-full:{concept} {END}" for concept, _ in BALANCE)
    assert tagged == {Y2025: (Decimal(5), f"ifrs-full:NoncontrollingInterests {END}")}
    assert incomplete == {}


def test_alleen_totaal_eigen_vermogen_geeft_minderheidsbelangen_nul() -> None:
    # ASML tagt op de balansdatum alleen `Equity`; met het deel van de aandeelhouders erbij
    # blijft het restant van de balans de regel (zonder passiva: geen waarde).
    equity = fact("Equity", "19600000000", END)

    alone = found("minderheidsbelangen", equity)
    with_owners = found("minderheidsbelangen", equity, fact(*BALANCE[3], END))

    assert alone == {
        Y2025: (
            Decimal(0),
            f"ifrs-full:Equity {END} zonder ifrs-full:NoncontrollingInterests en "
            "ifrs-full:EquityAttributableToOwnersOfParent",
        )
    }
    assert with_owners == {}


def test_netto_inkoop_is_inkoop_min_getagde_uitgifte() -> None:
    purchase = fact("PaymentsToAcquireOrRedeemEntitysShares", "1008000000")

    alone = found("inkoop_eigen_aandelen", purchase)
    issued = found("inkoop_eigen_aandelen", purchase, fact("ProceedsFromIssuingShares", "8000000"))
    issue_only = found("inkoop_eigen_aandelen", fact("ProceedsFromIssuingShares", "8000000"))
    issue_nil = found("inkoop_eigen_aandelen", purchase, fact("ProceedsFromIssuingShares", None))

    assert alone == {
        Y2025: (Decimal(1008000000), f"ifrs-full:PaymentsToAcquireOrRedeemEntitysShares {YEAR}")
    }
    facts = normalize("esef", xbrl(purchase, fact("ProceedsFromIssuingShares", "8000000")), "EUR")
    assert next(
        f.gross_buyback for f in facts.financials if f.concept == "inkoop_eigen_aandelen"
    ) == Decimal(1008000000)
    assert issued[Y2025] == (
        Decimal(1000000000),
        f"ifrs-full:PaymentsToAcquireOrRedeemEntitysShares {YEAR} - "
        f"ifrs-full:ProceedsFromIssuingShares {YEAR}",
    )
    assert issue_only == {}
    assert issue_nil == {}  # een getagde nil is geen nul


# Netto-omzet zonder accijns (bugfix valuta-als-woord-en-omzet-zonder-accijns): de vormen van
# Heineken 2025 en Diageo 2026, in miljoenen.
REVENUE = fact("Revenue", "34257")
NET = (Decimal(28753), f"vrzn:RevenueLessExciseTaxExpense {YEAR}")


def test_netto_omzet_is_omzet_zonder_accijns() -> None:
    heineken = found("netto_omzet", REVENUE, fact("vrzn:RevenueLessExciseTaxExpense", "28753"))
    diageo = found(
        "netto_omzet",
        fact("Revenue", "27762"),
        fact("vrzn:ExciseDuties", "8119"),
        fact("vrzn:NetSales", "19643"),
    )

    # Het verschil mag ook als IFRS-feit in de filing staan.
    ifrs = found(
        "netto_omzet",
        fact("Revenue", "100"),
        fact("vrzn:ExciseDuties", "20"),
        fact("RevenueFromContractsWithCustomers", "80"),
    )

    assert heineken == {Y2025: NET}
    assert ifrs[Y2025][0] == Decimal(80)
    assert diageo == {
        Y2025: (
            Decimal(19643),
            f"ifrs-full:Revenue {YEAR} - vrzn:ExciseDuties {YEAR} = vrzn:NetSales {YEAR}",
        )
    }


def test_zonder_bruikbaar_accijnsfeit_blijft_de_omzet() -> None:
    gross = (Decimal(34257), f"ifrs-full:Revenue {YEAR}")

    assert found("netto_omzet", REVENUE) == {Y2025: gross}  # ASML-vorm
    assert found("netto_omzet", REVENUE, fact("vrzn:RevenueExcise", "40000")) == {Y2025: gross}
    # Twee concepten met dezelfde lokale naam en waarde zijn twee kandidaten.
    twice = found(
        "netto_omzet",
        REVENUE,
        fact("vrzn:RevenueLessExciseTaxExpense", "28753"),
        fact("ander:RevenueLessExciseTaxExpense", "28753"),
        namespaces=NAMESPACES | {"ander": "http://ander.example/2025"},
    )
    assert twice == {Y2025: gross}


def test_tegenstrijdige_omzetfeiten_blijven_ongeldig_naast_een_accijnsvrij_bedrag() -> None:
    with pytest.raises(InvalidDeliveryError):
        found(
            "netto_omzet",
            fact("Revenue", "100"),
            fact("Revenue", "110"),
            fact("vrzn:RevenueLessExciseTaxExpense", "80"),
        )
