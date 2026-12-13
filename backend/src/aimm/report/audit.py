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
# Bronnen en begrippen delen pagina 5 met vier oordelen van 300 tekens; 7,5 pt is de rapportgrens.
SOURCE_SIZE = 7.5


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


def text_height(
    p: Drawing, value: str, width: float, *, bold: bool = False, size: float = 8.5
) -> float:
    return p.text(value, 30, 0, width, size, bold, maxh=1000, measure=True)


class _PaginaVolError(ValueError):
    """P. 5 past niet met oordelen en begrippen; die gaan naar een vervolgpagina."""


_VERVOLG = "Oordelen O, volgmoment M en begrippen staan op de vervolgpagina van p. 5."


def _source_ids(rows: list[Data]) -> list[int]:
    ids = [item["id"] for row in rows for item in row.get("items", [])]
    ids += [
        item["id"]
        for row in rows
        for group in row.get("groups", [])
        for part in group["parts"]
        for item in part["items"]
    ]
    return sorted(set(ids))


def _id_ranges(ids: list[int]) -> str:
    """[3]-[5] en [8]: aaneengesloten bronnummers als bereik."""
    ranges: list[list[int]] = []
    for nummer in ids:
        if ranges and nummer == ranges[-1][1] + 1:
            ranges[-1][1] = nummer
        else:
            ranges.append([nummer, nummer])
    return ", ".join(f"[{a}]" if a == b else f"[{a}]–[{b}]" for a, b in ranges)


def _split_sources(rows: list[Data], room: float) -> tuple[list[Data], list[Data]]:
    """Alle bronnen als ze passen; anders zoveel volledige bronnen (per rij van twee) als in
    `room` passen. De rest loopt door op een vervolgpagina, met haar eigen bronnummers."""
    draft = Drawing(scratch_canvas(), left_bound=30, right_bound=565, glyphs=GLYPHS)
    if _sources(rows, draft, 0, limit=room) <= room:
        return rows, []
    full = [row for row in rows if row.get("volledig")]
    other = [row for row in rows if not row.get("volledig")]
    for count in range(len(full) - len(full) % 2, 0, -2):
        if _sources(full[:count], draft, 0) <= room:
            return full[:count], full[count:] + other
    return [], rows


def _pen(c: Any) -> Drawing:
    return Drawing(
        c,
        prefix="Verantwoording",
        font="C",
        bold_font="CB",
        glyphs=GLYPHS,
        ink=INK,
        left_bound=30,
        right_bound=565,
    )


def _header(view: Data, p: Drawing, suffix: str = "") -> float:
    header_height = max(
        p.text(view["header_left"] + suffix, 30, 25, 365, 9, True, MUTED, maxh=33),
        p.text(view["header_right"], 407, 25, 158, 8.5, color=MUTED, maxh=22, align=2),
    )
    rule = 25 + header_height + 5
    p.line(30, rule, 565, rule, INK, 1)
    return rule


def _draw(c: Any, view: Data, *, vervolg: bool = False) -> list[Data]:
    """P. 5. Met `vervolg` staan oordelen en begrippen op de vervolgpagina, zodat
    alternatieven en voorbehouden onverkort op p. 5 passen; bronnen die er niet meer bij
    passen, lopen daar door. Geeft die doorlopende bronnen terug."""
    p = _pen(c)
    t, line, box = p.text, p.line, p.box
    y = _header(view, p) + 8
    title_height = t(
        view["headline_provenance"] + " · " + view["headline"], 30, y, 375, 18.5, True, maxh=45
    )
    subtitle_y = y + title_height + 4
    left_end = subtitle_y + t(view["subtitle"], 30, subtitle_y, 374, 9.5, color=MUTED, maxh=35)
    style = view["judgment_style"]
    box(423, y, 142, 43, style["background"], 6)
    t(view["action"], 433, y + 3, 122, 9.5, True, style["color"], maxh=13)
    t(
        view["weighted_label"],
        433,
        y + 18,
        122,
        17,
        True,
        style["color"],
        maxh=22,
        align=2,
        min_size=10,
    )
    norms_y = y + 46
    norms_height = t(view["norms_label"], 410, norms_y, 155, 8.5, color=MUTED, maxh=12, align=2)
    qual_y = norms_y + norms_height + 2
    right_end = qual_y + t(
        view["qualification"], 410, qual_y, 155, 8.5, color=MUTED, maxh=21, align=2
    )
    top = _alternatives(view, p, max(left_end, right_end) + 8)
    footnote = " ".join(view["footnotes"])
    footer_y = 837 - text_height(p, footnote, 510)
    # Meet bronnen en begrippen eerst; de oordelen krijgen alle overige paginaruimte.
    draft = Drawing(scratch_canvas(), left_bound=30, right_bound=565, glyphs=GLYPHS)
    sources_height = _sources(view["sources_view"], draft, 0)
    glossary_height = _glossary(view, draft, 0)
    risks_bottom = footer_y - 24 - sources_height - glossary_height
    top = _reservations(view, p, top + 7)
    sources: list[Data] = view["sources_view"]
    rest: list[Data] = []
    if vervolg:
        # Ruimte voor de bronnen tot boven de verwijsregel (twee regels) en de voetregel.
        sources, rest = _split_sources(sources, footer_y - 10 - 26 - (top + 7))
    else:
        top = _risks(view, p, top + 7, risks_bottom)
    if sources:
        top = _sources(sources, p, top + 7)
    if vervolg:
        verwijzing = _VERVOLG
        if rest:
            verwijzing = (
                f"Bronnen {_id_ranges(_source_ids(rest))} lopen door na p. 5, gevolgd door de "
                "oordelen O, het volgmoment M en de begrippen."
            )
        top += 4 + t(verwijzing, 30, top + 4, 535, 8.5, color=MUTED, maxh=24)
    else:
        top = _glossary(view, p, top + 7)
    if top + 10 > footer_y:
        if not vervolg:
            raise _PaginaVolError
        raise ValueError("Verantwoording: inhoud past niet op pagina.")
    line(30, footer_y - 5, 565, footer_y - 5)
    t(footnote, 30, footer_y, 510, 8.5, color=MUTED, maxh=51)
    t("5", 551, 827, 14, 8.5, color=MUTED, maxh=11, align=2)
    return rest


def _alternatives(view: Data, p: Drawing, top: float) -> float:
    t, line, box = p.text, p.line, p.box
    t("ALTERNATIEVEN · " + view["section_title"] + " F/M", 30, top, 535, 10.5, True, BLUE, maxh=16)
    line(30, top + 20, 565, top + 20)
    for label, label_x, column_width in (
        ("gewicht / verliesfrequentie", 400, 64),
        ("slechtste geval", 464, 48),
        ("gemiddeld / gewogen", 517, 48),
    ):
        t(label, label_x, top + 20, column_width, 8.5, color=MUTED, maxh=45, align=1)
    axis = view["axis"]
    left, right = 167, 396

    def xx(value: float) -> float:
        return float(left + (value - axis["low"]) / (axis["high"] - axis["low"]) * (right - left))

    rows = view["rows"]
    # Vanaf zeven rijen een compacte rij (naam en basis op 7,5 pt) onder de kolomkoppen
    # (twee regels, tot 41 pt), zodat voorbehouden en bronnen op dezelfde pagina passen.
    compact = len(rows) > 6
    first = top + (52 if compact else 67)
    pitch = 21 if compact else 33
    row_size = 7.5 if compact else 8.5
    stock_label = rows[0]["provenance"] + " · " + rows[0]["label"]
    stock_height = t(stock_label, 30, 0, 134, 8.5, True, maxh=68, min_size=7.5, measure=True)
    stock_raise = min(12.0, max(0.0, stock_height - 10.2))
    stock_extra = max(0.0, stock_height - stock_raise - 18)
    end = first + (len(rows) - 1) * pitch + stock_extra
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
        y = first + i * pitch + (stock_extra if i else 0)
        label = row["provenance"] + " · " + row["label"]
        label_top = y - 8 - (stock_raise if i == 0 else 0)
        if i == 0:
            height = t(label, 30, label_top, 134, 8.5, True, maxh=68, min_size=7.5)
        else:
            height = t(label, 30, label_top, 130, row_size, True, maxh=row_size + 2.5)
        basis_top = max(y + (3 if compact else 6), label_top + height + (1 if compact else 3.8))
        t(row["basis_label"], 30, basis_top, 130, row_size, color=MUTED, maxh=row_size + 2.5)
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
            t(
                row["status"],
                left,
                y - 5,
                right - left,
                8.5,
                color=MUTED,
                maxh=12 if compact else 22,
            )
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
                    marker,
                    width,
                    left,
                    right,
                    [xx(view["required_return"])],
                    occupied,
                    canvas=p.canvas,
                    label=label,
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


def _reservations(view: Data, p: Drawing, top: float) -> float:
    """Eén lijst voorbehouden, al ingekort; de volledige lijst staat in Analyse."""
    rows = view.get("reservations") or []
    if not rows:
        return top
    t = p.text
    t("VERANTWOORDING · Voorbehouden", 30, top, 535, 10.5, True, BLUE, maxh=16)
    y = top + 17
    for row in rows:
        y += t(row, 30, y, 535, 7.5, maxh=text_height(p, row, 535, size=7.5)) + 1
    more = view.get("reservations_more")
    if more:
        y += t(more, 30, y, 535, 7.5, color=MUTED, maxh=10) + 2
    return float(y)


def _risks(view: Data, p: Drawing, top: float, bottom: float) -> float:
    """Volledige oordelen en voorbehouden; alleen bij een volle pagina op zinsgrenzen inkorten."""
    p.text("VERANTWOORDING · Oordelen O en volgmoment M", 30, top, 535, 10.5, True, BLUE, maxh=16)
    entries = []
    for row in view["risks"]:
        label = "<b>" + escape(row["name"] + (" M" if row["signal"] == "M" else "")) + "</b> "
        content = label + escape(row["detail"] + " " + citation_text(row["source_refs"]))
        fallback = label + "De volledige toelichting past niet op deze pagina."
        entries.append((content, fallback))
    top += 17
    ends = []
    # Elke kolom gebruikt haar eigen hoogte, zonder ruimte te verliezen aan de andere kolom.
    for col in range(2):
        column = entries[col::2]
        if not column:
            continue
        heights = [
            p.text(content, 30, 0, 262, 7.5, maxh=10000, measure=True, markup=True)
            for content, _ in column
        ]
        limits = [
            min(height, p.text(fallback, 30, 0, 262, 7.5, maxh=10000, measure=True, markup=True))
            for height, (_, fallback) in zip(heights, column, strict=True)
        ]
        gap = 3.0 if sum(heights) + 3 * len(column) <= bottom - top else 1.5
        remaining = max(0, bottom - top - gap * len(column) - sum(limits))
        # Reserveer eerst een leesbare kop met uitleg voor elk item. Besteed de rest aan
        # hele alinea's, de kortste eerst. Daarna delen overlopende alinea's de ruimte
        # die hun daadwerkelijk passende zinnen gebruiken.
        for i in sorted(range(len(column)), key=heights.__getitem__):
            extra = heights[i] - limits[i]
            if extra <= remaining:
                limits[i] = heights[i]
                remaining -= extra
        for i, (content, fallback) in enumerate(column):
            if limits[i] < heights[i]:
                used = p.text(
                    content,
                    30,
                    0,
                    262,
                    7.5,
                    maxh=limits[i] + remaining,
                    measure=True,
                    markup=True,
                    fallback=fallback,
                )
                remaining += limits[i] - used
                limits[i] = used
        cursor = top
        for (content, fallback), limit in zip(column, limits, strict=True):
            cursor += (
                p.text(
                    content,
                    30 + col * 273,
                    cursor,
                    262,
                    7.5,
                    maxh=limit,
                    markup=True,
                    fallback=fallback,
                )
                + gap
            )
        ends.append(cursor)
    return max(ends, default=top)


def _source_label(row: Data) -> str:
    """Een losse bron: badge, markering en haar eigen regel."""
    item = row["items"][0]
    return str(row["badge"] + " [" + str(item["id"]) + "] " + item["title"])


def _kind_label(row: Data) -> str:
    """Een bronsoort met per herkomst (vet) haar bronmarkeringen per datum. Harde spaties
    houden een markering bij haar eigen stuk en een datum bijeen."""
    groups = []
    for group in row["groups"]:
        parts = []
        for part in group["parts"]:
            date = part["date"].replace(" ", "\u00a0")
            items = "; ".join("[" + str(i["id"]) + "]\u00a0" + i["own"] for i in part["items"])
            parts.append(items + " · " + date if len(part["items"]) == 1 else date + ": " + items)
        groups.append("<b>" + escape(group["title"]) + "</b>: " + escape(" | ".join(parts)))
    return "<b>" + escape(row["badge"] + " · " + row["title"]) + "</b> · " + " — ".join(groups)


def _sources(
    rows: list[Data],
    p: Drawing,
    top: float,
    title: str = "F/O · Bronnen en vindplaatsen",
    *,
    limit: float = 680,
) -> float:
    """Alle bronnen van het rapport: Evidence-herkomst (F), aannamebestand (F) en de
    vastgelegde vindplaats van elk oordeel (O), met publicatiedatum of 'onbekend'.

    AIMM: losse bronnen, zoals één Evidence-herkomst, staan in twee kolommen. Het
    aannamebestand is één alinea over de volle breedte, met per bronmarkering de eigen
    vindplaats en datum.
    """
    t = p.text
    t(title, 30, top, 535, 10.5, True, maxh=16)
    y = top + 20
    single = [
        (row, _source_label(row)) for row in rows if "items" in row and not row.get("volledig")
    ]
    count = (len(single) + 1) // 2
    # Losse bronnen en bronsoorten houden hun eigen hoogte; een lange volledige bron mag ze
    # niet wegdrukken en wordt zo nodig ingekort tot de ruimte die erboven overblijft.
    reserve = sum(
        max(
            text_height(p, single[col * count + index][1], 262, size=SOURCE_SIZE)
            for col in range(2)
            if col * count + index < len(single)
        )
        + 3
        for index in range(count)
    ) + sum(
        t(_kind_label(row), 30, 0, 535, SOURCE_SIZE, maxh=1000, markup=True, measure=True) + 3
        for row in rows
        if "groups" in row
    )
    # Volledige bronnen staan onverkort in twee kolommen; een losse laatste bron krijgt de
    # volle breedte. Elke rij schuift door met haar hoogste titel. Alleen een rij die zelf
    # niet meer in de overgebleven ruimte past, wordt daartoe ingekort.
    full = [_source_label(row) for row in rows if row.get("volledig")]
    line = text_height(p, "x", 535, size=SOURCE_SIZE)
    for index in range(0, len(full), 2):
        pair = full[index : index + 2]
        width = 262 if len(pair) == 2 else 535
        room = limit - y - reserve - 3
        natural = max(text_height(p, label, width, size=SOURCE_SIZE) for label in pair)
        cap = max(line, room) if natural > room else 10000
        heights = [
            t(label, 30 + col * 273, y, width, SOURCE_SIZE, color=MUTED, maxh=cap)
            for col, label in enumerate(pair)
        ]
        y += max(heights) + 3
    # Bronnen delen de resterende ruimte; onder `limit` (p. 5: 680) blijven begrippen en
    # voetregel vrij.
    remaining = count + sum("groups" in row for row in rows)
    for row_index in range(count):
        selected = [
            (col, *single[col * count + row_index])
            for col in range(2)
            if col * count + row_index < len(single)
        ]
        height = min(
            max(text_height(p, label, 262, size=SOURCE_SIZE) for _, _, label in selected) + 3,
            max(0, (limit - y) / remaining),
        )
        for col, row, label in selected:
            x = 30 + col * 273
            t(label, x, y, 262, SOURCE_SIZE, color=MUTED, maxh=max(0, height - 3))
            if row.get("url"):
                p.canvas.linkURL(
                    row["url"], (x, 842 - y - height, x + 262, 842 - y), relative=0, thickness=0
                )
        y += height
        remaining -= 1
    for row in rows:
        if "groups" in row:
            y += (
                t(
                    _kind_label(row),
                    30,
                    y,
                    535,
                    SOURCE_SIZE,
                    color=MUTED,
                    maxh=max(0, (limit - y) / remaining - 3),
                    markup=True,
                )
                + 3
            )
            remaining -= 1
    return float(y)


def _glossary(view: Data, p: Drawing, top: float) -> float:
    p.text("Begrippen", 30, top, 535, 10.5, True, maxh=15)
    entries = [(r["term"], r["definition"]) for r in view["glossary"]]
    return _two_columns(p, top + 17, entries, size=SOURCE_SIZE)


def _two_columns(
    p: Drawing,
    top: float,
    entries: list[tuple[str, str]],
    *,
    size: float = 8.5,
) -> float:
    """Iedere rij schuift door met de hoogte van haar langste alinea."""
    for index in range(0, len(entries), 2):
        heights = []
        for col, (label, detail) in enumerate(entries[index : index + 2]):
            content = "<b>" + escape(label) + "</b> " + escape(detail)
            height = p.text(
                content,
                30 + col * 273,
                top,
                262,
                size,
                maxh=30,
                markup=True,
            )
            heights.append(height)
        top += max(heights) + 3
    return top


def draw(c: Any, data: Data) -> Data | None:
    """Teken pagina 5; eerst op een kladcanvas, zodat overloop niets half tekent. Past p. 5
    niet, dan een vervolg (`draw_vervolg`) met de doorlopende bronnen."""
    view = data["audit_page"]["prepared"]
    try:
        _draw(scratch_canvas(), view)
    except _PaginaVolError:
        _draw(scratch_canvas(), view, vervolg=True)
        return {"sources": _draw(c, view, vervolg=True)}
    _draw(c, view)
    return None


_VERVOLG_ONDER = 800.0


def draw_vervolg(c: Any, data: Data, first: int, vervolg: Data) -> int:
    """AIMM: vervolgpagina's van p. 5, zoals het kasbuffervervolg. Eerst de doorlopende
    bronnen met hun eigen bronnummers, zoveel pagina's als nodig; daarna de volledige
    oordelen, het volgmoment en de begrippen. Geeft het aantal getekende pagina's terug."""
    view = data["audit_page"]["prepared"]
    draft = Drawing(scratch_canvas(), left_bound=30, right_bound=565, glyphs=GLYPHS)
    glossary = _glossary(view, draft, 0)
    oordelen = _risks(view, draft, 0, 10000) + 7 + glossary
    rest: list[Data] = vervolg["sources"]
    number = first
    while True:
        c.bookmarkPage("report-page-" + str(number))
        p = _pen(c)
        start = _header(view, p, f" · vervolg van p. {5 if number == first else number - 1}")
        top = start + 10
        if rest:
            here, rest = _split_sources(rest, _VERVOLG_ONDER - 30 - top)
            if not here:  # een bron hoger dan een pagina: ingekort, met een opmaakregel
                here, rest = rest[:1], rest[1:]
            title = "F/O · Bronnen en vindplaatsen (vervolg)"
            top = 7 + _sources(here, p, top, title, limit=_VERVOLG_ONDER)
        laatste = not rest and (top + oordelen <= _VERVOLG_ONDER or top == start + 10)
        if laatste:
            top = _risks(view, p, top, _VERVOLG_ONDER - 7 - glossary)
            top = _glossary(view, p, top + 7)
            if top > _VERVOLG_ONDER + 10:
                raise ValueError("Verantwoording vervolg: inhoud past niet op pagina.")
        else:
            p.text(f"Vervolg op p. {number + 1}.", 30, top + 4, 535, 8.5, color=MUTED, maxh=12)
        p.text(str(number), 545, 827, 20, 8.5, color=MUTED, maxh=11, align=2)
        c.showPage()
        number += 1
        if laatste:
            return number - first


def draw_opmaak(c: Any, data: Data, first: int, regels: list[str]) -> int:
    """Bugfix keten-zonder-weigering, regel 3: elke inkorting, elk weggelaten bronnummer en
    elke overlap als regel van de verantwoording, op vervolgpagina's na de laatste pagina.
    Geeft het aantal getekende pagina's terug."""
    view = data["audit_page"]["prepared"]
    number, rest = first, list(regels)
    while rest:
        c.bookmarkPage("report-page-" + str(number))
        p = _pen(c)
        top = _header(view, p, " · opmaak") + 10
        top += p.text("VERANTWOORDING · Opmaak", 30, top, 535, 10.5, True, BLUE, maxh=16) + 4
        while rest:
            height = text_height(p, rest[0], 535, size=SOURCE_SIZE)
            if top + height > _VERVOLG_ONDER and top > 100:
                break
            top += p.text(rest.pop(0), 30, top, 535, SOURCE_SIZE, color=MUTED, maxh=height) + 2
        p.text(str(number), 545, 827, 20, 8.5, color=MUTED, maxh=11, align=2)
        c.showPage()
        number += 1
    return number - first
