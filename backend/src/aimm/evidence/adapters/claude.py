"""Claude Code CLI als `FigureReader` (documentcijfers) en `ReportFinder` (rapporten-zoeken)
van Evidence: één headless beurt.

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

Rapporten zoeken gebruikt dezelfde startroute en vlaggen, met `--tools WebSearch` en
`--allowedTools WebSearch` in plaats van `--tools ""`: alleen de zoektool van de provider.
"""

import json
import re
import subprocess
import tempfile
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aimm.evidence.adapters.figure_prompt import SCHEMA, prompt, proposals
from aimm.evidence.adapters.report_prompt import REPORT_SCHEMA, candidates, report_prompt
from aimm.evidence.contracts import (
    FigureProvider,
    FigureReading,
    FigureRequest,
    HeadlessReading,
    ReportFinding,
    ReportSearchRequest,
)

_PATH = "/usr/local/bin:/usr/bin:/bin"
_VERSION = re.compile(r"(\S+) \(Claude Code\)")
_VERSION_TIMEOUT_SECONDS = 10
_LOGIN_EXPIRED = "Claude-login verlopen of ingetrokken"
_CLI_ERROR = "fout van de Claude CLI"
_INVALID = "ongeldige JSON van het model"


@dataclass(frozen=True, slots=True)
class _Turn:
    """Het eindresultaat van een uitgevoerde beurt (`structured_output`), of de reden van
    falen. `model` alleen als de beurt startte."""

    version: str | None
    model: str | None
    output: object = None
    reason: str | None = None


class _ClaudeCli:
    """De gedeelde startroute van een Claude-beurt. `forbidden` noemt de variabelen van een
    API-sleutelroute die in de omgeving van de API staan. `tools` zijn de enige toegestane
    tools: leeg bij cijfers lezen, alleen `WebSearch` bij rapporten zoeken."""

    def __init__(  # noqa: PLR0913 — elke instelling is in tests vervangbaar
        self,
        token: str | None,
        model: str,
        *,
        forbidden: Collection[str] = (),
        timeout_seconds: float = 900,
        executable: str = "claude",
        tools: tuple[str, ...] = (),
    ) -> None:
        self._token = token
        self._model = model
        self._forbidden = tuple(forbidden)
        self._timeout = timeout_seconds
        self._executable = executable
        self._tools = tools

    def environment(self, home: Path, config: Path) -> dict[str, str]:
        """De volledige omgeving van het CLI-proces: alleen deze vier variabelen."""
        return {
            "PATH": _PATH,
            "HOME": str(home),
            "CLAUDE_CONFIG_DIR": str(config),
            "CLAUDE_CODE_OAUTH_TOKEN": self._token or "",
        }

    def command(self, schema: dict[str, Any]) -> list[str]:
        """De vaste argumentenlijst: één beurt met alleen `tools`, zonder MCP, instellingen
        of sessie; de vraag komt via stdin."""
        tools = (
            ["--tools", *self._tools, "--allowedTools", *self._tools]
            if self._tools
            else ["--tools", ""]
        )
        return [
            self._executable,
            "-p",
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(schema),
            *tools,
            "--strict-mcp-config",
            "--no-session-persistence",
            "--setting-sources",
            "",
            "--disable-slash-commands",
            "--model",
            self._model,
        ]

    def _turn(self, schema: dict[str, Any], text: str) -> _Turn:  # noqa: PLR0911 — elke uitgang heeft haar reden
        if self._forbidden:
            return _Turn(
                None,
                None,
                reason=f"{self._forbidden[0]} staat in de omgeving van de api; "
                "geen API-sleutelroute",
            )
        if not self._token:
            return _Turn(None, None, reason="geen Claude-login")
        with tempfile.TemporaryDirectory(prefix="aimm-claude-") as temp:
            home, config, work = Path(temp, "home"), Path(temp, "config"), Path(temp, "work")
            for folder in (home, config, work):
                folder.mkdir()
            env = self.environment(home, config)
            version = self._version(env, work)
            if version is None:
                return _Turn(None, None, reason="de Claude CLI is niet beschikbaar")
            try:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    self.command(schema),
                    input=text,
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
                return _Turn(version, self._model, reason=f"time-out na {self._timeout:g} seconden")
            except OSError:
                return _Turn(version, None, reason="de Claude CLI start niet")
        output = structured_output(completed.returncode, completed.stdout)
        if isinstance(output, _Failure):
            return _Turn(version, self._model, reason=output.reason)
        return _Turn(version, self._model, output)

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


class ClaudeFigureReader(_ClaudeCli):
    """Eén beurt van de Claude Code CLI per figure-run, zonder tools."""

    provider: FigureProvider = "claude"

    def read(self, request: FigureRequest) -> FigureReading:
        turn = self._turn(SCHEMA, prompt(request))
        if turn.reason is not None:
            return FigureReading(turn.version, turn.model, reason=turn.reason)
        answer = proposals(turn.output)
        if answer is None:
            return FigureReading(turn.version, turn.model, reason=_INVALID)
        values, other, quotes = answer
        return FigureReading(turn.version, turn.model, values, other_company=other, quotes=quotes)


class ClaudeReportFinder(_ClaudeCli):
    """Eén beurt van de Claude Code CLI per zoekrun, met alleen `WebSearch` als tool
    (`--tools WebSearch --allowedTools WebSearch`); verder dezelfde vlaggen als cijfers lezen."""

    provider: FigureProvider = "claude"
    source = "claude"

    def __init__(self, token: str | None, model: str, **options: Any) -> None:
        super().__init__(token, model, tools=("WebSearch",), **options)

    def find(self, request: ReportSearchRequest) -> ReportFinding:
        turn = self._turn(REPORT_SCHEMA, report_prompt(request))
        if turn.reason is not None:
            return ReportFinding(turn.version, turn.model, reason=turn.reason)
        found = candidates(turn.output)
        if found is None:
            return ReportFinding(turn.version, turn.model, reason=_INVALID)
        return ReportFinding(turn.version, turn.model, found)


@dataclass(frozen=True, slots=True)
class _Failure:
    reason: str


def structured_output(returncode: int, stdout: str) -> object:
    """`structured_output` uit het eindresultaat van `--output-format json`, nog niet tegen
    het schema getoetst; `_Failure` met een vaste reden anders. Alleen geslaagd als
    `is_error` onwaar is en `permission_denials` leeg is; `num_turns` telt niet. Een
    authenticatiefout (HTTP 401 of 403) geeft een eigen reden."""
    try:
        result = json.loads(stdout)
    except ValueError:
        result = None
    if not isinstance(result, dict) or result.get("type") != "result":
        return _Failure(_CLI_ERROR if returncode else _INVALID)
    if result.get("is_error") is not False or returncode != 0:
        unauthorized = (
            result.get("api_error_status") in (401, 403)
            or result.get("api_error_type") == "authentication_error"
        )
        return _Failure(_LOGIN_EXPIRED if unauthorized else _CLI_ERROR)
    if result.get("permission_denials") != []:
        return _Failure("geweigerde toestemming in de CLI-uitvoer")
    return result.get("structured_output")


class ClaudeJsonReader(_ClaudeCli):
    """Dezelfde read-only beurt als figure-reader, zonder tools, voor getypeerde JSON."""

    provider: FigureProvider = "claude"

    def read_json(self, schema: dict[str, Any], text: str) -> HeadlessReading:
        turn = self._turn(schema, text)
        if turn.reason is not None:
            return HeadlessReading(cli_version=turn.version, model=turn.model, reason=turn.reason)
        return HeadlessReading(turn.output, turn.version, turn.model)


class ClaudeSearchJsonReader(ClaudeJsonReader):
    """JSON met WebSearch en WebFetch: de marktbeurt moet het brongetal op de pagina lezen;
    zoekfragmenten alleen bevatten geen tabel met rij en kolom."""

    def __init__(self, token: str | None, model: str, **options: Any) -> None:
        super().__init__(token, model, tools=("WebSearch", "WebFetch"), **options)
