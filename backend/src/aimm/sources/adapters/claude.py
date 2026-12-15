from typing import Any

from aimm.ai.claude import INVALID, ClaudeCli, ClaudeJsonReader
from aimm.evidence.contracts import (
    FigureProvider,
    ReportFinding,
    ReportSearchRequest,
)
from aimm.sources.adapters.report_prompt import REPORT_SCHEMA, candidates, report_prompt


class ClaudeReportFinder(ClaudeCli):
    """Eén beurt van de Claude Code CLI per zoekrun, met alleen `WebSearch` als tool
    (`--tools WebSearch --allowedTools WebSearch`); verder dezelfde vlaggen als cijfers lezen."""

    provider: FigureProvider = "claude"
    source = "claude"

    def __init__(self, token: str | None, model: str, **options: Any) -> None:
        super().__init__(token, model, tools=("WebSearch",), **options)

    def find(self, request: ReportSearchRequest) -> ReportFinding:
        turn = self._turn(REPORT_SCHEMA, report_prompt(request))
        if turn.reason is not None:
            return ReportFinding(turn.version, turn.model, reason=turn.reason, usage=turn.usage)
        found = candidates(turn.output)
        if found is None:
            return ReportFinding(turn.version, turn.model, reason=INVALID, usage=turn.usage)
        return ReportFinding(turn.version, turn.model, found, usage=turn.usage)


class ClaudeSearchJsonReader(ClaudeJsonReader):
    """JSON met WebSearch en WebFetch: de marktbeurt moet het brongetal op de pagina lezen;
    zoekfragmenten alleen bevatten geen tabel met rij en kolom."""

    def __init__(self, token: str | None, model: str, **options: Any) -> None:
        super().__init__(token, model, tools=("WebSearch", "WebFetch"), **options)
