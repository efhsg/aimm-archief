"""Lettertypen voor het rapport.

Geport uit aandeel 3.57.2: report_canvas.py (register_fonts) en cover_layout.py (fonts).
Inter (I/IS/IB) en NimbusSans (C/CB) zijn vervangen door Liberation Sans; SemiBold wordt
Bold. DejaVu blijft voor D/DB/DSB. De mappen zijn alleen via deze moduleconstanten te wijzigen.
"""

from pathlib import Path

from aimm.report.canvas import TTFont, pdfmetrics

LIBERATION_DIR = Path("/usr/share/fonts/truetype/liberation")
DEJAVU_DIR = Path("/usr/share/fonts/truetype/dejavu")

_LIBERATION = (
    ("C", "LiberationSans-Regular.ttf"),
    ("CB", "LiberationSans-Bold.ttf"),
    ("I", "LiberationSans-Regular.ttf"),
    ("IS", "LiberationSans-Bold.ttf"),
    ("IB", "LiberationSans-Bold.ttf"),
)
_DEJAVU = (
    ("D", "DejaVuSans.ttf"),
    ("DB", "DejaVuSans-Bold.ttf"),
    ("DSB", "DejaVuSerif-Bold.ttf"),
)
_FAMILIES = (("D", "DB"), ("C", "CB"), ("I", "IB"))


def register_fonts() -> None:
    """Registreer alle aliassen eenmalig; een ontbrekend bestand is een invoerfout."""
    registered = set(pdfmetrics.getRegisteredFontNames())
    for folder, fonts in ((LIBERATION_DIR, _LIBERATION), (DEJAVU_DIR, _DEJAVU)):
        for alias, file in fonts:
            if alias in registered:
                continue
            path = folder / file
            if not path.is_file():
                raise ValueError("Lettertype ontbreekt: " + str(path))
            pdfmetrics.registerFont(TTFont(alias, str(path)))
    for normal, bold in _FAMILIES:
        pdfmetrics.registerFontFamily(
            normal, normal=normal, bold=bold, italic=normal, boldItalic=bold
        )
