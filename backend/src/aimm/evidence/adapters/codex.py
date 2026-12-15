from dataclasses import replace

from aimm.ai.codex import ALLOWED_ITEMS, INVALID, CodexCli, answer_from_cli
from aimm.evidence.adapters.figure_prompt import SCHEMA, prompt, proposals
from aimm.evidence.contracts import (
    FigureProvider,
    FigureReading,
    FigureRequest,
)


class CodexFigureReader(CodexCli):
    """Eén beurt van de Codex CLI per figure-run, zonder zoektool."""

    provider: FigureProvider = "codex"

    def read(self, request: FigureRequest) -> FigureReading:
        turn = self._turn(SCHEMA, prompt(request))
        if turn.reason is not None:
            return FigureReading(turn.version, turn.model, reason=turn.reason, usage=turn.usage)
        result = reading(turn.version, self._model, turn.returncode, turn.stdout, turn.stderr)
        return replace(result, usage=turn.usage)


def reading(
    version: str | None, model: str, returncode: int, stdout: str, stderr: str = ""
) -> FigureReading:
    """De uitkomst van een figure-run: de soorten uitvoer, en de voorstellen uit het laatste
    antwoord; een reden bij een fout, een toolaanroep of ongeldige JSON."""
    found, answer = answer_from_cli(returncode, stdout, ALLOWED_ITEMS, stderr)
    if isinstance(answer, str):
        return FigureReading(version, model, items=found, reason=answer)
    parsed = proposals(answer)
    if parsed is None:
        return FigureReading(version, model, items=found, reason=INVALID)
    values, other, quotes = parsed
    return FigureReading(version, model, values, found, other_company=other, quotes=quotes)
