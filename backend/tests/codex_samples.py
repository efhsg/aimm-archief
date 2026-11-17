"""De ingebouwde catalogus van de nep-Codex-CLI (`codex debug models --bundled`): het model van
de adapters staat er, zoals in CLI 0.169.0, met `tool_mode` en `apply_patch_tool_type`."""

import json
import subprocess

from aimm.evidence.adapters.codex import CODEX_MODEL

MODEL = {
    "slug": CODEX_MODEL,
    "tool_mode": "code_mode_only",
    "apply_patch_tool_type": "freeform",
    "web_search_tool_type": "text_and_image",
}
BUNDLED = json.dumps({"models": [{"slug": "ander-model"}, MODEL]})


def bundled(command: list[str], stdout: str = BUNDLED) -> subprocess.CompletedProcess[str] | None:
    """De uitvoer van de catalogusaanroep, of None bij een andere aanroep."""
    if command[1:] != ["debug", "models", "--bundled"]:
        return None
    return subprocess.CompletedProcess(command, 0, stdout, "")
