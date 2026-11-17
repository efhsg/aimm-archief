"""De nep-Codex-CLI voor de ingebouwde catalogus (`codex debug models --bundled`) en de
toolcontrole. Het model van de adapters staat in de catalogus, zoals in CLI 0.169.0, met de
velden die een lokale tool geven."""

import json
import re
import subprocess
from http.client import HTTPConnection
from urllib.parse import urlsplit

from aimm.evidence.adapters.codex import CODEX_MODEL

MODEL = {
    "slug": CODEX_MODEL,
    "tool_mode": "code_mode_only",
    "apply_patch_tool_type": "freeform",
    "multi_agent_version": "v2",
    "experimental_supported_tools": ["send_user_message_async", "clock"],
    "web_search_tool_type": "text_and_image",
}
BUNDLED = json.dumps({"models": [{"slug": "ander-model"}, MODEL]})
_PROBE_URL = re.compile(r'model_providers\.aimm_toolcontrole=.*base_url="([^"]+)"')


def bundled(
    command: list[str], stdout: str = BUNDLED, tools: tuple[str, ...] = ()
) -> subprocess.CompletedProcess[str] | None:
    """De uitvoer van de catalogusaanroep, of van de toolcontrole: die stuurt, zoals de CLI, één
    verzoek met deze tools (`namespace.naam`) naar de eigen provider. None bij een andere
    aanroep."""
    if command[1:] == ["debug", "models", "--bundled"]:
        return subprocess.CompletedProcess(command, 0, stdout, "")
    found = [m for part in command if (m := _PROBE_URL.match(part))]
    if not found:
        return None
    offered = [
        {"type": "namespace", "name": space, "tools": [{"type": "function", "name": name}]}
        for space, name in (tool.split(".") for tool in tools)
    ]
    body = {"model": CODEX_MODEL, "input": [{"type": "additional_tools", "tools": offered}]}
    url = urlsplit(found[0].group(1))
    connection = HTTPConnection(url.netloc, timeout=5)
    connection.request("POST", f"{url.path}/responses", json.dumps(body))
    connection.getresponse().read()
    connection.close()
    return subprocess.CompletedProcess(command, 1, "", "")
