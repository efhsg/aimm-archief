"""Claude Code CLI als `FigureReader` van Evidence (documentcijfers): één headless beurt.

De tweede provider naast Codex (ai-providers). De CLI staat in de backendimage en logt in met
het abonnement via `CLAUDE_CODE_OAUTH_TOKEN` (een token van `claude setup-token`). Er is geen
API-sleutelroute: staat `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` of `ANTHROPIC_BASE_URL`
in de omgeving van de API, dan weigert de adapter elke run.

Elke aanroep heeft een vaste argumentenlijst zonder shell en een vaste omgeving: alleen
`PATH`, een tijdelijke `HOME`, een lege tijdelijke `CLAUDE_CONFIG_DIR` en het token. De CLI
draait zonder tools, MCP-servers, instellingen, hooks, skills, commando's en sessiebestanden,
in een lege werkmap, met een tijdlimiet; geen `--bare`, want die modus leest geen OAuth-token.
Alleen de paginatekst en de vraag gaan mee, via stdin; het antwoord is JSON volgens hetzelfde
schema als bij Codex. De reden bij falen is een eigen vaste tekst, zonder tekst van de CLI.
"""

import json
import re
import subprocess
import tempfile
from collections.abc import Collection
from pathlib import Path

from aimm.evidence.adapters.figure_prompt import SCHEMA, prompt, proposals
from aimm.evidence.contracts import FigureProvider, FigureReading, FigureRequest

_PATH = "/usr/local/bin:/usr/bin:/bin"
_VERSION = re.compile(r"(\S+) \(Claude Code\)")
_VERSION_TIMEOUT_SECONDS = 10
_LOGIN_EXPIRED = "Claude-login verlopen of ingetrokken"
_CLI_ERROR = "fout van de Claude CLI"
_INVALID = "ongeldige JSON van het model"


class ClaudeFigureReader:
    """Eén beurt van de Claude Code CLI per figure-run. `forbidden` noemt de variabelen van
    een API-sleutelroute die in de omgeving van de API staan."""

    provider: FigureProvider = "claude"

    def __init__(
        self,
        token: str | None,
        model: str,
        *,
        forbidden: Collection[str] = (),
        timeout_seconds: float = 900,
        executable: str = "claude",
    ) -> None:
        self._token = token
        self._model = model
        self._forbidden = tuple(forbidden)
        self._timeout = timeout_seconds
        self._executable = executable

    def environment(self, home: Path, config: Path) -> dict[str, str]:
        """De volledige omgeving van het CLI-proces: alleen deze vier variabelen."""
        return {
            "PATH": _PATH,
            "HOME": str(home),
            "CLAUDE_CONFIG_DIR": str(config),
            "CLAUDE_CODE_OAUTH_TOKEN": self._token or "",
        }

    def command(self) -> list[str]:
        """De vaste argumentenlijst: één beurt zonder tools, MCP, instellingen of sessie;
        de vraag komt via stdin."""
        return [
            self._executable,
            "-p",
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(SCHEMA),
            "--tools",
            "",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--setting-sources",
            "",
            "--disable-slash-commands",
            "--model",
            self._model,
        ]

    def read(self, request: FigureRequest) -> FigureReading:
        if self._forbidden:
            return FigureReading(
                None,
                None,
                reason=f"{self._forbidden[0]} staat in de omgeving van de api; "
                "geen API-sleutelroute",
            )
        if not self._token:
            return FigureReading(None, None, reason="geen Claude-login")
        with tempfile.TemporaryDirectory(prefix="aimm-figures-") as temp:
            home, config, work = Path(temp, "home"), Path(temp, "config"), Path(temp, "work")
            for folder in (home, config, work):
                folder.mkdir()
            env = self.environment(home, config)
            version = self._version(env, work)
            if version is None:
                return FigureReading(None, None, reason="de Claude CLI is niet beschikbaar")
            try:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    self.command(),
                    input=prompt(request),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                    cwd=work,
                    timeout=self._timeout,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                return FigureReading(
                    version, self._model, reason=f"time-out na {self._timeout:g} seconden"
                )
            except OSError:
                return FigureReading(version, None, reason="de Claude CLI start niet")
        return reading(version, self._model, completed.returncode, completed.stdout)

    def _version(self, env: dict[str, str], work: Path) -> str | None:
        try:
            completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                [self._executable, "--version"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                env=env,
                cwd=work,
                timeout=_VERSION_TIMEOUT_SECONDS,
                check=False,
            )
        except OSError, subprocess.TimeoutExpired:
            return None
        found = _VERSION.search(completed.stdout)
        return None if found is None else found.group(1)


def reading(version: str, model: str, returncode: int, stdout: str) -> FigureReading:
    """De uitkomst uit het eindresultaat van `--output-format json`. Alleen geslaagd als
    `is_error` onwaar is, `permission_denials` leeg is en `structured_output` aan het schema
    voldoet; `num_turns` telt niet. Een authenticatiefout (HTTP 401 of 403) geeft een eigen
    reden. `items` blijft leeg: dit resultaat noemt geen soorten uitvoer."""
    try:
        result = json.loads(stdout)
    except ValueError:
        result = None
    if not isinstance(result, dict) or result.get("type") != "result":
        return FigureReading(version, model, reason=_CLI_ERROR if returncode else _INVALID)
    if result.get("is_error") is not False or returncode != 0:
        unauthorized = (
            result.get("api_error_status") in (401, 403)
            or result.get("api_error_type") == "authentication_error"
        )
        return FigureReading(version, model, reason=_LOGIN_EXPIRED if unauthorized else _CLI_ERROR)
    if result.get("permission_denials") != []:
        return FigureReading(version, model, reason="geweigerde toestemming in de CLI-uitvoer")
    values = proposals(result.get("structured_output"))
    if values is None:
        return FigureReading(version, model, reason=_INVALID)
    return FigureReading(version, model, values)
