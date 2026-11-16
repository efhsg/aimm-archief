"""Codex CLI als `FigureReader` van Evidence (documentcijfers): één headless beurt.

De CLI staat gepind in de backendimage en logt in met het abonnement uit de loginmap (het
externe volume `aimm-codex`, README). Er is geen API-sleutelroute en geen andere provider.

Elke aanroep heeft een vaste argumentenlijst zonder shell en een minimale omgeving: alleen
`PATH`, `HOME` en `CODEX_HOME` (de loginmap); geen database-URL, AIMM-sleutel of
leverancierssleutel. De CLI draait read-only, zonder tools en zonder sessiebestanden, in een
lege werkmap, met een tijdlimiet. Alleen de paginatekst en de vraag gaan mee, via stdin; het
antwoord is JSON volgens een vast schema. Meldt de JSON-uitvoer toch een andere soort dan
een antwoord of redenering (een toolaanroep), dan mislukt de beurt. De reden bij falen is een
eigen korte tekst, zonder documenttekst of foutuitvoer van de CLI.
"""

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from aimm.evidence.contracts import (
    FIGURE_SCALES,
    FigureProposal,
    FigureReading,
    FigureRequest,
)

# Het model van de beurt; gepind zoals de CLI zelf (docker/backend.Dockerfile).
CODEX_MODEL = "gpt-6.1-sol"
_PATH = "/usr/local/bin:/usr/bin:/bin"
_VERSION = re.compile(r"codex-cli (\S+)")
_VERSION_TIMEOUT_SECONDS = 10
# Soorten uitvoer zonder actie: het antwoord, de redenering en een melding van de CLI zelf.
ALLOWED_ITEMS = frozenset({"agent_message", "reasoning", "error"})
# Elke functie van de CLI die het model een tool geeft, staat uit (`codex features list`).
_DISABLED_FEATURES = (
    "incremental_tools",
    "shell_tool",
    "unified_exec",
    "multi_agent",
    "sleep_tool",
    "apps",
    "plugins",
    "image_generation",
    "view_image",
    "code_mode_host",
    "goals",
    "tool_suggest",
    "browser_use",
    "computer_use",
    "skill_search",
    "hooks",
)
_SCHEMA: dict[str, Any] = {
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

The request follows as JSON: "questions" lists the combinations (concept key, definition,
sign, period label with start and end; start is null for a balance on the end date) and
"{units}" lists the text with its number.
"""


class CodexFigureReader:
    """Eén beurt van de Codex CLI per figure-run; de limieten zijn per instantie instelbaar."""

    def __init__(
        self,
        login_dir: Path,
        *,
        timeout_seconds: float = 900,
        executable: str = "codex",
        model: str = CODEX_MODEL,
    ) -> None:
        self._login = login_dir
        self._timeout = timeout_seconds
        self._executable = executable
        self._model = model

    def environment(self) -> dict[str, str]:
        """De volledige omgeving van het CLI-proces: alleen deze drie variabelen."""
        return {"PATH": _PATH, "HOME": str(self._login), "CODEX_HOME": str(self._login)}

    def command(self, schema: Path, work: Path) -> list[str]:
        """De vaste argumentenlijst: read-only, zonder tools, gebruikersconfiguratie of
        sessiebestanden; de vraag komt via stdin."""
        disabled = [part for name in _DISABLED_FEATURES for part in ("--disable", name)]
        return [
            self._executable,
            "exec",
            "--json",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--output-schema",
            str(schema),
            "--cd",
            str(work),
            "--model",
            self._model,
            "--config",
            'model_reasoning_effort="medium"',
            "--config",
            'web_search="disabled"',
            *disabled,
            "-",
        ]

    def read(self, request: FigureRequest) -> FigureReading:
        if not (self._login / "auth.json").is_file():
            return FigureReading(
                None,
                self._model,
                reason="geen Codex-login; maak die met scripts/verify-documentcijfers-live.sh "
                "--login",
            )
        version = self._version()
        if version is None:
            return FigureReading(None, self._model, reason="de Codex CLI is niet beschikbaar")
        with tempfile.TemporaryDirectory(prefix="aimm-figures-") as temp:
            schema, work = Path(temp, "schema.json"), Path(temp, "work")
            work.mkdir()
            schema.write_text(json.dumps(_SCHEMA), encoding="utf-8")
            try:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    self.command(schema, work),
                    input=prompt(request),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=self.environment(),
                    cwd=work,
                    timeout=self._timeout,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                return FigureReading(
                    version, self._model, reason=f"time-out na {self._timeout:g} seconden"
                )
            except OSError:
                return FigureReading(version, self._model, reason="de Codex CLI start niet")
        return reading(version, self._model, completed.returncode, completed.stdout)

    def _version(self) -> str | None:
        try:
            completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                [self._executable, "--version"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                env=self.environment(),
                timeout=_VERSION_TIMEOUT_SECONDS,
                check=False,
            )
        except OSError, subprocess.TimeoutExpired:
            return None
        found = _VERSION.search(completed.stdout)
        return None if found is None else found.group(1)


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


def reading(version: str | None, model: str, returncode: int, stdout: str) -> FigureReading:
    """De uitkomst uit de JSONL-uitvoer van `codex exec --json`: de soorten uitvoer, en de
    voorstellen uit het laatste antwoord; een reden bij een fout, een toolaanroep of
    ongeldige JSON."""
    items: list[str] = []
    answer: str | None = None
    failed = False
    unauthorized = False
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind in ("turn.failed", "error"):
            failed = failed or kind == "turn.failed"
            unauthorized = unauthorized or "401" in json.dumps(event)
        item = event.get("item")
        if kind == "item.completed" and isinstance(item, dict):
            item_type = str(item.get("type"))[:40]
            items.append(item_type)
            if item_type == "agent_message" and isinstance(item.get("text"), str):
                answer = item["text"]
    found = tuple(dict.fromkeys(items))
    tools = [t for t in found if t not in ALLOWED_ITEMS]
    if tools:
        return FigureReading(
            version, model, items=found, reason=f"toolaanroep in de CLI-uitvoer ({tools[0]})"
        )
    if failed or returncode != 0:
        reason = (
            "de Codex-login is ongeldig of verlopen"
            if unauthorized
            else f"de Codex CLI meldde een fout (exitcode {returncode})"
        )
        return FigureReading(version, model, items=found, reason=reason)
    proposals = None if answer is None else _proposals(answer)
    if proposals is None:
        return FigureReading(version, model, items=found, reason="ongeldige JSON van het model")
    return FigureReading(version, model, proposals, found)


def _proposals(answer: str) -> tuple[FigureProposal, ...] | None:  # noqa: PLR0911 — elke afwijking geeft None
    """De voorstellen volgens het schema; None bij elke afwijking."""
    try:
        data = json.loads(answer)
    except ValueError:
        return None
    values = data.get("values") if isinstance(data, dict) else None
    if not isinstance(values, list):
        return None
    proposals: list[FigureProposal] = []
    text_fields = ("concept", "period", "label", "column", "shown")
    for value in values:
        if not isinstance(value, dict) or set(value) != set(_SCHEMA_FIELDS):
            return None
        page, scale, currency = value["page"], value["scale"], value["currency"]
        if not all(isinstance(value[name], str) for name in text_fields):
            return None
        if type(page) is not int or type(scale) is not int:
            return None
        if currency is not None and not isinstance(currency, str):
            return None
        proposals.append(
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
    return tuple(proposals)


_SCHEMA_FIELDS = tuple(_SCHEMA["properties"]["values"]["items"]["required"])
