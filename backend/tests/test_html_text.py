"""HTML uitlezen zonder netwerk of database: passages, charset en titel.

Risico's: tekst uit een script als passage, een tabelrij die in losse getallen uiteenvalt,
verkeerd gelezen tekens bij een andere charset.
"""

from aimm.evidence.html_text import html_passages

_PAGE = b"""<!doctype html><html><head><title> Jaarverslag &amp; cijfers </title>
<style>p { color: red }</style><script>var tekst = "<p>geheim</p>";</script></head>
<body><h1>Kop</h1><p>Eerste   alinea
loopt door</p><ul><li>een</li><li>twee &euro; 5</li></ul>
<table><tr><th>Jaar</th><td>2025</td></tr><tr><td>Omzet</td><td>100</td></tr></table>
<noscript><p>zet JavaScript aan</p></noscript><template><p>sjabloon</p></template>
<svg><text>grafiek</text></svg><iframe>kader</iframe><div>   </div><p>Slot</p></body></html>"""


def test_blocks_and_table_rows_become_passages_in_order_without_script_or_style() -> None:
    passages = html_passages(_PAGE, None)

    assert passages == (
        "Kop",
        "Eerste alinea loopt door",
        "een",
        "twee € 5",
        "Jaar | 2025",
        "Omzet | 100",
        "Slot",
    )
    joined = " ".join(passages)
    for hidden in ("color", "geheim", "JavaScript", "sjabloon", "grafiek", "kader", "cijfers"):
        assert hidden not in joined
