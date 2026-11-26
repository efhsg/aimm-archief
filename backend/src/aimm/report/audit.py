"""Pagina 5, verantwoording (layout alternatives): bestemmingen en herkomst uit de weergave.

Geport uit aandeel 3.57.2: audit_alternatives_layout.py (_draw, _alternatives, _glossary,
diamond, text_height). Aangepast voor AIMM: kolom 'gewicht verliesscenario's', rijen met alleen
een status, risico's en volgmomenten als oordeel (O) met bronnen, en een volledige bronnenlijst
met vindplaats en publicatiedatum, gegroepeerd per gedeelde herkomst.
"""

# ruff: noqa: PLR0912, PLR0915, RUF001 — letterlijke handoffgeometrie met Nederlandse typografie

from typing import Any
from xml.sax.saxutils import escape

from aimm.report.canvas import (
    Drawing,
    HexColor,
    label_position,
    label_width,
    scratch_canvas,
)
from aimm.report.text import citation_text

type Data = dict[str, Any]

INK = "#1d2a3a"
MUTED = "#59626e"
BLUE = "#2b5fa8"
LINE = "#dfe3e8"
ORANGE = "#b4501a"
GLYPHS = "−→×≈≥≤↻–—"


def diamond(p: Drawing, x: float, y: float, color: str = INK, r: float = 4) -> None:
    c = p.canvas
    c.saveState()
    c.setFillColor(HexColor(color))
    shape = c.beginPath()
    shape.moveTo(x, 842 - y + r)
    for a, b in ((x + r, y), (x, y + r), (x - r, y)):
        shape.lineTo(a, 842 - b)
    shape.close()
    c.drawPath(shape, fill=1, stroke=0)
    c.restoreState()


def text_height(p: Drawing, value: str, width: float, *, bold: bool = False) -> float:
    return p.text(value, 30, 0, width, 8.5, bold, maxh=1000, measure=True)


def _draw(c: Any, view: Data) -> None:
    p = Drawing(
        c,
        prefix="Verantwoording",
        font="C",
        bold_font="CB",
        glyphs=GLYPHS,
        ink=INK,
        left_bound=30,
        right_bound=565,
    )
    t, line, box = p.text, p.line, p.box
    t(view["header_left"], 30, 25, 365, 9, True, MUTED, maxh=22)
    t(view["header_right"], 407, 25, 158, 8.5, color=MUTED, maxh=22, align=2)
    line(30, 49, 565, 49, INK, 1)
    t(view["headline_provenance"] + " · " + view["headline"], 30, 61, 375, 18.5, True, maxh=45)
    style = view["judgment_style"]
    box(423, 61, 142, 51, style["background"], 6)
    t(view["action"], 433, 67, 122, 9.5, True, style["color"], maxh=13)
    t(view["weighted_label"], 433, 85, 122, 17, True, style["color"], maxh=22, align=2)
    t(view["norms_label"], 410, 115, 155, 8.5, color=MUTED, maxh=12, align=2)
    t(view["qualification"], 410, 128, 155, 8.5, color=MUTED, maxh=21, align=2)
    t(view["subtitle"], 30, 111, 374, 9.5, color=MUTED, maxh=35)
    top = 157.0
    top = _alternatives(view, p, top)
    top = _risks(view, p, top + 9)
    top = _sources(view, p, top + 9)
    top = _glossary(view, p, top + 9)
    if top > 755:
        raise ValueError("Verantwoording: inhoud past niet op pagina bij 8,5 pt.")
    line(30, 770, 565, 770)
    t(" ".join(view["footnotes"]), 30, 774, 518, 8.5, color=MUTED, maxh=51)
    t("5", 551, 827, 14, 8.5, color=MUTED, maxh=11, align=2)


def _alternatives(view: Data, p: Drawing, top: float) -> float:
    t, line, box = p.text, p.line, p.box
    t("ALTERNATIEVEN · " + view["section_title"] + " F/M", 30, top, 535, 10.5, True, BLUE, maxh=16)
    line(30, top + 20, 565, top + 20)
    for label, label_x, column_width in (
        ("gewicht verlies\u00adscenario’s / freq.", 400, 64),
        ("slechtste geval", 464, 48),
        ("gemiddeld / gewogen", 517, 48),
    ):
        t(label, label_x, top + 20, column_width, 8.5, color=MUTED, maxh=45, align=1)
    axis = view["axis"]
    left, right = 167, 396

    def xx(value: float) -> float:
        return float(left + (value - axis["low"]) / (axis["high"] - axis["low"]) * (right - left))

    rows = view["rows"]
    first = top + 67
    pitch = 33
    end = first + (len(rows) - 1) * pitch
    if axis["low"] < 0:
        box(left, first - 14, xx(0) - left, end - first + 29, "#fff2e8", 0)
    for value in axis["ticks"]:
        line(xx(value), first - 14, xx(value), end + 15, LINE, 0.5)
    line(
        xx(view["required_return"]),
        first - 18,
        xx(view["required_return"]),
        end + 15,
        "#2f7a4b",
        0.8,
        [2, 2],
    )
    t(
        view["norm_label"],
        max(left, min(xx(view["required_return"]) + 3, right - 54)),
        first - 29,
        54,
        8.5,
        color="#2f7a4b",
        maxh=12,
    )
    for i, row in enumerate(rows):
        y = first + i * pitch
        t(row["provenance"] + " · " + row["label"], 30, y - 8, 130, 8.5, True, maxh=11)
        t(row["basis_label"], 30, y + 6, 130, 8.5, color=MUTED, maxh=11)
        if row["kind"] == "stock":
            line(xx(row["min"]), y, xx(row["max"]), y, BLUE, 0.8, [1, 2])
            for point in row["points"]:
                p.dot(
                    xx(point["value"]),
                    y,
                    point["radius"] if point["weight"] else 2,
                    point["color"],
                    open=not point["weight"],
                    stroke=not point["weight"],
                )
            diamond(p, xx(row["mean"]), y)
        elif row["kind"] == "historical":
            line(xx(row["min"]), y, xx(row["max"]), y, MUTED, 1)
            for value in (row["min"], row["max"]):
                line(xx(value), y - 3, xx(value), y + 3, MUTED, 0.8)
            if row["p10"] is not None:
                box(xx(row["p10"]), y - 4, xx(row["p90"]) - xx(row["p10"]), 8, "#bbc5d2", 1)
            diamond(p, xx(row["mean"]), y)
        elif row["kind"] == "status":
            t(row["status"], left, y - 5, right - left, 8.5, color=MUTED, maxh=22)
        else:
            p.dot(
                xx(row["point"]),
                y,
                3.5,
                MUTED,
                open=row["kind"] == "capm_required",
                stroke=row["kind"] == "capm_required",
            )
        if row["kind"] in ("stock", "historical"):
            positions = [(xx(row["min"]), row["min_label"])]
            if row["min"] != row["max"]:
                positions.append((xx(row["max"]), row["max_label"]))
            occupied: list[tuple[float, float]] = []
            for marker, label in positions:
                width = label_width(label, 8.5)
                x = label_position(
                    marker, width, left, right, [xx(view["required_return"])], occupied
                )
                occupied.append((x, x + width))
                t(label, x, y - 15, width, 8.5, color=MUTED, maxh=12)
                if abs(x + width / 2 - marker) > 9:
                    line(marker, y - 3, x + width / 2, y - 5, MUTED, 0.5)
        elif row["kind"] != "status":
            t(
                row["point_label"],
                max(left, min(xx(row["point"]) - 20, right - 40)),
                y - 15,
                40,
                8.5,
                True,
                color=MUTED,
                maxh=12,
                align=1,
            )
        for label, column_x, column_width, color in (
            (row["loss_label"], 411, 48, ORANGE if row["loss_share"] else MUTED),
            (
                row["worst_label"],
                464,
                48,
                ORANGE if row["min"] is not None and row["min"] < 0 else INK,
            ),
            (row["center_label"], 517, 48, INK),
        ):
            t(label, column_x, y - 5, column_width, 9, True, color, maxh=13, align=1)
    bottom = end + 18
    line(left, bottom, right, bottom, MUTED, 0.6)
    ticks = axis["ticks"]
    labels = axis["tick_labels"]
    # Dense ticks retain their gridline, while label packing uses alternate ticks.
    for i, (v, label) in enumerate(zip(ticks, labels, strict=False)):
        if len(ticks) > 6 and i % 2 and i != len(ticks) - 1:
            continue
        t(
            label,
            max(left, min(xx(v) - 17, right - 34)),
            bottom + 5,
            34,
            8.5,
            color=MUTED,
            maxh=12,
            align=1,
        )
    y = bottom + 23
    height = t(view["legend"], 30, y, 535, 8.5, color=MUTED, maxh=23)
    y += height + 4
    height = t(view["caption"], 30, y, 535, 8.5, color=MUTED, maxh=33)
    summary = view.get("comparison_summary")
    if summary:
        y += height + 4
        content = (
            summary["label"]
            + " · "
            + summary["text"]
            + " "
            + citation_text(summary.get("source_refs", []))
        )
        height = t(content, 30, y, 535, 8.5, maxh=33)
    return float(y + height)


def _risks(view: Data, p: Drawing, top: float) -> float:
    """Oordelen (O) uit de onderbouwing, met hun bronnen; een lacune als '[ontbreekt: …]'."""
    t, line = p.text, p.line
    t("VERANTWOORDING · Risico's en volgmomenten O", 30, top, 535, 10.5, True, BLUE, maxh=16)
    y = top + 23
    for label, x, w in (("Onderwerp", 30, 99), ("Oordeel met bronnen", 132, 433)):
        t(label, x, y, w, 8.5, True, MUTED, maxh=23)
    y += 15
    line(30, y - 3, 565, y - 3, LINE)
    for row in view["risks"]:
        detail = row["detail"] + " " + citation_text(row["source_refs"])
        height = max(text_height(p, row["name"], 99, bold=True), text_height(p, detail, 433)) + 5
        t(row["name"], 30, y, 99, 8.5, True, maxh=height)
        t(detail, 132, y, 433, 8.5, maxh=height)
        y += height
        line(30, y - 2, 565, y - 2, LINE, 0.5)
    return float(y)


def _source_label(row: Data) -> str:
    """Een losse bron: badge, markering en haar eigen regel."""
    item = row["items"][0]
    return str(row["badge"] + " [" + str(item["id"]) + "] " + item["title"])


def _kind_label(row: Data) -> str:
    """Een bronsoort met per herkomst (vet) haar bronmarkeringen. Een deel met meerdere
    markeringen noemt eerst wat ze delen: de vindplaats met '…' op de plek van het eigen
    stuk, en de datum. Harde spaties houden een markering bij haar eigen stuk en een datum
    bijeen."""
    groups = []
    for group in row["groups"]:
        parts = []
        for part in group["parts"]:
            date = part["date"].replace(" ", "\u00a0")
            items = "; ".join("[" + str(i["id"]) + "]\u00a0" + i["own"] for i in part["items"])
            if len(part["items"]) == 1:
                parts.append(items + " · " + date)
            else:
                shared = part["shared"] + " · " if part["shared"] else ""
                parts.append(shared + date + ": " + items)
        groups.append("<b>" + escape(group["title"]) + "</b>: " + escape(" | ".join(parts)))
    return "<b>" + escape(row["badge"] + " · " + row["title"]) + "</b> · " + " — ".join(groups)


def _sources(view: Data, p: Drawing, top: float) -> float:
    """Alle bronnen van het rapport: Evidence-herkomst (F), aannamebestand (F) en de
    vastgelegde vindplaats van elk oordeel (O), met publicatiedatum of 'onbekend'.

    AIMM: losse bronnen staan in twee kolommen. Een bronsoort met gedeelde herkomsten is één
    alinea over de volle breedte: elke herkomst één keer, met per bronmarkering de eigen
    vindplaats en datum; een padsegment dat markeringen delen staat er één keer.
    """
    t = p.text
    t("F/O · Bronnen en vindplaatsen", 30, top, 190, 10.5, True, maxh=16)
    t("… = het eigen stuk achter elke markering", 225, top + 2, 340, 8.5, color=MUTED, maxh=12)
    y = top + 20
    single = [(row, _source_label(row)) for row in view["sources_view"] if "items" in row]
    count = (len(single) + 1) // 2
    for row_index in range(count):
        selected = [
            (col, *single[col * count + row_index])
            for col in range(2)
            if col * count + row_index < len(single)
        ]
        height = max(text_height(p, label, 262) for _, _, label in selected) + 3
        for col, row, label in selected:
            x = 30 + col * 273
            t(label, x, y, 262, 8.5, color=MUTED, maxh=height)
            if row.get("url"):
                p.canvas.linkURL(
                    row["url"], (x, 842 - y - height, x + 262, 842 - y), relative=0, thickness=0
                )
        y += height
    for row in view["sources_view"]:
        if "groups" in row:
            y += t(_kind_label(row), 30, y, 535, 8.5, color=MUTED, maxh=1000, markup=True) + 3
    return float(y)


def _glossary(view: Data, p: Drawing, top: float) -> float:
    t = p.text
    t("Begrippen", 30, top, 535, 10.5, True, maxh=15)
    y = top + 20
    rows = view["glossary"]
    for index in range(0, len(rows), 2):
        selected = rows[index : index + 2]
        content = ["<b>" + escape(r["term"]) + "</b> " + escape(r["definition"]) for r in selected]
        heights = [
            t(value, 30, 0, 257, 8.5, maxh=1000, markup=True, measure=True) for value in content
        ]
        height = max(heights)
        for col, value in enumerate(content):
            t(value, 30 + col * 278, y, 257, 8.5, maxh=height, markup=True)
        y += height + 3
    return float(y)


def draw(c: Any, data: Data) -> None:
    """Teken pagina 5; eerst op een kladcanvas, zodat overloop niets half tekent."""
    view = data["audit_page"]["prepared"]
    _draw(scratch_canvas(), view)
    _draw(c, view)
