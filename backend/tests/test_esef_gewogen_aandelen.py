"""Gewogen gemiddeld aantal aandelen uit de EPS-toelichting van een ESEF-filing; synthetisch.

Risico's: een onterecht aantal dat automatisch telt (een getal uit een andere kolom, een
aangepaste verwaterde teller als aantal, een verwaterd aantal kleiner dan het gewone), een
schrijfwijze die een ander getal oplevert, en een fout in het tekstblok die de getagde
feiten van dezelfde filing laat vallen.
"""

import json
from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest
from test_esef_normalization import YEAR, fact, xbrl

from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import ReportReference
from aimm.evidence.normalization import normalize

PRIOR = "2024-01-01T00:00:00/2024-12-30T00:00:00"
BASIC = "gewogen_gemiddeld_aantal_aandelen"
DILUTED = "gewogen_gemiddeld_aantal_aandelen_verwaterd"
EPS_BLOCK = "ifrs-full:DisclosureOfEarningsPerShareExplanatory"


def block(html: str) -> dict[str, Any]:
    """Het tekstblok met de EPS-toelichting, zoals xBRL-JSON het levert: taal, geen eenheid."""
    return {
        "value": html,
        "dimensions": {
            "concept": EPS_BLOCK,
            "entity": "scheme:724500VRZN00000000X1",
            "period": YEAR,
            "language": "en",
        },
    }


def table(*rows: tuple[str, ...]) -> str:
    """Een tabel met jaren als kolomkop; elke cel in geneste spans, zoals bij Ahold."""
    head = "<tr><td></td><td><span>2025 </span></td><td><span>2024 </span></td></tr>"
    body = "".join(
        "<tr>" + "".join(f"<td><div><span>{cell}</span></div></td>" for cell in row) + "</tr>"
        for row in rows
    )
    return f"<div><table><tbody>{head}{body}</tbody></table></div>"


def tagged(
    ni: str, basic: str | None, diluted: str | None, period: str = YEAR
) -> list[dict[str, Any]]:
    """NI (decimals -6) en de gewone en verwaterde EPS (decimals 2) over `period`."""
    facts = [fact("ProfitLossAttributableToOwnersOfParent", ni, period)]
    for concept, value in (
        ("BasicEarningsLossPerShare", basic),
        ("DilutedEarningsLossPerShare", diluted),
    ):
        if value is not None:
            eps = fact(concept, value, period, unit="iso4217:EUR/xbrli:shares")
            eps["decimals"] = 2
            facts.append(eps)
    return facts


def shares(*facts: dict[str, Any]) -> dict[tuple[str, date], tuple[Decimal, str]]:
    """De aantallen per (begrip, boekjaareinde): (waarde, bronpad)."""
    found = normalize("esef", xbrl(*facts), "EUR").financials
    counts = [o for o in found if o.unit == "aantal"]
    assert all(o.currency is None and o.period_kind == "boekjaar" for o in counts)
    return {(o.concept, o.provider_key): (o.value, o.source_path) for o in counts}


def values(found: dict[tuple[str, date], tuple[Decimal, str]]) -> dict[str, Decimal]:
    return {concept: value for (concept, _), (value, _) in found.items()}


AHOLD_EPS = table(
    ("Net income attributable to common shareholders (€ million)", "2,264", "1,764"),
    ("", "", ""),
    ("Number of shares (in millions)", "", ""),
    ("Weighted average number of common shares for basic EPS", "901", "930"),
    ("Effect of dilutive potential common shares:", "", ""),
    ("Conditional shares from share-based compensation programs", "4", "4"),
    ("Weighted average number of common shares for diluted EPS", "905", "933"),
) + table(("Income from continuing operations (€ million)", "2,264", "1,764"))


def test_ahold_geeft_beide_aantallen_voor_beide_boekjaren_met_herleidbaar_bronpad() -> None:
    found = shares(
        *tagged("2264000000.0", "2.51", "2.50"),
        *tagged("1764000000.0", "1.90", "1.89", PRIOR),
        block(AHOLD_EPS),
    )

    assert {key: value for key, (value, _) in found.items()} == {
        (BASIC, date(2025, 12, 28)): Decimal(901000000),
        (DILUTED, date(2025, 12, 28)): Decimal(905000000),
        (BASIC, date(2024, 12, 29)): Decimal(930000000),
        (DILUTED, date(2024, 12, 29)): Decimal(933000000),
    }
    assert found[BASIC, date(2025, 12, 28)][1] == (
        f'{EPS_BLOCK} {YEAR} tabel 1 rij 5 kolom 2 cel "901" \N{MULTIPLICATION SIGN} 10^6; '
        "2264000000 / 901000000 = 2,513 ≈ BasicEarningsLossPerShare 2,51"
    )


def test_nederlandse_en_engelse_schrijfwijze_geven_hetzelfde_aantal() -> None:
    dutch = shares(
        *tagged("2264000000", "2.51", None),
        block(table(("Nettowinst", "2.264", ""), ("Aantal", "901,0", ""))),
    )
    english = shares(
        *tagged("2264000000", "2.51", None),
        block(table(("Net income", "2,264", ""), ("Shares", "901.0", ""))),
    )

    assert values(dutch) == values(english) == {BASIC: Decimal(901000000)}


def test_kleine_verwatering_kiest_het_kleinste_als_gewoon_alleen_uit_de_eigen_kolom() -> None:
    both = shares(
        *tagged("2264000000", "2.51", "2.51"),
        block(
            table(("NI", "2,264", "1,764"), ("Gewoon", "901", "930"), ("Verwaterd", "903", "933"))
        ),
    )
    comparative = shares(
        *tagged("2264000000", "2.51", "2.51"),
        block(
            table(("NI", "2,264", "1,764"), ("Gewoon", "901", "930"), ("Verwaterd", "901", "903"))
        ),
    )

    assert values(both) == {BASIC: Decimal(901000000), DILUTED: Decimal(903000000)}
    assert values(comparative) == {BASIC: Decimal(901000000), DILUTED: Decimal(901000000)}


def test_aangepaste_verwaterde_teller_geeft_geen_verwaterd_aantal() -> None:
    found = shares(
        *tagged("100000000", "1.00", "0.95"),
        block(
            table(
                ("NI", "100", ""),
                ("Verwaterde teller", "105", ""),
                ("Gewoon aantal", "100", ""),
                ("Verwaterd aantal", "110", ""),
            )
        ),
    )

    assert values(found) == {BASIC: Decimal(100000000)}


@pytest.mark.parametrize(
    "html",
    [
        pytest.param(
            "<table><tr><td rowspan='2'>EPS</td><td>NI</td><td>2,264</td><td>1,764</td></tr>"
            "<tr><td>Aantal</td><td>901</td><td>903</td></tr></table>",
            id="rowspan",
        ),
        pytest.param(
            "<table><tr><td rowspan='3' colspan='2'>EPS</td><td>2,264</td><td>1,764</td></tr>"
            "<tr><td>901</td><td>903</td></tr><tr><td>x</td><td>y</td><td>902</td></tr>"
            "<tr><td>902</td><td>Kop</td><td>5</td><td>6</td></tr></table>",
            id="rowspan met colspan tot en met de laatste rij",
        ),
        pytest.param(
            "<table><thead><tr><th rowspan='0'>NI</th><th>1,764</th><th>2,264</th></tr>"
            "</thead><tbody><tr><td>Aantal</td><td>903</td><td>901</td></tr></tbody></table>",
            id="rowspan 0 eindigt bij de rijgroep",
        ),
        pytest.param(
            "<table><tbody><tr><td rowspan='5'>NI</td><td>1,764</td><td>2,264</td></tr>"
            "</tbody><tbody><tr><td>Aantal</td><td>903</td><td>901</td></tr></tbody></table>",
            id="rowspan reikt niet voorbij de rijgroep",
        ),
    ],
)
def test_rowspan_houdt_het_aantal_in_de_kolom_van_ni(html: str) -> None:
    found = shares(*tagged("2264000000", "2.51", None), block(html))

    assert values(found) == {BASIC: Decimal(901000000)}


def _without_decimals(facts: list[dict[str, Any]], index: int) -> list[dict[str, Any]]:
    del facts[index]["decimals"]
    return facts


@pytest.mark.parametrize(
    ("facts", "cells"),
    [
        pytest.param(tagged("0", "0.00", None), ("0", "100"), id="NI nul"),
        pytest.param(tagged("100000000", "1.00", None), ("100", "0"), id="aantal nul"),
        pytest.param(tagged("200000000", "2.00", None), ("200", "(100)"), id="aantal negatief"),
        pytest.param(tagged("200000000", "2.00", None), ("200", "-100"), id="aantal met min"),
        pytest.param(
            _without_decimals(tagged("100000000", "1.00", None), 0),
            ("100", "100"),
            id="NI zonder decimals",
        ),
        pytest.param(
            _without_decimals(tagged("100000000", "1.00", None), 1),
            ("100", "100"),
            id="EPS zonder decimals",
        ),
        pytest.param(tagged("100000000", "1.00", None), ("100", "120"), id="geen passende waarde"),
        pytest.param(
            tagged("100000000", "1.00", None), ("100", "100", "100.4"), id="twee passende waarden"
        ),
        pytest.param(tagged("100000000", "-1.00", None), ("100", "100"), id="ander teken"),
        # Een jaartal is een gewone cel: 100/2000 en 100/2025 passen allebei bij 0,05.
        pytest.param(
            tagged("100000000", "0.05", None), ("100", "2000", "2025"), id="jaartal als aantal"
        ),
        pytest.param(
            [*tagged("100000000", "1.00", None), *tagged("100000000", "1.01", None)[1:]],
            ("100", "100"),
            id="twee EPS-waarden",
        ),
    ],
)
def test_twijfel_geeft_geen_waarneming(facts: list[dict[str, Any]], cells: tuple[str, ...]) -> None:
    rows = [("NI", cells[0], "")] + [("Aantal", cell, "") for cell in cells[1:]]

    assert shares(*facts, block(table(*rows))) == {}


@pytest.mark.parametrize(
    ("other", "expected"),
    [
        pytest.param("50", {}, id="teller half NI telt"),
        pytest.param("200", {}, id="teller tweemaal NI telt"),
        pytest.param("49", {BASIC: Decimal(100000000)}, id="teller onder half NI telt niet"),
        pytest.param("201", {BASIC: Decimal(100000000)}, id="teller boven tweemaal NI telt niet"),
    ],
)
def test_andere_teller_telt_alleen_van_half_tot_tweemaal_ni(
    other: str, expected: dict[str, Decimal]
) -> None:
    rows = [("NI", "100", ""), ("Aantal", "100", ""), ("Teller", other, ""), ("Ander", other, "")]
    found = shares(*tagged("100000000", "1.00", None), block(table(*rows)))

    assert values(found) == expected


@pytest.mark.parametrize(
    "cut",
    [
        pytest.param(lambda html: html.replace("</table></div>", "</table"), id="table afgekapt"),
        pytest.param(lambda html: html.replace("</table>", ""), id="table niet afgesloten"),
        pytest.param(lambda html: html.replace("</tr>", "", 1), id="tr niet afgesloten"),
        pytest.param(lambda html: html.replace("</td>", "", 1), id="td niet afgesloten"),
    ],
)
def test_niet_afgesloten_tabelstructuur_geeft_geen_aantal(cut: Callable[[str], str]) -> None:
    html = table(("NI", "100", ""), ("Aantal", "100", ""))
    facts = tagged("100000000", "1.00", None)

    assert values(shares(*facts, block(html))) == {BASIC: Decimal(100000000)}
    found = normalize("esef", xbrl(*facts, block(cut(html))), "EUR").financials
    assert [(o.concept, o.value) for o in found] == [
        ("nettowinst_gewone_aandeelhouders", Decimal(100000000))
    ]


def test_verlies_telt_met_het_aantal_zonder_teken() -> None:
    loss = tagged("-100000000", "-1.00", None)
    found = shares(*loss, block(table(("Nettoverlies", "(100)", ""), ("Aantal", "100", ""))))

    assert values(found) == {BASIC: Decimal(100000000)}
    assert next(iter(found.values()))[1].endswith(
        "-100000000 / 100000000 = -1,000 ≈ BasicEarningsLossPerShare -1,00"
    )


def test_verwaterd_kleiner_dan_gewoon_geeft_geen_van_beide() -> None:
    found = shares(
        *tagged("100000000", "1.00", "1.10"),
        block(table(("NI", "100", ""), ("Gewoon", "100", ""), ("Verwaterd", "91", ""))),
    )

    assert found == {}


@pytest.mark.parametrize(
    "facts",
    [
        pytest.param([], id="geen blok"),
        pytest.param([block("<p>Geen tabel, wel 901 aandelen</p>")], id="geen tabel"),
        pytest.param([block("<table><tr><td>2,264<td>901</tr><<</td></table")], id="misvormd"),
        pytest.param(
            [block("<table><tr><td>2,264</td></tr><tr><td colspan='x²'>901</td>")], id="colspan"
        ),
        pytest.param([{**block(AHOLD_EPS), "value": None}], id="blok zonder tekst"),
    ],
)
def test_ontbrekend_of_misvormd_blok_laat_de_getagde_feiten_staan(
    facts: list[dict[str, Any]],
) -> None:
    eps = tagged("2264000000", "2.51", "2.50")
    eps[1]["value"] = "geen getal"  # ook een onleesbare EPS breekt niets
    found = normalize("esef", xbrl(fact("Revenue", "100"), *eps, *facts), "EUR").financials

    assert [(o.concept, o.value) for o in found] == [
        ("netto_omzet", Decimal(100)),
        ("nettowinst_gewone_aandeelhouders", Decimal(2264000000)),
    ]


def test_ruwe_levering_bewaart_alleen_het_eps_blok_ongewijzigd() -> None:
    eps = block(AHOLD_EPS)
    other = {
        **block("<p>Omzet</p>"),
        "dimensions": {**eps["dimensions"], "concept": "ifrs-full:DisclosureOfRevenueExplanatory"},
    }
    document = xbrl(*tagged("2264000000", "2.51", "2.50"), eps, other)
    reference = ReportReference(
        "1", date(2025, 12, 28), datetime(2026, 3, 1, tzinfo=UTC), "x", "http://test/f.json"
    )

    delivery = EsefSource(lambda _: (200, document.encode())).fetch_report(reference)
    kept = json.loads(delivery.payload)["facts"]

    assert [f["dimensions"]["concept"] for f in kept.values() if "unit" not in f["dimensions"]] == [
        EPS_BLOCK
    ]
    assert eps in kept.values()
    assert values(shares(*kept.values())) == {
        BASIC: Decimal(901000000),
        DILUTED: Decimal(905000000),
    }
