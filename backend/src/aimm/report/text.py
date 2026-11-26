"""Weergavetekst: getallen, percentages, datums en bronmarkeringen; geen berekening.

Geport uit aandeel 3.57.2: report_text.py (compact_percentage, boundary_percentage,
formatted), report_sources.py (citation_text), report_dates.py (date_range, display_date),
report_canvas.py (plain_text, labelled_text), model_result.py (meets_return) en
financial_builders.py (amounts_close). De getalhelpers komen uit cover_data.py,
confidence_view.py en audit_common.py (alle `number`).
"""

# ruff: noqa: RUF001 — Nederlandse typografie gebruikt het echte minteken

import calendar
import math
import re
from collections.abc import Callable, Iterable
from datetime import date
from typing import Any

_MONTHS = ("jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec")


# --- report_sources.py -----------------------------------------------------------------


def citation_text(refs: Iterable[int], separator: str = " ") -> str:
    return separator.join("[" + str(n) + "]" for n in sorted(set(refs)))


# --- report_dates.py -------------------------------------------------------------------


def date_range(value: object) -> tuple[date, date]:
    """Retain known precision; do not invent a day for a month or year."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", value):
        raise ValueError("Datum vereist YYYY, YYYY-MM of YYYY-MM-DD.")
    parts = [int(v) for v in value.split("-")]
    year = parts[0]
    if len(parts) == 1:
        return date(year, 1, 1), date(year, 12, 31)
    month = parts[1]
    last = calendar.monthrange(year, month)[1]
    if len(parts) == 2:
        return date(year, month, 1), date(year, month, last)
    day = date(year, month, parts[2])
    return day, day


def display_date(value: str) -> str:
    first, _ = date_range(value)
    if len(value) == 4:
        return value
    result = _MONTHS[first.month - 1] + " " + str(first.year)
    return str(first.day) + " " + result if len(value) == 10 else result


# --- report_canvas.py ------------------------------------------------------------------


def plain_text(value: Any) -> str:
    if isinstance(value, dict):
        refs = citation_text(value.get("source_refs", []))
        text: str = value.get("text", "")
        return text + (" " + refs if refs else "")
    return "" if value is None else str(value)


def labelled_text(value: Any) -> str:
    """Preserve an explicit source classification for the shared vector badge."""
    text = plain_text(value)
    label = value.get("label") if isinstance(value, dict) else None
    return (label + " · " + text) if label else text


# --- model_result.py / financial_builders.py ------------------------------------------


def _amounts_close(a: float, b: float) -> bool:
    """Common arithmetic tolerance; no rounding or economic materiality claim."""
    return abs(a - b) <= max(1e-9, 1e-8 * max(abs(a), abs(b)))


def meets_return(value: float, norm: float) -> bool:
    """Classify an unrounded return with the model's common tolerance (display rounding only)."""
    return value >= norm or _amounts_close(value, norm)


# --- report_text.py --------------------------------------------------------------------


def compact_percentage(value: object, decimals: int = 1, *, signed: bool = False) -> str:
    """Dutch percentage; optional positive sign, no redundant decimal zeroes."""
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise ValueError("Percentage vereist een eindig getal.")
    result = f"{value * 100:.{decimals}f}"
    if float(result) == 0:
        result = result.lstrip("-")
    if signed and not result.startswith("-"):
        result = "+" + result
    if "." in result:
        result = result.rstrip("0").rstrip(".")
    return result.replace(".", ",").replace("-", "−") + "%"


def boundary_percentage(
    value: float,
    boundaries: tuple[float, ...],
    decimals: int = 1,
    *,
    meets: Callable[[float, float], bool] | None = None,
) -> str:
    """Keep normal precision unless rounding would cross a stated boundary."""

    def above(v: float, b: float) -> bool:
        return v >= b

    compare = meets or above
    for precision in range(decimals, max(decimals, 4) + 1):
        shown = float(f"{value * 100:.{precision}f}") / 100
        if all(compare(shown, b) == compare(value, b) for b in boundaries):
            return compact_percentage(value, precision)
    upper = min((b for b in boundaries if not compare(value, b)), default=None)
    if upper is not None:
        return "< " + compact_percentage(upper, 4)
    return "≥ " + compact_percentage(max(boundaries), 4)


def formatted(value: object, spec: str | None) -> str:
    if value is None:
        return "niet vastgesteld"
    if spec in ("money", "pct", "pct2", "number"):
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
        ):
            raise ValueError(f"Niet-numerieke waarde voor {spec}")
        if spec == "money":
            return f"{value:.2f}".replace(".", ",")
        if spec == "pct":
            return f"{value:+.1%}".replace(".", ",")
        if spec == "pct2":
            return f"{value:+.2%}".replace(".", ",")
        return f"{value:.6g}".replace(".", ",")
    if spec:
        raise ValueError(f"Onbekend formaat: {spec}")
    if isinstance(value, dict | list | int | float):
        raise ValueError("Numeriek token vereist expliciet formaat; geen objecten in tekst.")
    return str(value)


# --- getalhelpers per pagina -----------------------------------------------------------


def cover_number(value: float, decimals: int | None = None) -> str:
    """cover_data.number: duizendtallen met punt, decimalen met komma."""
    if decimals is None:
        decimals = 2 if 0 < abs(value) < 10 else 0
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def valuation_number(value: float, decimals: int = 1) -> str:
    """confidence_view.number: komma en echt minteken."""
    return f"{value:.{decimals}f}".replace(".", ",").replace("-", "−")


def audit_number(value: float, row: dict[str, Any]) -> str:
    """audit_common.number: opmaak volgens row['format']."""
    kind = row.get("format", "number")
    if kind in ("pct", "pct2"):
        return compact_percentage(value, 2 if kind == "pct2" else 1)
    if kind == "money":
        return f"{value:,.0f}".replace(",", ".")
    result = f"{value:,.1f}".replace(",", "@").replace(".", ",").replace("@", ".")
    return result[:-2] if result.endswith(",0") else result
