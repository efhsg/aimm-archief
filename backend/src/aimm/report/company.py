"""Pagina 4, het bedrijf (layout fundamentals) uit voorbereide sectorgegevens.

Geport uit aandeel 3.57.2: company_layout.py (draw, _scorecard, _growth, _conversion, _facts),
company_page.py (exporteert draw) en model_display.py (scenario_color).
Alleen layout fundamentals; lege reeksen en blokken tonen een lacune. AIMM-toevoegingen:
_source_rows, de bronnen per boekjaar en waarde onder de onderste blokken, en de kasblokken
_cash_bridge (jaarbrug J1) en _cash_buffer (kasbuffer per jaar) uit het Basispad van de run, met
draw_buffer_pages voor de kasbufferrijen en de kasbrugverklaring die niet op p. 4 passen
(vervolgpagina's na p. 5).
"""

# ruff: noqa: PLR0912, PLR0913, PLR0915, PLR0917, RUF001 — letterlijke handoffgeometrie met Nederlandse typografie

import math
from collections.abc import Callable
from typing import Any

from aimm.report.canvas import (
    SCENARIO_COLORS,
    Drawing,
    glyph_width,
    meld_opmaak,
    stringWidth,
    ticks,
)
from aimm.report.text import citation_text, display_date, labelled_text
from aimm.report.text import plain_text as plain

type Data = dict[str, Any]
type TextFn = Callable[..., float]
type LineFn = Callable[..., None]
type BoxFn = Callable[..., None]

INK = "#1B2430"
MUTED = "#5B6573"
LINE = "#D5DAE0"
BLUE = "#1F5FA8"
HISTORY = "#5B6573"
COMPANION = "#AEB6C1"
STRESS = "#A44E0D"
GLYPHS = "−→←≈≥≤"
STATUS = {
    "sterk": ("Sterk", "#EEF3F9", "#17487F"),
    "gemengd": ("Gemengd", "#F0F2F4", "#3D4652"),
    "let_op": ("Let op", "#FDF0E3", "#8A410B"),
}

# model_display.py; het scenariopalet staat in canvas.SCENARIO_COLORS.
TYPE_COLORS = {
    **SCENARIO_COLORS,
    "stress": SCENARIO_COLORS["negatief"],
    "herstel": "#6250D6",
}
SCENARIO_TYPES = {
    "Negatief": "negatief",
    "Bescheiden tegenvaller": "tegenvaller",
    "Basis": "basis",
    "Positief": "positief",
}


def scenario_color(name: str) -> str:
    """Accept a canonical scenario name or its validated display type."""
    return TYPE_COLORS[SCENARIO_TYPES.get(name, name)]


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError("Het bedrijf: " + message)


def number(value: float | None, metric: Data) -> str:
    if value is None:
        return "n.v.t."
    precision = metric.get("decimals", 1)
    result = f"{value * 100 if metric['format'] == 'pct' else value:.{precision}f}".replace(
        ".", ","
    )
    return result + ("%" if metric["format"] == "pct" else "")


def value(value_: float | None, metric: Data) -> str:
    return number(value_, metric) + (" " + metric["unit"] if metric["format"] != "pct" else "")


def draw(c: Any, data: Data) -> Data | None:
    """Teken p. 4; geeft de kasbufferrijen voor de vervolgpagina's terug, of None."""
    cp = data["company_page"]
    x = 36
    w = 523
    pen = Drawing(c, prefix="Het bedrijf", normalizer=plain, glyphs=GLYPHS)
    text, line, box = pen.text, pen.line, pen.box
    c.saveState()
    header_height = text(
        data["company"] + " · het bedrijf", x, 30, 298, 10.5, True, MUTED, maxh=42, min_size=8.5
    )
    header_shift = max(0.0, header_height - 15)
    money = data["currency"] + " " + f"{data['cover']['price']:.2f}".replace(".", ",")
    money += " " + citation_text(data["cover"].get("price_refs", []))
    text(
        display_date(data["as_of"]) + " · koers " + money,
        341,
        30,
        218,
        9.5,
        color=MUTED,
        maxh=15,
        align=2,
    )
    line(x, 51 + header_shift, x + w, 51 + header_shift, INK, 1.4)
    headline_top = 62 + header_shift
    headlineh = text(cp["headline"], x, headline_top, w, 19.5, True, maxh=67, min_size=8.5)
    summary_top = max(100 + header_shift, headline_top + headlineh + 4)
    # AIMM: de samenvatting draagt ook omzetblootstelling en deeloordelen (O) met hun
    # bronmarkeringen; lange teksten lopen over regels en de inhoud eronder schuift mee.
    summaryh = text(cp["summary"], x, summary_top, w, 9.8, maxh=110, min_size=8.5)
    row2 = max(132, summary_top + summaryh + 4)
    cards = cp.get("scorecard") or []
    if cards:
        _scorecard(cards, row2, text, box)
        score_height = 52 * math.ceil(len(cards) / 3) + 9 * (math.ceil(len(cards) / 3) - 1)
        row2 += score_height + 10
    growth = cp["growth"]
    growth_empty = not growth["history"] and not growth["forecast"]
    facts_empty = not cp.get("conversion") and not cp["vulnerability"]["items"]
    growth_height = 254.0
    facts_height = 254.0
    if growth_empty:
        growth_height = 52 + text(growth["missing"], 48, 0, 233, 9.5, maxh=1000, measure=True)
    if facts_empty:
        facts_height = 52 + text(
            cp["vulnerability"]["note"], 314, 0, 233, 8.7, maxh=1000, measure=True
        )
    row3 = row2 + max(growth_height, facts_height) + 11
    cash_height = 196.0
    bridge = cp["cash_bridge"]
    if not bridge.get("comparison", bridge["rows"]):
        rows = cp["cash_buffer"]["rows"]
        if rows:
            buffer = cp["cash_buffer"]
            layout = buffer_layout(rows)[0]
            title_height = text(
                labelled_text(buffer["title"]), 343, 0, 204, 11.1, True, maxh=28, measure=True
            )
            period_height = text(buffer["period"], 343, 0, 204, 8.5, maxh=22, measure=True)
            cash_height = min(
                196,
                31
                + title_height
                + period_height
                + layout["lead"]
                + _buffer_height(rows, layout, 15 - layout["lead"]),
            )
        else:
            bridge_note = text(bridge["note"], 48, 0, 262, 8.5, maxh=1000, measure=True)
            buffer_note = text(cp["cash_buffer"]["note"], 343, 0, 204, 9.5, maxh=1000, measure=True)
            cash_height = min(196, max(44 + bridge_note, 61 + buffer_note))
    explanation = bridge.get("explanation") or ""
    explanation_text = " · ".join(
        tekst
        for tekst in (
            bridge.get("resultaat") or "",
            "Verklaring kasbrug: " + explanation if explanation else "",
        )
        if tekst
    )
    sources_height = (
        _source_rows(cp["growth"], 0, 1e6, text, line, box, measure=True) + 9
        if cp["growth"].get("source_rows")
        else 0.0
    )
    # AIMM: past de verklaring van de kasbrug met de bronnen per boekjaar niet op p. 4, dan
    # staat ze volledig op een vervolgpagina na p. 5 en hier alleen de verwijzing.
    moved: str | None = None
    explanation_height, full_height = _explanation_height(explanation_text, cash_height, text)
    if explanation_text and row3 + full_height + sources_height > 784:
        moved = explanation_text
        explanation_text = " · ".join(
            tekst
            for tekst in (
                bridge.get("resultaat") or "",
                "Verklaring kasbrug: zie het vervolg na p. 5.",
            )
            if tekst
        )
        explanation_height, full_height = _explanation_height(explanation_text, cash_height, text)
    cash_height = full_height
    if row3 + cash_height > 784:  # opmaak weigert nooit: de blokken lopen over de voetregel
        meld_opmaak(
            c, "kasbrug en kasbuffer met overlap", "de blokken lopen door over de voetregel"
        )
    box(36, row2, 257, growth_height, border=LINE)
    box(302, row2, 257, facts_height, border=LINE)
    _growth(cp["growth"], row2, text, line, box)
    if cp.get("conversion"):
        _conversion(cp["conversion"], row2, text, line, box)
    else:
        _facts(cp["vulnerability"], 302, row2, 257, facts_height, text, line, box)
    box(36, row3, 286, cash_height, border=LINE)
    box(331, row3, 228, cash_height, border=LINE)
    _cash_bridge(bridge, row3, text, line, box, height=cash_height, canvas=c)
    rest = _cash_buffer(cp["cash_buffer"], row3, text, line)
    if moved:
        rest = {**(rest or {"rows": []}), "explanation": moved}
    if explanation_text:
        box(36, row3 + 196, 523, cash_height - 196, border=LINE)
        text(explanation_text, 48, row3 + 202, 499, 8.5, maxh=explanation_height)
    if cp["growth"].get("source_rows"):
        _source_rows(cp["growth"], row3 + cash_height + 9, 784, text, line, box, canvas=c)
    line(x, 789, x + w, 789)
    history = cp["growth"]["history"]
    last = history[-1]["period_end"] if history else None
    foot = (
        (
            "Historie: volledige boekjaren t/m " + display_date(last)
            if last
            else "Nog geen historie: het gekoppelde snapshot bevat geen kerncijfers"
        )
        + ". "
        + (f"Basis: {cp['revenue_period']}. " if cp.get("revenue_period") else "")
        + "Model vanaf "
        + display_date(data["as_of"])
        + ". "
        + data.get("cover", {}).get("cashflow_definition", "")
        + " "
        + cp["cash_note"]
        + " Kwaliteitsoordelen zijn interpretatie. Bronnen: p. 5."
    )
    text(foot, x, 795, w - 15, 8.5, color=MUTED, maxh=34)
    text("4", 545, 819, 14, 9, color=MUTED, maxh=12, align=2)
    c.restoreState()
    return rest


def _explanation_height(explanation: str, base: float, text: TextFn) -> tuple[float, float]:
    """Hoogte van de kasbrugverklaring en van het kasblok met die verklaring eronder."""
    if not explanation:
        return 0.0, base
    height = text(explanation, 48, 0, 499, 8.5, maxh=10000, measure=True)
    return height, max(base, 196 + 12 + height)


def _scorecard(cards: list[Data], start: float, text: TextFn, box: BoxFn) -> None:
    cw = (523 - 14) / 3
    for i, card in enumerate(cards):
        x = 36 + (i % 3) * (cw + 7)
        top = start + (i // 3) * 61
        box(x, top, cw, 52, border=LINE)
        label, bg, fg = STATUS[card["status"]]
        chipw = math.ceil(stringWidth(label, "CB", 8.5)) + 12
        box(x + cw - chipw - 8, top + 8, chipw, 14, bg, 7)
        text(label, x + cw - chipw - 3, top + 10, chipw - 10, 8.5, True, fg, maxh=12, align=1)
        text(card["name"], x + 9, top + 8, cw - chipw - 24, 9.6, True, maxh=14)
        text(
            card["why"]
            + (" " + citation_text(card.get("source_refs", [])) if card.get("source_refs") else ""),
            x + 9,
            top + 27,
            cw - 18,
            8.5,
            color=MUTED,
            maxh=22,
        )


def _growth(g: Data, top: float, text: TextFn, line: LineFn, box: BoxFn) -> None:
    x = 48
    w = 233
    text(labelled_text(g["title"]), x, top + 12, w, 11.1, True, maxh=28)
    if not g["history"] and not g["forecast"]:
        text(
            g.get("missing", "Nog geen kerncijfers: de analyse bevat geen reeks."),
            x,
            top + 40,
            w,
            9.5,
            color=MUTED,
            maxh=50,
        )
        return
    refs = sorted({n for h in g["history"] for n in h.get("source_refs", [])})
    text(
        g["primary"]["unit"] + " · kleur = model, grijs = historie " + citation_text(refs),
        x,
        top + 43,
        w,
        8.5,
        color=MUTED,
        maxh=12,
    )
    records = [dict(h, model=False, label=h["period"]) for h in g["history"]] + [
        dict(f, model=True, label=f["period"]) for f in g["forecast"]
    ]
    primary = dict(g["primary"])
    secondary = dict(g["secondary"])
    companion = g.get("companion")
    if "decimals" in g:
        primary["decimals"] = g["decimals"]
    if "secondary_decimals" in g:
        secondary["decimals"] = g["secondary_decimals"]
    values = [r["value"] for r in records]
    if companion:
        values.extend(r["companion"] for r in records)
    if g.get("show_band"):
        values.extend(v for f in g["forecast"] for v in (f["low"], f["high"]))
    lo, hi, grid = ticks(values)
    left = x + 23
    right = x + w
    charttop = top + 69
    bottom = top + 156

    def yy(v: float) -> float:
        return bottom - (v - lo) / (hi - lo) * (bottom - charttop)

    for v in grid:
        y = yy(v)
        line(left, y, right, y, "#E2E6EB", 0.4)
        text(
            number(v, dict(format=primary["format"], decimals=0)),
            x - 7,
            y - 4,
            26,
            8.5,
            color=MUTED,
            maxh=12,
            align=2,
        )
    line(left, yy(0), right, yy(0), "#8592A0", 0.8)
    step = (right - left) / len(records)
    split = left + len(g["history"]) * step
    line(split, charttop - 2, split, bottom + 39, "#8592A0", 0.7, [3, 2])
    annotations = {r["period_index"]: r["text"] for r in g.get("annotations", [])}
    for i, row in enumerate(records):
        center = left + (i + 0.5) * step
        zero = yy(0)
        bw = min(12, (step - 5) / (2 if companion else 1))
        specs = [
            (
                "value",
                scenario_color(g["scenario_type"]) if row["model"] else HISTORY,
                -bw / 2 - 1 if companion else 0,
            )
        ]
        if companion:
            specs.append(
                (
                    "companion",
                    scenario_color(g["scenario_type"]) if row["model"] else COMPANION,
                    bw / 2 + 1,
                )
            )
        for key, color, offset in specs:
            y = yy(row[key])
            outline = row["model"] and key == "companion"
            box(
                center + offset - bw / 2,
                min(zero, y),
                bw,
                max(0.01, abs(y - zero)),
                "#FFFFFF" if outline else color,
                1,
                border=color if outline else None,
            )
        if row["model"] and g.get("show_band"):
            a, b = yy(row["low"]), yy(row["high"])
            line(center, a, center, b, INK, 0.8)
            line(center - 2, a, center + 2, a, INK, 0.8)
            line(center - 2, b, center + 2, b, INK, 0.8)
        text(row["label"], center - step / 2, bottom + 5, step, 8.5, True, maxh=22, align=1)
        text(
            number(row["secondary"], secondary),
            center - step / 2,
            bottom + 25,
            step,
            8.5,
            True,
            STRESS if secondary.get("kind") == "ratio" else INK,
            maxh=12,
            align=1,
        )
        if row["model"] and row["period_index"] in annotations:
            text(
                annotations[row["period_index"]],
                center - step / 2,
                charttop - 14,
                step,
                8.5,
                color=MUTED,
                maxh=12,
                align=1,
            )
    if "reference_history" in g:
        ref = g["history"][g["reference_history"]]
        line(split, yy(ref["value"]), right, yy(ref["value"]), BLUE, 0.7, [2, 2])
    legend = [(g["primary"]["label"], scenario_color(g["scenario_type"]))]
    if companion:
        legend.append((companion["label"], scenario_color(g["scenario_type"])))
    for i, (label, color) in enumerate(legend):
        legend_left = x + i * 121
        box(
            legend_left,
            top + 205,
            8,
            8,
            "#FFFFFF" if i else color,
            1,
            border=color if i else None,
        )
        text(label, legend_left + 12, top + 203, 109, 8.5, color=MUTED, maxh=22)
    caption = (
        "% = " + companion["label"] + " / " + g["primary"]["label"]
        if companion and secondary.get("kind") == "ratio"
        else secondary["label"] + " · " + secondary["unit"]
    )
    text(caption, x, top + 189, w, 8.5, color=MUTED, maxh=12)
    text(g.get("interpretation") or g.get("note"), x, top + 228, w, 8.7, maxh=24)


def _source_rows(
    g: Data,
    top: float,
    limit: float,
    text: TextFn,
    line: LineFn,
    box: BoxFn,
    *,
    measure: bool = False,
    canvas: Any = None,
) -> float:
    """AIMM: per boekjaar en per waarde alle bronnummers; een cel mag meerdere regels
    beslaan. Rijen die niet boven `limit` passen, vervallen met een opmaakregel. Geeft de
    hoogte van het blok; `measure` tekent niets."""
    x = 48
    w = 499
    colw = (w - 70) / 2
    cols = ((x, 66.0), (x + 70, colw - 6), (x + 70 + colw, colw - 6))
    title = labelled_text({"label": "F", "text": "Bronnen per boekjaar"})
    th = text(title, x, top + 10, w, 11.1, True, maxh=28, measure=True)
    rows = []
    cursor = top + 31 + th
    for row in g["source_rows"]:
        cells = (
            row["period"],
            citation_text(row["primary_refs"]) or "–",
            citation_text(row["secondary_refs"]) or "–",
        )
        room = limit - 6 - cursor
        if room <= 0:
            meld_opmaak(canvas, "Bronnen per boekjaar ingekort", " · ".join(cells))
            continue
        height = max(
            text(cell, left, cursor, width, 8.5, maxh=room, measure=True)
            for (left, width), cell in zip(cols, cells, strict=True)
        )
        rows.append((cursor, height, cells))
        cursor += height + 5
    if measure:
        return cursor + 1 - top
    box(36, top, 523, cursor + 1 - top, border=LINE)
    text(title, x, top + 10, w, 11.1, True, maxh=28)
    for (left, width), label in zip(
        cols, ("Boekjaar", g["primary"]["label"], g["secondary"]["label"]), strict=True
    ):
        text(label, left, top + 16 + th, width, 8.5, True, MUTED, maxh=12)
    for y, height, cells in rows:
        line(x, y - 3, x + w, y - 3, "#E2E6EB", 0.4)
        for (left, width), cell in zip(cols, cells, strict=True):
            text(cell, left, y, width, 8.5, maxh=height)
    return cursor + 1 - top


def _conversion(conv: Data, top: float, text: TextFn, line: LineFn, box: BoxFn) -> None:
    x = 314
    w = 233
    text(labelled_text(conv["title"]), x, top + 12, w, 11.1, True, maxh=28)
    text(
        conv["numerator"]["label"] + " als % van " + conv["denominator"]["label"] + " · model",
        x,
        top + 43,
        w,
        8.5,
        color=MUTED,
        maxh=22,
    )
    periods = conv["periods"]
    series = conv["series"]
    if not periods:
        text(
            conv.get("limitation", "Geen volledige modelperiode binnen de horizon."),
            x,
            top + 89,
            w,
            9.5,
            color=MUTED,
            maxh=50,
        )
        return
    vals = [v for s in series for v in s["values"] if v is not None]
    lo, hi, grid = ticks(vals or [0])
    left = x + 28
    right = x + w
    charttop = top + 76
    bottom = top + 160

    def yy(v: float) -> float:
        return bottom - (v - lo) / (hi - lo) * (bottom - charttop)

    for v in grid:
        y = yy(v)
        line(left, y, right, y, "#E2E6EB", 0.45)
        text(
            number(v, dict(format="pct", decimals=0)),
            x - 6,
            y - 4,
            30,
            8.5,
            color=MUTED,
            maxh=12,
            align=2,
        )
    line(left, yy(0), right, yy(0), "#8592A0", 0.8)
    step = (right - left) / len(periods)
    bw = min(16, (step - 5) / len(series))
    for i, period in enumerate(periods):
        start = left + i * step + (step - len(series) * bw - 2 * (len(series) - 1)) / 2
        for j, s in enumerate(series):
            v = s["values"][i]
            if v is None:
                continue
            y = yy(v)
            zero = yy(0)
            cx = start + j * (bw + 2)
            box(
                cx,
                min(y, zero),
                bw,
                max(0.01, abs(y - zero)),
                scenario_color(s["scenario_type"] or s["ref"]),
                1,
            )
            if s["ref"] == "Basis":
                text(
                    number(v, dict(format="pct", decimals=0)),
                    cx - 5,
                    min(y, zero) - 15,
                    bw + 10,
                    8.5,
                    True,
                    maxh=12,
                    align=1,
                )
        text(period["label"], left + i * step, bottom + 5, step, 8.5, True, maxh=22, align=1)
    for i, s in enumerate(series):
        legend_left = x + i * 121
        box(legend_left, top + 192, 8, 8, scenario_color(s["scenario_type"] or s["ref"]), 1)
        text(s["label"], legend_left + 12, top + 190, 109, 8.5, color=MUTED, maxh=12)
    legend = ""
    if any(v is None for s in series for v in s["values"]):
        legend = "n.v.t. bij verlies"
    j1 = conv.get("j1")
    if j1:
        legend += (
            (" · " if legend else "")
            + j1.get("label", "J1")
            + " vanaf "
            + display_date(j1["start"])
        )
    text(legend, x, top + 205, w, 8.5, color=MUTED, maxh=12)
    text(conv["note"], x, top + 224, w, 8.7, maxh=27)


_KIND_COLORS = {
    "available": BLUE,
    "debt": "#8B95A3",
    "commitment": STRESS,
    "contingent": STRESS,
    "restricted": "#D5DAE0",
    "risk": STRESS,
}


def _facts(
    block: Data,
    x: float,
    top: float,
    w: float,
    h: float,
    text: TextFn,
    line: LineFn,
    box: BoxFn,
) -> None:
    inner = x + 12
    iw = w - 24
    titleh = text(labelled_text(block["title"]), inner, top + 12, iw, 11.1, True, maxh=28)
    items = block["items"]
    mode = block.get("mode", "bars")
    shared = len({(item["unit"], item["format"]) for item in items}) == 1
    unit = (items[0]["unit"] + " · ") if shared and items[0]["format"] != "pct" else ""
    if not items:
        text(block["note"], inner, top + 18 + titleh, iw, 8.7, color=MUTED, maxh=h - titleh - 24)
        return
    ph = text(
        unit + block["period"] + " " + citation_text(block.get("source_refs", [])),
        inner,
        top + 17 + titleh,
        iw,
        8.5,
        color=MUTED,
        maxh=22,
    )
    start = top + 24 + titleh + ph
    if not items:
        conclusion_top = start
    elif mode == "columns":
        lo, hi, grid = ticks([item["value"] for item in items])
        charttop = start + 10
        bottom = top + h - 68
        tick_labels = [number(v, items[0]) for v in grid]
        axis_width = max(25, max(stringWidth(label, "C", 8.5) for label in tick_labels) + 2)

        def yy(v: float) -> float:
            return bottom - (v - lo) / (hi - lo) * (bottom - charttop)

        left = inner + axis_width
        right = inner + iw
        for v, label in zip(grid, tick_labels, strict=False):
            y = yy(v)
            line(left, y, right, y, "#E2E6EB", 0.4)
            text(label, inner - 4, y - 5, axis_width, 8.5, color=MUTED, maxh=12, align=2)
        line(left, yy(0), right, yy(0), "#8592A0", 0.8)
        step = (right - left) / len(items)
        for i, item in enumerate(items):
            cx = left + (i + 0.5) * step
            y = yy(item["value"])
            zero = yy(0)
            box(cx - step * 0.23, min(y, zero), step * 0.46, max(0.01, abs(y - zero)), BLUE, 1)
            text(
                number(item["value"], item),
                cx - step / 2,
                min(y, zero) - 14,
                step,
                8.5,
                True,
                maxh=12,
                align=1,
            )
            text(item["name"], cx - step / 2, bottom + 5, step, 8.5, color=MUTED, maxh=22, align=1)
        conclusion_top = top + h - 40
    elif mode == "composition":
        cursor = inner
        for i, item in enumerate(items):
            width = iw * item["value"]
            box(cursor, start, width, 13, BLUE if i % 2 == 0 else HISTORY, 0)
            cursor += width
        text(
            "; ".join(item["name"] + " " + number(item["value"], item) for item in items),
            inner,
            start + 20,
            iw,
            8.5,
            maxh=34,
        )
        conclusion_top = start + 62
    else:
        groups: dict[Any, list[Data]] = {}
        for item in items:
            groups.setdefault(item["group"], []).append(item)
        cursor = start
        for group in groups.values():
            lo, hi, _ = ticks([item["value"] for item in group])
            for item in group:
                valuew = 60 if shared else 88
                amount = number(item["value"], item) if shared else value(item["value"], item)
                name_left = inner + (6 if mode == "cards" else 0)
                name = " ".join([item["name"], citation_text(item.get("source_refs", []))])
                th = text(
                    name.strip(),
                    name_left,
                    cursor + 3,
                    iw - valuew - 5,
                    8.7,
                    True,
                    maxh=22,
                    measure=True,
                )
                vh = text(
                    amount,
                    inner + iw - valuew,
                    cursor + 3,
                    valuew,
                    8.7,
                    True,
                    maxh=22,
                    align=2,
                    measure=True,
                )
                itemh = max(th, vh)
                if mode == "cards":
                    box(inner, cursor, iw, max(30, itemh + 11), "#F4F6F8", 4)
                text(name.strip(), name_left, cursor + 3, iw - valuew - 5, 8.7, True, maxh=22)
                text(amount, inner + iw - valuew, cursor + 3, valuew, 8.7, True, maxh=22, align=2)
                if mode != "cards":
                    a = inner + (0 - lo) / (hi - lo) * iw
                    b = inner + (item["value"] - lo) / (hi - lo) * iw
                    box(
                        min(a, b),
                        cursor + itemh + 7,
                        max(0.01, abs(b - a)),
                        8,
                        _KIND_COLORS[item["kind"]],
                        1,
                    )
                cursor += max(32, itemh + 20)
                if item.get("note"):
                    nh = text(item["note"], inner, cursor - 3, iw, 8.5, color=MUTED, maxh=22)
                    cursor += nh
        conclusion_top = cursor + 3
    notes = [block.get("context") or block.get("note")]
    notes.extend(item["context"] for item in items if item.get("context"))
    text(
        " ".join(plain(n) for n in notes if n),
        inner,
        conclusion_top,
        iw,
        8.7,
        maxh=top + h - 5 - conclusion_top,
    )


def _amount(value_: float) -> str:
    return number(value_, dict(format="number", decimals=1)).replace("-", "−")


def _cash_bridge(
    bridge: Data,
    top: float,
    text: TextFn,
    line: LineFn,
    box: BoxFn,
    *,
    height: float = 196,
    canvas: Any = None,
) -> None:
    """AIMM: de opgeslagen jaarbrug J1, één rij per stroom; staven vanaf nul, geen cumulatie."""
    x = 48
    w = 262
    if "comparison" in bridge:
        text("Kasbrugtoets · F/M", x, top + 10, w, 11.1, True, maxh=16)
        if not bridge["comparison"]:
            text(bridge["note"], x, top + 32, w, 8.5, color=MUTED, maxh=height - 42)
            return
        definition_height = text(bridge["definition"], x, top + 26, w, 8, maxh=23)
        period_top = max(top + 43, top + 29 + definition_height)
        period_height = text(bridge["period"], x, period_top, w, 7.5, maxh=18)
        cursor = max(top + 64, period_top + period_height + 6)
        for row in bridge["comparison"]:
            text(row["name"], x, cursor, 112, 8, maxh=12)
            for offset, key in ((114, "actual"), (163, "model"), (212, "difference")):
                text(row[key], x + offset, cursor, 49, 8, maxh=12, align=2)
            cursor += 11.5
        note_height = text(bridge["note"], x, cursor + 2, w, 7.5, maxh=36)
        references_top = cursor + 2 + note_height + 3
        text(bridge["references"], x, references_top, w, 7.5, maxh=top + 193 - references_top)
        return
    if bridge.get("legacy_note"):
        text(bridge["legacy_note"], x, top + 193, w, 8, maxh=12)
    th = text(labelled_text(bridge["title"]), x, top + 12, w, 11.1, True, maxh=28)
    ph = text(bridge["period"], x, top + 17 + th, w, 8.5, color=MUTED, maxh=22)
    cursor = top + 22 + th + ph
    rows = bridge["rows"]
    if not rows:
        text(bridge["note"], x, cursor + 4, w, 9.5, color=MUTED, maxh=top + 190 - cursor)
        return
    step = min(14.0, (top + 190 - cursor) / len(rows))
    if step < 10.5:  # opmaak weigert nooit: de rijen staan dichter, met overlap
        meld_opmaak(canvas, "kasbrug met overlap", " · ".join(row["name"] for row in rows))
    scale = max(abs(row["value"]) for row in rows) or 1.0
    plotleft, plotright = x + 128, x + 206
    for row in rows:
        label = (row["sign"] + " " if row["sign"] else "") + row["name"]
        text(label, x, cursor, 124, 8.5, row["bold"], INK if row["bold"] else MUTED, maxh=11)
        bar = abs(row["value"]) / scale * (plotright - plotleft)
        color = BLUE if row["bold"] else COMPANION if row["sign"] == "−" else HISTORY
        box(plotleft, cursor + 1.5, max(0.6, bar), 7, color, 1)
        text(_amount(row["value"]), x + 208, cursor, 54, 8.5, row["bold"], maxh=11, align=2)
        cursor += step


BUFFER_HEADER = ("Jaar", "Kas", "Buffer", "Bufferruimte")
BUFFER_X = 339
BUFFER_W = 212
BUFFER_GAP = 4.0


def _buffer_lines(row: Data, wrap: bool) -> tuple[str, ...]:
    """De laatste cel: de bufferruimte, of het tekortlabel met het volledige bedrag; `wrap`
    zet het bedrag onder het label."""
    if row["shortfall_label"] is None:
        return (_amount(row["room"]),)
    if wrap:
        return (row["shortfall_label"], _amount(row["shortfall"]))
    return (row["shortfall_label"] + " " + _amount(row["shortfall"]),)


def buffer_layout(rows: list[Data]) -> list[Data]:
    """De leesbare tabelvormen binnen de blokbreedte, van ruim naar compact: 8,5 of 7,5 pt,
    elk tekort op één regel of met het bedrag onder het label. De kolombreedtes volgen de
    breedste afgeronde cel; de bedragkolommen verdelen de rest."""
    layouts = []
    for size in (8.5, 7.5):
        for wrap in (False, True):
            if wrap and all(row["shortfall_label"] is None for row in rows):
                continue
            columns: list[list[tuple[str, bool]]] = [[(label, True)] for label in BUFFER_HEADER]
            for row in rows:
                columns[0].append((row["period"], False))
                columns[1].append((_amount(row["cash"]), False))
                columns[2].append((_amount(row["buffer"]), False))
                short = row["shortfall_label"] is not None
                columns[3].extend((cell, short) for cell in _buffer_lines(row, wrap))
            widths = [
                max(
                    glyph_width(cell, "CB" if bold else "C", size, GLYPHS) + 1 for cell, bold in col
                )
                for col in columns
            ]
            if sum(widths) + 3 * BUFFER_GAP <= BUFFER_W:
                spare = (BUFFER_W - sum(widths) - 3 * BUFFER_GAP) / 3
                widths = [widths[0], *(width + spare for width in widths[1:])]
                layouts.append(dict(size=size, wrap=wrap, lead=size * 1.2, widths=widths))
    require(bool(layouts), "kasbuffer past niet leesbaar in de breedte van het blok.")
    return layouts


def _buffer_height(rows: list[Data], layout: Data, pad: float) -> float:
    lines = sum(len(_buffer_lines(row, layout["wrap"])) for row in rows)
    return float(lines * layout["lead"] + (len(rows) - 1) * pad)


def _buffer_fit(rows: list[Data], layout: Data, pad: float, space: float) -> int:
    """Het aantal eerste rijen dat volledig in `space` past; minstens één."""
    count = 1
    while count < len(rows) and _buffer_height(rows[: count + 1], layout, pad) <= space:
        count += 1
    return count


def _buffer_table(
    rows: list[Data], layout: Data, pad: float, x: float, cursor: float, text: TextFn, line: LineFn
) -> None:
    """Kolomkoppen en jaarrijen; jaar links, bedragen rechts; een tekort vet in de stresskleur."""
    size, lead, widths = layout["size"], layout["lead"], layout["widths"]
    lefts = [x + sum(widths[:i]) + i * BUFFER_GAP for i in range(4)]
    cols = [
        (left, width, 0 if i == 0 else 2)
        for i, (left, width) in enumerate(zip(lefts, widths, strict=True))
    ]
    for (left, width, align), label in zip(cols, BUFFER_HEADER, strict=True):
        text(label, left, cursor, width, size, True, MUTED, maxh=lead + 0.5, align=align)
    cursor += lead + 3
    for index, row in enumerate(rows):
        # Een scheidingslijn alleen als er ruimte tussen de regels is; anders raakt ze de cijfers.
        if index and pad >= 2:
            line(x, cursor - pad / 2, x + BUFFER_W, cursor - pad / 2, "#E2E6EB", 0.4)
        cells = (row["period"], _amount(row["cash"]), _amount(row["buffer"]))
        for (left, width, align), cell in zip(cols, cells, strict=False):
            text(cell, left, cursor, width, size, False, INK, maxh=lead + 0.5, align=align)
        short = row["shortfall_label"] is not None
        left, width, align = cols[3]
        lines = _buffer_lines(row, layout["wrap"])
        for number, cell in enumerate(lines):
            color = STRESS if short else INK
            text(
                cell,
                left,
                cursor + number * lead,
                width,
                size,
                short,
                color,
                maxh=lead + 0.5,
                align=align,
            )
        cursor += len(lines) * lead + pad


def _cash_buffer(block: Data, top: float, text: TextFn, line: LineFn) -> Data | None:
    """AIMM: kas, buffer en bufferruimte per jaarultimo; bij een tekort het opgeslagen tekort.

    Past de hele tabel leesbaar in het blok (8,5 pt of 7,5 pt, een tekort zo nodig met het
    bedrag onder het label, rijafstand minstens één regel), dan staat ze hier. Anders staan de
    eerste rijen hier en geeft de functie de vervolgrijen met hun tabelvorm terug voor de
    vervolgpagina's na p. 5; er valt geen rij weg."""
    th = text(labelled_text(block["title"]), BUFFER_X, top + 12, BUFFER_W, 11.1, True, maxh=28)
    rows = block["rows"]
    if not rows:
        ph = text(block["period"], BUFFER_X, top + 17 + th, BUFFER_W, 8.5, color=MUTED, maxh=22)
        cursor = top + 22 + th + ph
        text(
            block["note"], BUFFER_X, cursor + 4, BUFFER_W, 9.5, color=MUTED, maxh=top + 190 - cursor
        )
        return None
    layouts = buffer_layout(rows)
    period = block["period"]
    for layout in layouts:
        ph = text(
            period, BUFFER_X, top + 17 + th, BUFFER_W, 8.5, color=MUTED, maxh=22, measure=True
        )
        space = top + 193 - (top + 22 + th + ph) - layout["lead"] - 3
        lines = sum(len(_buffer_lines(row, layout["wrap"])) for row in rows)
        free = space - lines * layout["lead"]
        pad = (
            15 - layout["lead"]
            if len(rows) == 1
            else min(15 - layout["lead"], free / (len(rows) - 1))
        )
        if free >= 0 and pad >= 0:
            rest: Data | None = None
            break
    else:
        # Vervolg: de ruimste vorm met de gewone rijafstand; de eerste rijen hier.
        layout, pad = layouts[0], 15 - layouts[0]["lead"]
        period += " · vervolg op p. 6"
        ph = text(
            period, BUFFER_X, top + 17 + th, BUFFER_W, 8.5, color=MUTED, maxh=22, measure=True
        )
        space = top + 193 - (top + 22 + th + ph) - layout["lead"] - 3
        count = _buffer_fit(rows, layout, pad, space)
        rest = dict(block, rows=rows[count:], layout=layout, pad=pad)
        rows = rows[:count]
    ph = text(period, BUFFER_X, top + 17 + th, BUFFER_W, 8.5, color=MUTED, maxh=22)
    _buffer_table(rows, layout, pad, BUFFER_X, top + 22 + th + ph, text, line)
    return rest


def _vervolg_kop(c: Any, data: Data, prefix: str, number: int) -> tuple[TextFn, LineFn, float]:
    """Begin van een vervolgpagina van p. 4: bladwijzer, kop en lijn; geeft pen en bovenkant."""
    c.bookmarkPage("report-page-" + str(number))
    pen = Drawing(c, prefix=prefix, normalizer=plain, glyphs=GLYPHS)
    c.saveState()
    header = pen.text(
        data["company"] + " · het bedrijf", 36, 30, 523, 10.5, True, MUTED, maxh=42, min_size=8.5
    )
    top = 51 + max(0.0, header - 15)
    pen.line(36, top, 559, top, INK, 1.4)
    return pen.text, pen.line, top


def _vervolg_voet(c: Any, text: TextFn, number: int) -> None:
    # Paginanummer rechts uitgelijnd op 559 pt, zo breed als het volledige nummer.
    width = math.ceil(stringWidth(str(number), "C", 9)) + 2
    text(str(number), 559 - width, 819, width, 9, color=MUTED, maxh=12, align=2)
    c.restoreState()
    c.showPage()


def draw_buffer_pages(c: Any, data: Data, rest: Data, first: int) -> int:
    """AIMM: vervolgpagina's van p. 4 na p. 5, zodat de paginaverwijzingen van het rapport
    blijven kloppen: eerst de kasbufferrijen (elke pagina herhaalt titel, eenheid en
    kolomkoppen), dan zo nodig de volledige verklaring van de kasbrug. Geeft het aantal
    getekende pagina's terug."""
    rows = rest.get("rows") or []
    number = first
    while rows:
        layout, pad = rest["layout"], rest["pad"]
        text, line, top = _vervolg_kop(c, data, "Kasbuffer vervolg", number)
        th = text(labelled_text(rest["title"]), 36, top + 12, BUFFER_W, 11.1, True, maxh=28)
        period = rest["period"] + f" · vervolg van p. {4 if number == first else number - 1}"
        ph = text(period, 36, top + 17 + th, BUFFER_W, 8.5, color=MUTED, maxh=22)
        cursor = top + 22 + th + ph
        count = _buffer_fit(rows, layout, pad, 784 - cursor - layout["lead"] - 3)
        _buffer_table(rows[:count], layout, pad, 36, cursor, text, line)
        rows = rows[count:]
        if rows or rest.get("explanation"):
            text(f"Vervolg op p. {number + 1}.", 36, 795, 523, 8.5, color=MUTED, maxh=12)
        _vervolg_voet(c, text, number)
        number += 1
    if rest.get("explanation"):
        text, _, top = _vervolg_kop(c, data, "Kasbrug vervolg", number)
        th = text("Verklaring kasbrug · vervolg van p. 4", 36, top + 12, 523, 11.1, True, maxh=28)
        text(rest["explanation"], 36, top + 22 + th, 523, 9.5, maxh=784 - top - 22 - th)
        _vervolg_voet(c, text, number)
        number += 1
    return number - first
