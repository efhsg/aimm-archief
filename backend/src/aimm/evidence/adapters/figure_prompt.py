"""De vraag en het antwoordschema van een figure-run (documentcijfers), gedeeld door de
Codex- en de Claude-adapter: dezelfde instructie, hetzelfde JSON-schema en dezelfde omzetting
naar voorstellen. De controle per waarde blijft in Evidence (`figures.check_figure`).
"""

import json
from typing import Any

from aimm.evidence.contracts import FIGURE_SCALES, FigureProposal, FigureRequest

SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["values"],
    "properties": {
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
                ],
                "properties": {
                    "concept": {"type": "string"},
                    "period": {"type": "string"},
                    "page": {"type": "integer"},
                    "label": {"type": "string"},
                    "column": {"type": "string"},
                    "shown": {"type": "string"},
                    "scale": {"type": "integer", "enum": list(FIGURE_SCALES)},
                    "currency": {"type": ["string", "null"]},
                },
            },
        }
    },
}
_INSTRUCTIONS = """\
You read financial tables in the text of one document. Find values for the requested
combinations of concept and period only. Use no tools; answer with JSON only.

Rules:
- Report a value only if it is printed in a table row or text line on the {unit}. Never
  compute, add up, subtract or derive a value. Leave a combination out if it is not printed.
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
- The period must match the start and end dates of the requested period.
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
            for q in request.questions
        ],
        units: [{unit: n, "text": text} for n, text in enumerate(request.pages, 1)],
    }
    instructions = _INSTRUCTIONS.format(unit=unit, units=units)
    return instructions + "\n" + json.dumps(body, ensure_ascii=False)


def proposals(data: object) -> tuple[FigureProposal, ...] | None:
    """De voorstellen uit een antwoord volgens het schema (al als JSON gelezen); None bij
    elke afwijking, ook bij één ongeldig voorstel naast geldige of een extra veld op welk
    niveau ook: de run mislukt dan zonder waarneming."""
    values = data["values"] if isinstance(data, dict) and set(data) == {"values"} else None
    if not isinstance(values, list):
        return None
    found: list[FigureProposal] = []
    text_fields = ("concept", "period", "label", "column", "shown")
    for value in values:
        if not isinstance(value, dict) or set(value) != set(SCHEMA_FIELDS):
            return None
        page, scale, currency = value["page"], value["scale"], value["currency"]
        if not all(isinstance(value[name], str) for name in text_fields):
            return None
        if type(page) is not int or type(scale) is not int or scale not in FIGURE_SCALES:
            return None
        if currency is not None and not isinstance(currency, str):
            return None
        found.append(
            FigureProposal(
                value["concept"],
                value["period"],
                page,
                value["label"],
                value["column"],
                value["shown"],
                scale,
                currency,
            )
        )
    return tuple(found)


SCHEMA_FIELDS = tuple(SCHEMA["properties"]["values"]["items"]["required"])
