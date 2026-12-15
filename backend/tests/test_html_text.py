"""HTML uitlezen zonder netwerk of database: passages, charset en titel.

Risico's: tekst uit een script of de verborgen XBRL-kop als passage, een tabelrij die in losse
getallen uiteenvalt, een passage boven de grens, proza die als tabelcontext een verkeerde schaal
goedkeurt (documentketen 3).
"""

from decimal import Decimal

import pytest

from aimm.evidence.contracts import FigureProposal
from aimm.normalization.catalog import CATALOG
from aimm.normalization.figures import check_cells
from aimm.normalization.html_text import PASSAGE_MAX_CHARS, html_passages

_PAGE = b"""<!doctype html><html><head><title> Jaarverslag &amp; cijfers </title>
<style>p { color: red }</style><script>var tekst = "<p>geheim</p>";</script></head>
<body><h1>Kop</h1><p>Eerste   alinea
loopt door</p><ul><li>een</li><li>twee &euro; 5</li></ul>
<table><tr><th>Jaar</th><td>2025</td></tr><tr><td>Omzet</td><td>100</td></tr></table>
<noscript><p>zet JavaScript aan</p></noscript><template><p>sjabloon</p></template>
<svg><text>grafiek</text></svg><iframe>kader</iframe><div>   </div><p>Slot</p></body></html>"""


def test_blocks_are_joined_and_a_table_is_one_passage_without_script_or_style() -> None:
    passages = html_passages(_PAGE, None)

    # Het blok direct boven de tabel ("twee € 5") blijft apart; de tabel is één passage.
    assert passages == (
        "Kop\nEerste alinea loopt door\neen",
        "twee € 5",
        "Jaar | 2025\nOmzet | 100",
        "Slot",
    )
    joined = " ".join(passages)
    for hidden in ("color", "geheim", "JavaScript", "sjabloon", "grafiek", "kader", "cijfers"):
        assert hidden not in joined


def test_xbrl_header_is_left_out() -> None:
    page = (
        b'<html><body><div style="display:none"><ix:header><ix:hidden>'
        b"<ix:nonNumeric>0000937966</ix:nonNumeric></ix:hidden></ix:header></div>"
        b"<p>ASML Holding N.V.</p><table><tr><td>Annual report</td></tr></table></body></html>"
    )

    assert html_passages(page, None) == ("ASML Holding N.V.", "Annual report")


def test_text_is_joined_up_to_the_limit_and_the_block_above_a_table_stays_apart() -> None:
    block = "x" * 1_000
    page = (
        f"<p>{block}</p>" * 4 + "<p>(in thousands)</p><table><tr><td>a</td><td>1</td></tr>"
        "<tr><td>alleen</td></tr></table>"
    ).encode()

    passages = html_passages(page, None)

    assert passages == (
        "\n".join([block] * 2),
        "\n".join([block] * 2),
        "(in thousands)",
        "a | 1\nalleen",
    )
    assert all(len(p) <= PASSAGE_MAX_CHARS for p in passages)


_SCALED = (
    "<p>Net sales grew to € 1,234 million. "
    + "Market text. " * 100
    + "</p><p>Segments (€, in thousands)</p>"
    "<table><tr><td>Year</td><td>2025</td></tr><tr><td>Net sales</td><td>1,234</td></tr></table>"
).encode()


@pytest.mark.parametrize(
    ("scale", "expected"),
    [
        (1_000, Decimal(1_234_000)),
        (1_000_000, "geen schaalwoord voor schaal 1000000 op die pagina"),
    ],
)
def test_a_table_in_thousands_under_prose_in_millions_keeps_its_own_scale(
    scale: int, expected: Decimal | str
) -> None:
    passages = html_passages(_SCALED, None)
    concept = next(c for c in CATALOG if c.key == "netto_omzet")
    proposal = FigureProposal(
        "netto_omzet", "2025", len(passages), "Net sales", "2025", "1,234", scale, "EUR"
    )

    checked = check_cells(proposal, passages, concept, html=True)

    if isinstance(expected, str):
        assert checked == expected
    else:
        assert not isinstance(checked, str)
        assert checked[0][1].value == expected


@pytest.mark.parametrize(
    "unit",
    [
        "<tr><td>EUR thousands</td></tr>",
        "<caption>EUR thousands</caption>",
    ],
)
@pytest.mark.parametrize(
    ("scale", "expected"),
    [
        (1_000, Decimal(1_234_000)),
        (1_000_000, "geen schaalwoord voor schaal 1000000 op die pagina"),
    ],
)
def test_a_unit_inside_the_table_bounds_its_context_like_before(
    unit: str, scale: int, expected: Decimal | str
) -> None:
    # R1-F1: de eenheid staat in de tabel zelf; de proza met "million" erboven telt niet.
    page = (
        "<p>Net sales grew to EUR 1,234 million.</p>"
        f"<table>{unit}<tr><td>Year</td><td>2025</td></tr>"
        "<tr><td>Net sales</td><td>1,234</td></tr></table>"
    ).encode()
    passages = html_passages(page, None)
    concept = next(c for c in CATALOG if c.key == "netto_omzet")
    proposal = FigureProposal(
        "netto_omzet", "2025", len(passages), "Net sales", "2025", "1,234", scale, "EUR"
    )

    checked = check_cells(proposal, passages, concept, html=True)

    if isinstance(expected, str):
        assert checked == expected
    else:
        assert not isinstance(checked, str)
        assert checked[0][1].value == expected


def test_a_single_block_longer_than_the_limit_stays_one_whole_passage() -> None:
    block = "Lange alinea " * 300

    passages = html_passages(f"<p>{block}</p>".encode(), None)

    assert passages == (block.strip(),)
    assert len(passages[0]) > PASSAGE_MAX_CHARS


@pytest.mark.parametrize(
    ("scale", "expected"),
    [
        (1_000, Decimal(1_234_000)),
        (1_000_000, "geen schaalwoord voor schaal 1000000 op die pagina"),
    ],
)
def test_a_layout_table_above_bounds_the_context_at_its_last_row(
    scale: int, expected: Decimal | str
) -> None:
    # R2-F1: de proza met "million" staat in een opmaaktabel boven de titelrij.
    page = (
        b"<table><tr><td>Net sales grew to EUR 1,234 million.</td></tr>"
        b"<tr><td>Consolidated statement of operations</td></tr></table>"
        b"<table><tr><td>EUR thousands</td><td>2025</td></tr>"
        b"<tr><td>Net sales</td><td>1,234</td></tr></table>"
    )
    passages = html_passages(page, None)
    assert passages[-1] == "EUR thousands | 2025\nNet sales | 1,234"
    concept = next(c for c in CATALOG if c.key == "netto_omzet")
    proposal = FigureProposal(
        "netto_omzet", "2025", len(passages), "Net sales", "2025", "1,234", scale, "EUR"
    )

    checked = check_cells(proposal, passages, concept, html=True)

    if isinstance(expected, str):
        assert checked == expected
    else:
        assert not isinstance(checked, str)
        assert checked[0][1].value == expected
