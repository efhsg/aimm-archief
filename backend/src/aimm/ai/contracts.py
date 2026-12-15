"""Gedeelde uitvoer van de providerclients voor lezen en zoeken."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

# De provider die de cijfers leest (`AIMM_AI_PROVIDER`); een run legt die bij de start vast.
FigureProvider = Literal["codex", "claude"]
FIGURE_REASON_MAX_LENGTH = 200


@dataclass(frozen=True, slots=True)
class AiUsage:
    """Het verbruik van één uitgevoerde AI-beurt, letterlijk uit de CLI-uitvoer: bij Claude
    `usage` en `total_cost_usd` uit het eindresultaat, bij Codex `usage` uit `turn.completed`.
    None waar de uitvoer het niet noemt; Codex noemt geen kosten en geen cacheschrijven."""

    provider: FigureProvider
    model: str | None
    input_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: Decimal | None = None


@dataclass(frozen=True, slots=True)
class HeadlessReading:
    output: object = None
    cli_version: str | None = None
    model: str | None = None
    reason: str | None = None
    usage: AiUsage | None = None
