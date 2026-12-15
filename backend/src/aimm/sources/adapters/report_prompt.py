"""De vraag en het antwoordschema van een zoekbeurt (rapporten-zoeken), gedeeld door de
Codex- en de Claude-adapter. Het model levert alleen kandidaat-URL's; AIMM controleert en
haalt ze zelf op (Application, via `WebSource`).
"""

import json
from typing import Any, get_args

from aimm.evidence.contracts import ReportCandidate, ReportKind, ReportSearchRequest

_KINDS: tuple[ReportKind, ...] = get_args(ReportKind)
_FIELDS = ("url", "title", "source_type", "period")
REPORT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["candidates"],
    "properties": {
        "candidates": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": list(_FIELDS),
                "properties": {
                    "url": {"type": "string"},
                    "title": {"type": "string"},
                    "source_type": {"type": "string", "enum": list(_KINDS)},
                    "period": {"type": "string"},
                },
            },
        }
    },
}
_INSTRUCTIONS = """\
You search the web for the published financial reports of one company. Use only web search;
do not fetch, download or open files yourself. Answer with JSON only.

For each requested period, find the report that covers it:
- a quarter ("kwartaal"): the quarterly report or interim report of that quarter;
- a fiscal year ("boekjaar"): the fourth-quarter report or the annual report of that year.

Search each requested period separately, in the given order, using the company name,
the year and quarter label, and terms such as "interim report" or "quarterly results".
Also search the written-out quarter (for example "third quarter" for Q3) if the label
does not yield the report. Search within the publisher's domain for the document title
and PDF when results only mention a results page with downloads. Use current web search
results to establish publication;
do not treat a requested year as future or unpublished based on your training data.

Rules:
- Only reports published by the company itself (its own investor relations website) or by an
  official register. Never a report of another company, a news article or a summary by a
  third party.
- "url" is the direct https address of the report document itself, preferably a PDF.
- "period" is the label of the requested period exactly as given, for example "2025-Q1" or
  "2024".
- "source_type" is "kwartaalbericht" for a quarterly or interim report, "jaarverslag" for an
  annual report.
- "title" is the title of the document as published.
- At most one candidate per period; leave a period out if you find no report for it.
- If "excluded_urls" is present, do not return any URL in that list.

The request follows as JSON: "company" with its name and ISIN, and "periods" with label, kind,
start and end date.
"""


def report_prompt(request: ReportSearchRequest) -> str:
    """De instructie met de vraag als JSON: onderneming en perioden."""
    body = {
        "company": {"name": request.company_name, "isin": request.isin},
        "periods": [
            {
                "label": p.label,
                "kind": p.kind,
                "start": p.start.isoformat(),
                "end": p.end.isoformat(),
            }
            for p in request.periods
        ],
    }
    if request.excluded_urls:
        body["excluded_urls"] = list(request.excluded_urls)
    return _INSTRUCTIONS + "\n" + json.dumps(body, ensure_ascii=False)


def candidates(data: object) -> tuple[ReportCandidate, ...] | None:
    """De kandidaten uit een antwoord volgens het schema (al als JSON gelezen); None bij elke
    afwijking, ook bij één ongeldige kandidaat naast geldige of een extra veld: de zoekrun
    mislukt dan zonder document."""
    values = data["candidates"] if isinstance(data, dict) and set(data) == {"candidates"} else None
    if not isinstance(values, list):
        return None
    found: list[ReportCandidate] = []
    for value in values:
        if not isinstance(value, dict) or set(value) != set(_FIELDS):
            return None
        if not all(isinstance(value[name], str) for name in _FIELDS):
            return None
        kind = next((k for k in _KINDS if k == value["source_type"]), None)
        if kind is None:
            return None
        found.append(ReportCandidate(value["url"], value["title"], kind, value["period"]))
    return tuple(found)
