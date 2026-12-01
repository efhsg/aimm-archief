"""Slotpagina 'Welke bron eerst?' vanaf v9; uitsluitend opgeslagen weergavewaarden."""

# ruff: noqa: RUF001 — Nederlandse typografie in de rapportpagina

from typing import Any

from aimm.report.canvas import Drawing

KOLOMMEN = (
    ("Post", "post", 92, 0),
    ("Waarde", "waarde", 78, 2),
    ("Zekerheid", "zekerheid", 64, 0),
    ("Herkomst", "herkomst", 120, 0),
    ("Afstand", "afstand", 80, 2),
    ("Modelzone dan", "zone", 67, 0),
)


def draw(canvas: Any, data: dict[str, Any]) -> None:
    p = Drawing(canvas, prefix="Broncontrole", glyphs="−·")
    t = p.text
    t("Welke bron eerst?", 42, 35, 511, 20, True, maxh=30)
    t("Eerste broncontrole · elke bronpost apart tot ±50%, overige invoer vast", 42, 70, 511, 11)
    t(data["kop"], 42, 100, 511, 12, True, maxh=45)
    for i, regel in enumerate(data["uitleg"]):
        t(regel, 42, 150 + i * 32, 511, 10, maxh=28)
    t(f"Alle posten ({data['aantal']})", 42, 222, 511, 10, True)
    x = 42
    for kop, _, breedte, uitlijning in KOLOMMEN:
        t(kop, x, 242, breedte - 4, 8, True, align=uitlijning)
        x += breedte + 2
    for i, rij in enumerate(data["rijen"]):
        y = 262 + i * 46
        p.line(42, y - 4, 553, y - 4)
        x = 42
        for _, veld, breedte, uitlijning in KOLOMMEN:
            t(rij[veld], x, y, breedte - 4, 8, maxh=40, align=uitlijning)
            x += breedte + 2
    t(
        "Samenhangende posten, zoals kas en schuld in een cashpool, toetst deze controle niet.",
        42,
        262 + 7 * 46 + 6,
        511,
        9,
        maxh=24,
    )
    t("M · Berekend uit de run", 42, 775, 511, 9)
