from dataclasses import replace
from pathlib import Path
from typing import Any

from aimm.ai.codex import INVALID, SEARCH_ITEMS, CodexCli, CodexJsonReader, answer_from_cli
from aimm.evidence.contracts import (
    FigureProvider,
    ReportFinding,
    ReportSearchRequest,
)
from aimm.sources.adapters.report_prompt import REPORT_SCHEMA, candidates, report_prompt


class CodexReportFinder(CodexCli):
    """Eén beurt van de Codex CLI per zoekrun, met alleen de zoektool van de provider
    (`web_search="live"`); verder dezelfde vlaggen en featurecontrole als cijfers lezen."""

    provider: FigureProvider = "codex"
    source = "codex"

    def __init__(self, login_dir: Path, **options: Any) -> None:
        super().__init__(login_dir, web_search="live", **options)

    def find(self, request: ReportSearchRequest) -> ReportFinding:
        turn = self._turn(REPORT_SCHEMA, report_prompt(request))
        if turn.reason is not None:
            return ReportFinding(turn.version, turn.model, reason=turn.reason, usage=turn.usage)
        result = finding(turn.version, self._model, turn.returncode, turn.stdout, turn.stderr)
        return replace(result, usage=turn.usage)


def finding(
    version: str | None, model: str, returncode: int, stdout: str, stderr: str = ""
) -> ReportFinding:
    """De uitkomst van een zoekbeurt: de kandidaten uit het laatste antwoord. Naast een
    antwoord en redenering mag alleen de zoektool van de provider in de uitvoer staan."""
    _, answer = answer_from_cli(returncode, stdout, SEARCH_ITEMS, stderr)
    if isinstance(answer, str):
        return ReportFinding(version, model, reason=answer)
    found = candidates(answer)
    if found is None:
        return ReportFinding(version, model, reason=INVALID)
    return ReportFinding(version, model, found)


class CodexSearchJsonReader(CodexJsonReader):
    """JSON met alleen de zoektool van de provider, zoals Rapporten zoeken."""

    allowed_items = SEARCH_ITEMS

    def __init__(self, login_dir: Path, **options: Any) -> None:
        super().__init__(login_dir, web_search="live", **options)
