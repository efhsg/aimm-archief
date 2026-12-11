"""De vraag en het antwoordschema van een figure-run (documentcijfers), gedeeld door de
Codex- en de Claude-adapter: dezelfde instructie, hetzelfde JSON-schema en dezelfde omzetting
naar voorstellen. De controle per waarde blijft in Evidence (`figures.check_figure`).
"""

import json
from typing import Any

from aimm.evidence.contracts import FIGURE_SCALES, FigureCell, FigureProposal, FigureRequest

_CELL: dict[str, Any] = {
    "page": {"type": "integer"},
    "label": {"type": "string"},
    "column": {"type": "string"},
    "shown": {"type": "string"},
    "scale": {"type": "integer", "enum": list(FIGURE_SCALES)},
}
SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["other_company", "values"],
    "properties": {
        "other_company": {"type": "boolean"},
        "values": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "concept",
                    "period",
                    "page",
                    "label",
                    "column",
                    "shown",
                    "scale",
                    "currency",
                    "added_cells",
                ],
                "properties": {
                    "concept": {"type": "string"},
                    "period": {"type": "string"},
                    **_CELL,
                    "currency": {"type": ["string", "null"]},
                    "added_cells": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": list(_CELL),
                            "properties": _CELL,
                        },
                    },
                },
            },
        },
    },
}
_INSTRUCTIONS = """\
You read financial tables in the text of one document of {company}. Find values for the
requested combinations of concept and period only. Use no tools; answer with JSON only.

Rules:
- Set "other_company" to true only if the text is about another company than {company},
  and then report no values. Text that names no company is about {company}.
- Report a value only if it is printed in a table row or text line on the {unit}. Never
  compute, subtract or derive a value. Leave a combination out if it is not printed.
- Only if the document shows the requested value solely in parts, for example long-term and
  short-term borrowings without a printed total, report the first printed part in the fields
  of the value and every other printed part in "added_cells" (each with its own page, label,
  column, shown and scale); AIMM adds them up. Otherwise "added_cells" is empty.
- "page" is the number of the {unit} where the value stands.
- "label" is the row label exactly as printed on that line, for example "Underlying operating
  income". "column" is the column header exactly as printed, for example "Q4 2025" or "2025".
- "shown" is the number exactly as printed, including parentheses or a minus sign and the
  separators, for example "1,234" or "(56)".
- "scale" is the unit the {unit} states for the number: 1, 1000 (thousands), 1000000
  (millions) or 1000000000 (billions). "currency" is the ISO code, for example "EUR"; null
  for a number of shares.
- A quarter comes only from a column for that quarter alone, never from a year-to-date or
  cumulative column. A year comes from a column for the full year.
- The period must match the start and end dates of the requested period. A balance question
  with "end_margin_days" also takes the balance column dated at most that many days before or
  after "end" (a quarter that closes on another day), never a column of another balance date
  such as the prior year-end comparative.
- Follow the sign convention in the definition of the concept.
- A definition may name another concept in backticks, with that concept's definition in
  parentheses. The definition of the requested concept decides: a line that it assigns to
  the other concept is never a value for the requested concept, even if the other concept is
  not requested; leave the combination out. A line that meets the conditions of the
  requested definition stays its value, also when its label resembles an example in the
  other definition.

The request follows as JSON: "questions" lists the combinations (concept key, definition,
sign, period label with start and end; start is null for a balance on the end date) and
"{units}" lists the text with its number.
"""


def prompt(request: FigureRequest) -> str:
    """De instructie met de vraag als JSON: combinaties en tekst per pagina of passage."""
    unit, units = ("passage", "passages") if request.passages else ("page", "pages")
    body = {
        "questions": [
            {
                "concept": q.concept,
                "definition": q.definition,
                "sign": q.sign,
                "period": q.period,
                "start": None if q.start is None else q.start.isoformat(),
                "end": q.end.isoformat(),
            }
            | ({"end_margin_days": q.margin_days} if q.margin_days else {})
            for q in request.questions
        ],
        units: [{unit: n, "text": text} for n, text in enumerate(request.pages, request.first)],
    }
    instructions = _INSTRUCTIONS.format(unit=unit, units=units, company=request.company)
    return instructions + "\n" + json.dumps(body, ensure_ascii=False)


def proposals(data: object) -> tuple[tuple[FigureProposal, ...], bool] | None:
    """De voorstellen uit een antwoord volgens het schema (al als JSON gelezen) en of het
    model zegt dat de tekst over een andere onderneming gaat; None bij elke afwijking, ook
    bij één ongeldig voorstel naast geldige of een extra veld op welk niveau ook: de run
    mislukt dan zonder waarneming."""
    if not isinstance(data, dict) or set(data) != {"other_company", "values"}:
        return None
    values, other = data["values"], data["other_company"]
    if not isinstance(values, list) or not isinstance(other, bool):
        return None
    found: list[FigureProposal] = []
    for value in values:
        if not isinstance(value, dict) or set(value) != set(SCHEMA_FIELDS):
            return None
        first, currency, added = _cell(value), value["currency"], value["added_cells"]
        cells = (
            [_cell(c) if isinstance(c, dict) and set(c) == set(_CELL) else None for c in added]
            if isinstance(added, list)
            else [None]
        )
        if (
            first is None
            or None in cells
            or not isinstance(value["concept"], str)
            or not isinstance(value["period"], str)
            or (currency is not None and not isinstance(currency, str))
        ):
            return None
        found.append(
            FigureProposal(
                value["concept"],
                value["period"],
                first.position,
                first.label,
                first.column,
                first.shown,
                first.scale,
                currency,
                tuple(cell for cell in cells if cell is not None),
            )
        )
    return tuple(found), other


def _cell(value: dict[str, Any]) -> FigureCell | None:
    """De celvelden van een voorstel of toegevoegde cel; None bij een ongeldig veld."""
    page, scale = value["page"], value["scale"]
    texts = (value["label"], value["column"], value["shown"])
    if not all(isinstance(text, str) for text in texts):
        return None
    if type(page) is not int or type(scale) is not int or scale not in FIGURE_SCALES:
        return None
    return FigureCell(page, *texts, scale)


SCHEMA_FIELDS = tuple(SCHEMA["properties"]["values"]["items"]["required"])
