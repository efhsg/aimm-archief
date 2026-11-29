"""Rasterpagina na alle bestaande pagina's; uitsluitend opgeslagen weergavewaarden."""

# ruff: noqa: RUF001 — Nederlandse typografie in de rapportpagina

from typing import Any

from aimm.report.canvas import Drawing

COLORS = {"KOPEN": "#DDEDDD", "HOUDEN": "#FFF0CF", "VERKOPEN": "#F3DEDE"}


def draw(canvas: Any, data: dict[str, Any]) -> None:
    p = Drawing(canvas, prefix="Gevoeligheidsraster", glyphs="−×·ₑ")
    t = p.text
    t("Waar rust het advies op?", 42, 35, 511, 20, True, maxh=30)
    t("EBIT-marge en verkoopmultiple · alle scenario's en jaren", 42, 80, 511, 11)
    t("Margeverschil", 42, 125, 78, 9)
    for kolom, factor in enumerate(("× 0,8", "× 0,9", "× 1,0", "× 1,1", "× 1,2")):
        t(factor, 126 + kolom * 67, 125, 63, 10, True, align=1)
    t("Basis-FCFE J1 " + data["fcfe_eenheid"], 465, 115, 88, 9, align=2, maxh=33)
    for i, rij in enumerate(data["rijen"]):
        y = 150 + i * 66
        t(rij["marge"], 42, y + 15, 78, 10)
        for j, cel in enumerate(rij["cellen"]):
            x = 126 + j * 67
            p.box(
                x,
                y,
                63,
                59,
                COLORS.get(cel["zone"], "#EEEEEE"),
                radius=0,
                border="#1B2430" if (i, j) == (2, 2) else None,
                stroke=1.8,
            )
            t(cel["tekst"], x + 3, y + 6, 57, 8, maxh=47, align=1)
        t(rij["fcfe"], 465, y + 15, 88, 9, align=2)
    t(data["omslaggewicht"], 42, 505, 511, 9, maxh=12)
    t(data["vergelijking"], 42, 535, 511, 9, maxh=12)
    t(data["rendement"], 42, 565, 511, 9, maxh=48)
    t(data["redenen"], 42, 625, 511, 8, maxh=126)
    t(data["bronnen"], 42, 775, 511, 9, maxh=36)
    canvas.linkRect("", "report-page-5", (42, 842 - 811, 553, 842 - 775), relative=0, thickness=0)
