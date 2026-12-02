"""Slotpagina 'Welke bron eerst?' vanaf v9; uitsluitend opgeslagen weergavewaarden."""

# ruff: noqa: RUF001 — Nederlandse typografie in de rapportpagina

from typing import Any

from aimm.report.canvas import Drawing

KOLOMMEN = (
    ("Post", "post", 70, 0),
    ("Waarde", "waarde", 56, 2),
    ("Zekerheid", "zekerheid", 56, 0),
    ("Herkomst", "herkomst", 203, 0),
    ("Afstand", "afstand", 62, 2),
    ("Modelzone dan", "zone", 54, 0),
)
_ONDERKANT = 765  # boven de voetregel op 775
_VOETNOOT = "Samenhangende posten, zoals kas en schuld in een cashpool, toetst deze controle niet."


def _celruimte(hoogtes: list[float], ruimte: float) -> float:
    """Behoud korte rijen volledig; verdeel alleen een tekort over de langere rijen."""
    for index, hoogte in enumerate(sorted(hoogtes)):
        grens = ruimte / (len(hoogtes) - index)
        if hoogte >= grens:
            return grens
        ruimte -= hoogte
    return max(hoogtes, default=0.0)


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
    kophoogte = 0.0
    for kop, _, breedte, uitlijning in KOLOMMEN:
        kophoogte = max(kophoogte, t(kop, x, 242, breedte - 4, 8, True, maxh=22, align=uitlijning))
        x += breedte + 2
    hoogtes = [
        max(
            20.0,
            *(
                t(rij[veld], 42, 0, breedte - 4, 8, maxh=10000, align=uitlijning, measure=True)
                for _, veld, breedte, uitlijning in KOLOMMEN
            ),
        )
        for rij in data["rijen"]
    ]
    voetnoothoogte = t(_VOETNOOT, 42, 0, 511, 9, maxh=100, measure=True)
    y = max(270.0, 242 + kophoogte + 8)
    for index, rij in enumerate(data["rijen"]):
        ruimte = max(0.0, _ONDERKANT - y - 6 - voetnoothoogte - 10 * (len(hoogtes) - index))
        celruimte = _celruimte(hoogtes[index:], ruimte)
        p.line(42, y - 4, 553, y - 4)
        hoogte = 0.0
        x = 42
        for _, veld, breedte, uitlijning in KOLOMMEN:
            hoogte = max(
                hoogte,
                t(
                    rij[veld],
                    x,
                    y,
                    breedte - 4,
                    8,
                    maxh=celruimte,
                    align=uitlijning,
                    fallback="De toelichting past niet volledig op deze pagina."
                    if veld == "herkomst"
                    else None,
                ),
            )
            x += breedte + 2
        y += max(hoogte + 10, 30)
    t(
        _VOETNOOT,
        42,
        y + 6,
        511,
        9,
        maxh=24,
    )
    t("M · Berekend uit de run", 42, 775, 511, 9)
