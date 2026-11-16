"""Afschrijvingen, minderheidsbelangen en netto inkoop uit een ESEF-filing; synthetisch, met
de getallen van Ahold 2025 (filing 23719).

Risico's: een waarde die telt zonder haar eigen voorwaarde (een getal uit een verkeerde rij,
kolom of eenheid, een afleiding met een ontbrekende tag), en een tekstblok dat een getagde
waarde verdringt.
"""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest
from test_esef_normalization import END, LEI, YEAR, fact, xbrl

from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import ReportReference
from aimm.evidence.normalization import normalize

PRIOR = "2024-01-01T00:00:00/2024-12-30T00:00:00"
PRIOR_END = "2024-12-30T00:00:00"
DA = "afschrijvingen_amortisatie"
BLOCK = "ifrs-full:DisclosureOfExpensesByNatureExplanatory"
Y2025, Y2024 = date(2025, 12, 28), date(2024, 12, 29)
# Het bronpad van de afschrijvingen 2025 uit het blok: cel en schaal (met het maalteken).
CELL_2025 = f'{BLOCK} {YEAR} tabel 1 rij 4 kolom 2 cel "3,586" \N{MULTIPLICATION SIGN} 10^6'


def block(html: str, language: str | None = "en", period: str = YEAR) -> dict[str, Any]:
    """Het tekstblok met de kosten naar aard, zoals xBRL-JSON het levert: geen eenheid."""
    dimensions = {"concept": BLOCK, "entity": f"scheme:{LEI}", "period": period}
    if language is not None:
        dimensions["language"] = language
    return {"value": html, "dimensions": dimensions}


def table(*rows: tuple[str, ...], unit: str = "€ million") -> str:
    """Een tabel zoals bij Ahold: een lege breedterij, dan eenheid en jaren als kop."""
    widths = "<tr><td></td><td></td><td></td></tr>"
    head = f"<tr><td>{unit} </td><td>2025 </td><td>2024 </td></tr>"
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<p>Expenses by nature</p><table><tbody>{widths}{head}{body}</tbody></table>"


AHOLD = table(
    ("Cost of product ", "63,941", "61,831"),
    ("Depreciation and amortization ", "3,586", "3,477"),
    ("Total expenses by nature ", "89,270", "87,003"),
)
# Beide boekjaren bestaan in de filing; het vorige jaar volgt alleen uit een getagde jaarduur.
YEARS = (fact("Revenue", "92352000000"), fact("Revenue", "89356000000", PRIOR))


def found(concept: str, *facts: dict[str, Any]) -> dict[date, tuple[Decimal, str]]:
    """De waarnemingen van één begrip per einddatum: (waarde, bronpad)."""
    result = normalize("esef", xbrl(*facts), "EUR").financials
    return {o.provider_key: (o.value, o.source_path) for o in result if o.concept == concept}


def test_ahold_afschrijvingen_komen_via_de_adapter_uit_het_tekstblok() -> None:
    expenses = block(AHOLD)
    other = {**block("<p>Omzet</p>"), "dimensions": {**expenses["dimensions"]}}
    other["dimensions"]["concept"] = "ifrs-full:DisclosureOfRevenueExplanatory"
    document = xbrl(*YEARS, expenses, other)
    reference = ReportReference(
        "1", date(2025, 12, 28), datetime(2026, 3, 1, tzinfo=UTC), "x", "http://test/f.json"
    )

    delivery = EsefSource(lambda _: (200, document.encode())).fetch_report(reference)
    kept = json.loads(delivery.payload)["facts"]
    result = normalize("esef", delivery.payload, "EUR").financials

    assert expenses in kept.values()
    assert other not in kept.values()
    values = {(o.period_start, o.provider_key): o for o in result if o.concept == DA}
    assert {key: o.value for key, o in values.items()} == {
        (date(2024, 12, 30), Y2025): Decimal(3586000000),
        (date(2024, 1, 1), Y2024): Decimal(3477000000),
    }
    assert {o.currency for o in values.values()} == {"EUR"}
    assert values[date(2024, 12, 30), Y2025].source_path == CELL_2025


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        pytest.param(
            [fact("DepreciationAndAmortisationExpense", "3600000000")],
            (Decimal(3600000000), f"ifrs-full:DepreciationAndAmortisationExpense {YEAR}"),
            id="getagd totaal",
        ),
        pytest.param(
            [
                fact("DepreciationAndAmortisationExpense", "3600000000"),
                fact("DepreciationExpense", "1"),
                fact("AmortisationExpense", "2"),
            ],
            (Decimal(3600000000), f"ifrs-full:DepreciationAndAmortisationExpense {YEAR}"),
            id="totaal gaat voor de som",
        ),
        pytest.param(
            [fact("DepreciationExpense", "3000000000"), fact("AmortisationExpense", "586000000")],
            (
                Decimal(3586000000),
                f"ifrs-full:DepreciationExpense {YEAR} + ifrs-full:AmortisationExpense {YEAR}",
            ),
            id="som van beide",
        ),
        pytest.param(
            [fact("DepreciationExpense", "3000000000")],
            (Decimal(3586000000), CELL_2025),
            id="een deel valt terug op het blok",
        ),
        pytest.param([fact("DepreciationAndAmortisationExpense", None)], None, id="nil"),
    ],
)
def test_getagde_afschrijvingen_gaan_voor_het_tekstblok(
    tags: list[dict[str, Any]], expected: tuple[Decimal, str] | None
) -> None:
    result = found(DA, *YEARS, block(AHOLD), *tags)

    assert result.get(Y2025) == expected
    assert result[Y2024][0] == Decimal(3477000000)  # 2024 is niet getagd: het blok


@pytest.mark.parametrize(
    "facts",
    [
        pytest.param(
            [block(table(("Depreciation and amortization", "3,586", "3,477"), unit=""))],
            id="geen eenheid",
        ),
        pytest.param(
            [
                block(
                    table(
                        ("Depreciation and amortization", "3,586", "3,477"),
                        ("Depreciation and amortisation", "3,586", "3,477"),
                    )
                )
            ],
            id="twee rijen",
        ),
        pytest.param([block(AHOLD, language=None)], id="schrijfwijze onbekend"),
        pytest.param(
            [block(AHOLD), block(AHOLD.replace("3,586", "3,600").replace("3,477", "3,500"))],
            id="twee blokken met andere bedragen",
        ),
        pytest.param([block(AHOLD.replace("2024 ", "2025 "))], id="jaar dubbel"),
    ],
)
def test_twijfel_in_het_tekstblok_geeft_geen_afschrijvingen(facts: list[dict[str, Any]]) -> None:
    assert found(DA, *YEARS, *facts) == {}


@pytest.mark.parametrize(
    ("head", "between"),
    [
        pytest.param(("2025 ", "2024 "), ("Number of stores ", "1000", "2025"), id="tussenrij"),
        pytest.param(
            ("Current year", "Prior year"), ("Other expenses ", "2024", "2023"), id="kostenrij"
        ),
    ],
)
def test_een_kostenrij_is_geen_jaarkop(head: tuple[str, str], between: tuple[str, ...]) -> None:
    html = table(between, ("Depreciation and amortization ", "3,586", "3,477")).replace(
        "2025 </td><td>2024 ", f"{head[0]}</td><td>{head[1]}"
    )

    result = {key: value for key, (value, _) in found(DA, *YEARS, block(html)).items()}

    # Met jaren in de kop telt de kop; zonder jaren in de kop geen jaar, dus geen waarde.
    expected = {Y2025: Decimal(3586000000), Y2024: Decimal(3477000000)}
    assert result == (expected if head[0].startswith("2025") else {})


@pytest.mark.parametrize(
    ("labels", "current", "prior", "expected"),
    [
        pytest.param(
            ("2024", "2023"),
            "2024-02-01T00:00:00/2025-02-01T00:00:00",
            "2023-02-01T00:00:00/2024-02-01T00:00:00",
            {date(2025, 1, 31): 400, date(2024, 1, 31): 300},
            id="boekjaar 2024 tot 31 januari 2025",
        ),
        pytest.param(
            ("2024", "2023"),
            "2024-09-01T00:00:00/2025-09-01T00:00:00",
            "2023-09-01T00:00:00/2024-09-01T00:00:00",
            {date(2025, 8, 31): 400, date(2024, 8, 31): 300},
            id="boekjaar 2024 tot 31 augustus 2025",
        ),
        pytest.param(("2024", "2023"), YEAR, PRIOR, {}, id="kop van vorig jaar"),
    ],
)
def test_jaarlabels_volgen_een_aansluitende_reeks_boekjaren(
    labels: tuple[str, str], current: str, prior: str, expected: dict[date, int]
) -> None:
    """Het jaar van de einddatum bewijst geen jaarlabel; geen bedrag verschuift naar het
    vorige boekjaar."""
    html = table(("Depreciation and amortization ", "400", "300")).replace(
        "2025 </td><td>2024", f"{labels[0]} </td><td>{labels[1]}"
    )
    years = (fact("Revenue", "1", current), fact("Revenue", "1", prior))

    result = found(DA, *years, block(html, period=current))

    assert {key: value for key, (value, _) in result.items()} == {
        key: Decimal(value) * 10**6 for key, value in expected.items()
    }


def test_verwijzingskolom_verwerpt_geen_jaarkop() -> None:
    html = (
        "<table><tr><th>€ million</th><th>Notes</th><th>2025</th><th>2024</th></tr>"
        "<tr><td>Depreciation and amortization</td><td>12</td><td>3,586</td>"
        "<td>3,477</td></tr></table>"
    )

    assert {key: value for key, (value, _) in found(DA, *YEARS, block(html)).items()} == {
        Y2025: Decimal(3586000000),
        Y2024: Decimal(3477000000),
    }


@pytest.mark.parametrize(
    ("label", "end", "expected"),
    [
        pytest.param("2024", "29 December 2024", {Y2024: Decimal(300000000)}, id="R3-F1"),
        pytest.param("2024", "", {}, id="jaarlabel-past-bij-twee-boekjaren"),
        pytest.param("2024", "28 December 2025", {Y2025: Decimal(300000000)}, id="beginjaar"),
        pytest.param("2025", "29 December 2024", {}, id="label-en-datum-strijdig"),
        pytest.param("2024", "31 December 2024", {}, id="geen-bekende-periode"),
        pytest.param("2024", "12/11/2024", {}, id="ambigue-datumnotatie"),
    ],
)
def test_expliciete_tabeldatum_moet_de_jaarkoppeling_ondersteunen(
    label: str, end: str, expected: dict[date, Decimal]
) -> None:
    html = (
        f"<table><tr><th>€ million</th><th>{label}</th></tr>"
        f"<tr><td>Year ended</td><td>{end}</td></tr>"
        "<tr><td>Depreciation and amortization</td><td>300</td></tr></table>"
    )

    result = found(DA, *YEARS, block(html))

    assert {key: value for key, (value, _) in result.items()} == expected


def test_oude_tabeldatum_zonder_bekende_jaarduur_wordt_niet_het_blokjaar() -> None:
    html = (
        "<table><tr><th>€ million</th><th>2024</th></tr>"
        "<tr><td>Year ended 29 December 2024</td><td></td></tr>"
        "<tr><td>Depreciation and amortization</td><td>300</td></tr></table>"
    )

    assert found(DA, block(html)) == {}


@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        pytest.param(
            ("28 December 2025", "29 December 2024"),
            {Y2025: Decimal(3586000000), Y2024: Decimal(3477000000)},
            id="data-steunen-beide-kolommen",
        ),
        pytest.param(("29 December 2024", "28 December 2025"), {}, id="data-verwisseld"),
    ],
)
def test_tabeldatums_volgen_het_html_kolommodel(
    dates: tuple[str, str], expected: dict[date, Decimal]
) -> None:
    html = (
        '<table><tr><th rowspan="2">€ million</th><th rowspan="2">Notes</th>'
        '<th colspan="2">2025</th><th colspan="2">2024</th></tr>'
        f'<tr><td colspan="2">{dates[0]}</td><td colspan="2">{dates[1]}</td></tr>'
        "<tr><td>Depreciation and amortization</td><td>12</td><td></td><td>3,586</td>"
        "<td></td><td>3,477</td></tr></table>"
    )

    assert {key: value for key, (value, _) in found(DA, *YEARS, block(html)).items()} == expected


def test_vorig_jaar_zonder_aansluitende_jaarduur_telt_niet() -> None:
    result = found(DA, fact("Revenue", "92352000000"), block(AHOLD))

    assert set(result) == {Y2025}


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


def test_netto_inkoop_is_inkoop_min_getagde_uitgifte() -> None:
    purchase = fact("PaymentsToAcquireOrRedeemEntitysShares", "1008000000")

    alone = found("inkoop_eigen_aandelen", purchase)
    issued = found("inkoop_eigen_aandelen", purchase, fact("ProceedsFromIssuingShares", "8000000"))
    issue_only = found("inkoop_eigen_aandelen", fact("ProceedsFromIssuingShares", "8000000"))
    issue_nil = found("inkoop_eigen_aandelen", purchase, fact("ProceedsFromIssuingShares", None))

    assert alone == {
        Y2025: (Decimal(1008000000), f"ifrs-full:PaymentsToAcquireOrRedeemEntitysShares {YEAR}")
    }
    assert issued[Y2025] == (
        Decimal(1000000000),
        f"ifrs-full:PaymentsToAcquireOrRedeemEntitysShares {YEAR} - "
        f"ifrs-full:ProceedsFromIssuingShares {YEAR}",
    )
    assert issue_only == {}
    assert issue_nil == {}  # een getagde nil is geen nul
