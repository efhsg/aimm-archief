"""HTML uitlezen zonder netwerk of database: passages, charset, titel en publicatiedatum.

Risico's: tekst uit een script als passage, een tabelrij die in losse getallen uiteenvalt,
verkeerd gelezen tekens bij een andere charset, en een publicatiedatum die geen
publicatiedatum is.
"""

from datetime import date

from aimm.evidence.html_text import charset_parameter, html_details, html_passages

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


def test_blocks_inside_a_cell_stay_in_one_row_passage() -> None:
    row = b"<table><tr><td><p>Omzet</p></td><td><div>100</div></td></tr></table>"

    assert html_passages(row, None) == ("Omzet | 100",)


def test_a_cell_keeps_its_column_and_inline_tags_do_not_split_a_number() -> None:
    table = (
        b"<table><tr><th></th><th>2024</th><th>2025</th><th>2026</th></tr>"
        b"<tr><td>Omzet</td><td>10</td><td></td><td>30</td></tr>"
        b"<tr><td>Winst</td><td>1<strong>00</strong></td><td><span>2</span>5</td><td>"
        b"<b>-</b>3</td></tr><tr><td> </td><td></td></tr></table>"
    )

    assert html_passages(table, None) == (
        "| 2024 | 2025 | 2026",
        "Omzet | 10 |  | 30",
        "Winst | 100 | 25 | -3",
    )


def test_a_page_with_only_a_script_has_no_passages() -> None:
    assert html_passages(b"<html><body><script>render()</script></body></html>", None) == ()


def test_charset_comes_from_the_document_then_the_meta_tag_then_utf8() -> None:
    windows = "<p>café €</p>".encode("windows-1252")
    meta = '<meta charset="utf-8"><p>café €</p>'.encode()
    http_equiv = (
        '<meta http-equiv="Content-Type" content="text/html; charset=windows-1252"><p>café €</p>'
    ).encode("windows-1252")

    assert html_passages(windows, "windows-1252") == ("café €",)
    assert html_passages(meta, None) == ("café €",)
    assert html_passages(http_equiv, None) == ("café €",)
    # Zonder charset: UTF-8 met vervanging, nooit een fout.
    assert html_passages(windows, None) == ("caf� �",)
    # Een codec die geen tekstencoding is, telt als onbekend: UTF-8, nooit een fout.
    for label in ("base64_codec", "idna", "undefined"):
        assert html_passages(b"<p>caf\xc3\xa9</p>", label) == ("café",)
        assert html_passages(f'<meta charset="{label}"><p>café</p>'.encode(), None) == ("café",)
    # Een losse surrogaat (UTF-7) wordt vervangen, in passages en titel.
    utf7 = b"<title>+2AA-</title><p>+2AA-</p>"
    assert html_passages(utf7, "utf-7") == ("\ufffd",)
    assert html_details(utf7, "utf-7").title == "\ufffd"


def test_only_a_real_meta_charset_declaration_counts() -> None:
    page = "<title>Café</title><p>Omzet € 100</p>"
    hidden = '<!-- <meta charset="windows-1252"> -->'
    script = "<script>var s = \"<meta charset='windows-1252'>\";</script>"
    description = '<meta name="description" content="Uitleg over charset=windows-1252">'
    skipped = [f'<{tag}><meta charset="windows-1252"></{tag}>' for tag in ("template", "svg")]
    unknown = '<meta charset="onbekend">'
    befores = (hidden, "<!--->" + hidden, "<!-->" + hidden, script, description, unknown)
    for before in (*befores, *skipped):
        content = f'{before}<meta charset="utf-8">{page}'.encode()
        assert html_details(content, None).title == "Café"
        assert html_passages(content, None) == ("Omzet € 100",)
    # Alleen de parameter `charset` telt, niet een naam die erop eindigt (`x-charset`).
    equiv = 'content="text/html; x-charset=windows-1252; charset=utf-8"'
    content = f'<meta http-equiv="Content-Type" {equiv}>{page}'.encode()
    assert html_details(content, None).title == "Café"
    assert html_passages(content, None) == ("Omzet € 100",)
    # Een `;` binnen een aangehaalde parameterwaarde scheidt geen parameters.
    quoted = 'text/html; note="a;charset=windows-1252"; charset=utf-8'
    assert charset_parameter(quoted) == "utf-8"  # de upload bewaart deze charset
    equiv = f"content='{quoted}'"
    content = f'<meta http-equiv="Content-Type" {equiv}>{page}'.encode()
    assert html_details(content, None).title == "Café"
    assert html_passages(content, None) == ("Omzet € 100",)
    # Een niet afgesloten commentaar verbergt de rest: UTF-8.
    assert html_passages('<!-- <meta charset="windows-1252"><p>€</p>'.encode(), None) == ()


def test_title_and_publication_date_only_from_one_valid_article_published_time() -> None:
    one = (
        b'<title>RFC</title><meta property="article:published_time" '
        b'content="2026-03-05T08:00:00+01:00"><time datetime="2020-01-01">x</time>'
    )
    two = one + b'<meta property="article:published_time" content="2026-04-01">'
    invalid = b'<meta property="article:published_time" content="gisteren">'

    assert html_details(one, None).title == "RFC"
    assert html_details(one, None).published_on == date(2026, 3, 5)
    assert html_details(two, None).published_on is None
    assert html_details(invalid, None).published_on is None
    only_time = b'<title>x</title><time datetime="2020-01-01">1 januari</time>'
    assert html_details(only_time, None).published_on is None
    assert html_details(b"<p>geen titel</p>", None).title is None


def test_an_oversized_numeric_entity_becomes_a_replacement_character() -> None:
    # Python weigert int() boven 4300 cijfers; HTML maakt van een te groot getal U+FFFD.
    for entity in ("&#" + "9" * 5000 + ";", "&#x" + "f" * 5000 + ";", "&#99999999999;"):
        assert html_passages(f"<p>a{entity}b</p>".encode(), None) == ("a\ufffdb",)
        content = f'<meta content="{entity}"><title>{entity}</title>'.encode()
        assert html_details(content, None).title == "\ufffd"
    # Voorloopnullen veranderen het teken niet.
    assert html_passages(("<p>&#" + "0" * 5000 + "65;</p>").encode(), None) == ("A",)
