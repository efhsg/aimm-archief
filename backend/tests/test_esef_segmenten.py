"""Segmenttoelichting en getagde groepsbedragen uit Ahold Delhaize-filing 4415."""

import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from aimm.evidence.normalization import normalize

FIXTURE = Path(__file__).with_name("fixtures") / "ahold-esef-4415-segmenten.json"
SEGMENT_BLOCK = "ifrs-full:DisclosureOfEntitysReportableSegmentsExplanatory"
UNDERLYING = "underlying_bedrijfsresultaat"
PRIOR = date(2022, 1, 2)
CURRENT = date(2023, 1, 1)


def test_segmenttoelichting_levert_het_groepstotaal_per_boekjaar() -> None:
    output = normalize("esef", FIXTURE.read_text(), "EUR").financials
    underlying = {item.provider_key: item for item in output if item.concept == UNDERLYING}

    assert {key: item.value for key, item in underlying.items()} == {
        PRIOR: Decimal(3331000000),
        CURRENT: Decimal(3728000000),
    }
    for key, start, table in ((PRIOR, date(2021, 1, 4), 4), (CURRENT, date(2022, 1, 3), 3)):
        item = underlying[key]
        assert (item.period_kind, item.period_start, item.currency) == ("boekjaar", start, "EUR")
        assert item.source_path.startswith(SEGMENT_BLOCK)
        assert item.source_path.endswith(f"tabel {table} Underlying operating income (loss)")


@pytest.mark.parametrize(
    "problem",
    [
        "som",
        "anker",
        "dubbel",
        "dubbel_met_herhaalde_kop",
        "dubbel_met_lege_begincellen",
        "lege_begincellen",
        "onafgesloten",
    ],
)
def test_onzekere_waarde_laat_de_getagde_feiten_intact(problem: str) -> None:
    document = json.loads(FIXTURE.read_text())
    [key] = [
        key
        for key, fact in document["facts"].items()
        if fact["dimensions"]["concept"] == SEGMENT_BLOCK
    ]
    block = document["facts"].pop(key)
    tagged = normalize("esef", json.dumps(document), "EUR").financials
    html = block["value"]
    [prior] = [
        table
        for table in re.findall(r"<table\b.*?</table>", html, re.DOTALL)
        if "3,320" in table and "3,331" in table
    ]
    match problem:
        case "som":
            changed = html.replace("3,331", "3,332")
        case "anker":
            changed = html.replace("3,320", "3,340")
        case "dubbel":
            changed = html + prior
        case "dubbel_met_herhaalde_kop" | "dubbel_met_lege_begincellen":
            [heading] = [
                row for row in re.findall(r"<tr\b.*?</tr>", prior, re.DOTALL) if "€ million" in row
            ]
            table = prior.replace(heading, heading * 2, 1)
            if problem == "dubbel_met_lege_begincellen":
                table = re.sub(r"(<tr\b[^>]*>)", r"\1<td></td>", table)
            changed = html + table
        case "lege_begincellen":
            changed = html.replace(prior, re.sub(r"(<tr\b[^>]*>)", r"\1<td></td>", prior))
        case "onafgesloten":
            changed = html + "<table>"
    assert changed != html
    document["facts"][key] = block | {"value": changed}
    output = normalize("esef", json.dumps(document), "EUR").financials

    assert tuple(item for item in output if item.concept != UNDERLYING) == tagged
    expected = {
        "onafgesloten": {},
        "lege_begincellen": {PRIOR: Decimal(3331000000), CURRENT: Decimal(3728000000)},
    }.get(problem, {CURRENT: Decimal(3728000000)})
    assert {item.provider_key: item.value for item in output if item.concept == UNDERLYING} == (
        expected
    )
