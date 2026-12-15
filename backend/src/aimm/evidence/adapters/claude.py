from aimm.ai.claude import INVALID, ClaudeCli
from aimm.evidence.adapters.figure_prompt import SCHEMA, prompt, proposals
from aimm.evidence.contracts import (
    FigureProvider,
    FigureReading,
    FigureRequest,
)


class ClaudeFigureReader(ClaudeCli):
    """Eén beurt van de Claude Code CLI per figure-run, zonder tools."""

    provider: FigureProvider = "claude"

    def read(self, request: FigureRequest) -> FigureReading:
        turn = self._turn(SCHEMA, prompt(request))
        if turn.reason is not None:
            return FigureReading(turn.version, turn.model, reason=turn.reason, usage=turn.usage)
        answer = proposals(turn.output)
        if answer is None:
            return FigureReading(turn.version, turn.model, reason=INVALID, usage=turn.usage)
        values, other, quotes = answer
        return FigureReading(
            turn.version,
            turn.model,
            values,
            other_company=other,
            quotes=quotes,
            usage=turn.usage,
        )
