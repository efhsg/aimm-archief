"""Codex CLI als `FigureReader` (documentcijfers) en `ReportFinder` (rapporten-zoeken) van
Evidence: één headless beurt.

De CLI staat in de backendimage (de nieuwste release bij de build, ai-providers) en logt in
met het abonnement uit de loginmap (het externe volume `aimm-codex`, README). Er is geen
API-sleutelroute en geen andere provider.

Elke aanroep heeft een vaste argumentenlijst zonder shell en een minimale omgeving: alleen
`PATH`, `HOME` en `CODEX_HOME` (de loginmap); geen database-URL, AIMM-sleutel of
leverancierssleutel. De CLI draait read-only, zonder tools en zonder sessiebestanden, in een
lege werkmap, met een tijdlimiet. Alleen de paginatekst en de vraag gaan mee, via stdin; het
antwoord is JSON volgens een vast schema. Meldt de JSON-uitvoer toch een andere soort dan
een antwoord of redenering (een toolaanroep), dan mislukt de beurt. De reden bij falen is een
eigen korte tekst, met hooguit de foutzin van de CLI, zonder documenttekst.

Vóór de eerste beurt van een CLI-versie leest de adapter `codex features list` met zijn eigen
vlaggen en zet elke aanstaande feature buiten `ALLOWED_FEATURES` uit; staat er daarna nog een
aan, of is de lijst niet te lezen, dan start geen beurt. `features list` kent
`--ignore-user-config` en `--ignore-rules` niet (CLI 0.169.0); de lijst draait daarom met een
lege map als `HOME`, `CODEX_HOME` en werkmap. Zo ziet ze, net als de beurt, geen
`config.toml` of regels uit de loginmap: een feature die alleen de gebruikersconfiguratie
uitzet, telt als aan en gaat met `--disable` uit.

Elk model in de catalogus van de CLI staat op `tool_mode="code_mode_only"` (CLI 0.169.0): elke
tool, ook de zoektool, loopt dan via de lokale code-mode-host, die met de featurecontrole uit
staat. De adapter geeft de beurt daarom een eigen catalogus met alleen de regel van het model,
zonder `tool_mode` en zonder `apply_patch_tool_type` (de lokale bestandstool). Die regel komt uit
de ingebouwde catalogus van dezelfde CLI-versie (`codex debug models --bundled`, zonder netwerk,
met een lege map als `HOME`); ontbreekt het model daarin, dan start geen beurt. Ook zonder
`multi_agent_version` (de subagenttools) en met een lege `experimental_supported_tools` (onder
meer de kloktool). `tools.experimental_request_user_input.enabled=false` zet de vraagtool uit.

Daarna doet de adapter per CLI-versie een toolcontrole: één beurt met dezelfde argumenten tegen
een eigen provider op 127.0.0.1, zonder login, credits of extern netwerk. Die provider bewaart het
eerste verzoek en weigert het. Biedt dat verzoek het model een tool aan, of is het niet te lezen,
dan start geen beurt. De zoektool van de provider ontbreekt daar: de CLI biedt die alleen bij de
eigen provider van OpenAI aan.

Rapporten zoeken gebruikt dezelfde startroute, vlaggen, catalogus en featurecontrole, met als
enige verschil `web_search="live"`: de zoektool (`web.run`) draait bij de provider. Naast een
antwoord en redenering mag dan alleen `web_search` in de uitvoer staan; een lokale tool laat de
beurt mislukken.
"""

import json
import re
import subprocess
import tempfile
import threading
from dataclasses import dataclass, replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from aimm.evidence.adapters.figure_prompt import SCHEMA, prompt, proposals
from aimm.evidence.adapters.report_prompt import REPORT_SCHEMA, candidates, report_prompt
from aimm.evidence.contracts import (
    FIGURE_REASON_MAX_LENGTH,
    AiUsage,
    FigureProvider,
    FigureReading,
    FigureRequest,
    HeadlessReading,
    ReportFinding,
    ReportSearchRequest,
)

# Het model van de beurt.
CODEX_MODEL = "gpt-6.1-sol"
_PATH = "/usr/local/bin:/usr/bin:/bin"
_VERSION = re.compile(r"codex-cli (\S+)")
_VERSION_TIMEOUT_SECONDS = 10
# Soorten uitvoer zonder actie: het antwoord, de redenering en een melding van de CLI zelf.
ALLOWED_ITEMS = frozenset({"agent_message", "reasoning", "error"})
# Bij rapporten zoeken daarnaast de zoektool van de provider; geen lokale tool.
SEARCH_ITEMS = ALLOWED_ITEMS | {"web_search"}
_INVALID = "ongeldige JSON van het model"
# Features die aan mogen staan: ze geven het model geen tool. Elke andere aanstaande feature
# zet de adapter uit (`--disable`). `unified_exec` en de verwijderde features (`removed`)
# blijven aan ondanks `--disable` (CLI 0.169.0); zonder `shell_tool` geeft `unified_exec`
# geen tool, en een verwijderde feature doet niets meer.
ALLOWED_FEATURES = frozenset(
    {
        "api_key_model_discovery",
        "collaboration_modes",
        "compaction_image_budget",
        "content_item_kinds",
        "enable_request_compression",
        "fast_mode",
        "item_ids",
        "realtime_conversation",
        "reasoning_effort_override",
        "resize_all_images",
        "sqlite",
        "steer",
        "system_proxy_fallback",
        "terminal_resize_reflow",
        "tool_search_always_defer_mcp_tools",
        "tui_app_server",
        "unbounded_connection_retries",
        "unified_exec",
        "unified_image_budget",
        "worktrees",
    }
)
# Eén regel van `codex features list`: naam, stadium (soms twee woorden) en aan of uit.
_FEATURE = re.compile(r"([A-Za-z0-9_.-]+)\s+\S.*\s(true|false)")
_FEATURES_UNKNOWN = "Codex-features onbekend"
_CATALOG_UNKNOWN = "Codex-modelgegevens onbekend"
_TOOLS_UNKNOWN = "Codex-tools onbekend"
# Velden van de modelregel die het model een lokale tool geven: `tool_mode` ("code_mode_only":
# elke tool via de lokale code-mode-host), `apply_patch_tool_type` (bestanden bewerken) en
# `multi_agent_version` (subagents). `experimental_supported_tools` (onder meer de klok) moet
# bestaan en wordt leeg.
_LOCAL_TOOL_FIELDS = ("tool_mode", "apply_patch_tool_type", "multi_agent_version")
# Alleen instellingen zonder lokale tool; `web_search` per poort en `--disable` per CLI-versie
# komen erbij.
_CONFIG = (
    "--config",
    'model_reasoning_effort="medium"',
    "--config",
    "tools.experimental_request_user_input.enabled=false",
)
# De provider van de toolcontrole: zonder login en zonder herhaling na de weigering.
_PROBE_PROVIDER = (
    'model_providers.aimm_toolcontrole={{name="aimm_toolcontrole",base_url="{url}",'
    'wire_api="responses",request_max_retries=0,stream_max_retries=0}}'
)


@dataclass(frozen=True, slots=True)
class _Setup:
    """Wat per CLI-versie vastligt: de uit te zetten features en de eigen catalogus (JSON)."""

    disabled: tuple[str, ...]
    catalog: str


@dataclass(frozen=True, slots=True)
class _Turn:
    """Een uitgevoerde beurt (`returncode`, `stdout`, `stderr`), of de reden waarom die niet
    startte of afbrak. `model` alleen als de beurt startte; `usage` alleen als de CLI-beurt
    draaide."""

    version: str | None
    model: str | None
    returncode: int = 0
    stdout: str = ""
    stderr: str = ""
    reason: str | None = None
    usage: AiUsage | None = None


class _CodexCli:
    """De gedeelde startroute van een Codex-beurt: login, versie, featurecontrole, vaste
    argumenten en omgeving, lege werkmap en tijdlimiet. `web_search` is de enige instelling die
    per poort verschilt (`disabled` bij cijfers lezen, `live` bij rapporten zoeken). De
    uitkomst van de featurecontrole geldt per CLI-versie zolang het proces leeft."""

    def __init__(
        self,
        login_dir: Path,
        *,
        timeout_seconds: float = 900,
        executable: str = "codex",
        model: str = CODEX_MODEL,
        web_search: str = "disabled",
    ) -> None:
        self._login = login_dir
        self._timeout = timeout_seconds
        self._executable = executable
        self._model = model
        self._config = (*_CONFIG, "--config", f'web_search="{web_search}"')
        # Per CLI-versie de features en catalogus, of de reden waarom geen beurt start.
        self._setups: dict[str, _Setup | str] = {}
        self._features_lock = threading.Lock()

    def environment(self, home: Path | None = None) -> dict[str, str]:
        """De volledige omgeving van het CLI-proces: alleen deze drie variabelen. `home` is
        standaard de loginmap."""
        home = self._login if home is None else home
        return {"PATH": _PATH, "HOME": str(home), "CODEX_HOME": str(home)}

    def command(
        self, schema: Path, work: Path, disabled: tuple[str, ...], catalog: Path
    ) -> list[str]:
        """De vaste argumentenlijst: read-only, zonder lokale tools, gebruikersconfiguratie of
        sessiebestanden, met de eigen catalogus (`catalog`); de vraag komt via stdin."""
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
            *self._flags(disabled),
            "--config",
            f'model_catalog_json="{catalog}"',
            "-",
        ]

    def features_command(self, disabled: tuple[str, ...]) -> list[str]:
        """`codex features list` met dezelfde instellingen en uitgezette features als de beurt;
        zonder gebruikersconfiguratie via een lege map (`_enabled`)."""
        return [self._executable, "features", "list", *self._flags(disabled)]

    def _flags(self, disabled: tuple[str, ...]) -> list[str]:
        return [*self._config, *(part for name in disabled for part in ("--disable", name))]

    def _turn(self, schema: dict[str, Any], text: str) -> _Turn:
        """Eén beurt met dit antwoordschema en deze vraag via stdin."""
        if not (self._login / "auth.json").is_file():
            return _Turn(
                None,
                None,
                reason="geen Codex-login; maak die met scripts/verify-documentcijfers-live.sh "
                "--login",
            )
        version = self._version()
        if version is None:
            return _Turn(None, None, reason="de Codex CLI is niet beschikbaar")
        setup = self._setup(version)
        if isinstance(setup, str):
            return _Turn(version, None, reason=setup)
        with tempfile.TemporaryDirectory(prefix="aimm-codex-") as temp:
            schema_file, work = Path(temp, "schema.json"), Path(temp, "work")
            catalog = Path(temp, "catalog.json")
            work.mkdir()
            schema_file.write_text(json.dumps(schema), encoding="utf-8")
            catalog.write_text(setup.catalog, encoding="utf-8")
            try:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    self.command(schema_file, work, setup.disabled, catalog),
                    input=text,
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
                return _Turn(
                    version,
                    self._model,
                    reason=f"time-out na {self._timeout:g} seconden",
                    usage=AiUsage("codex", self._model),
                )
            except OSError:
                return _Turn(version, None, reason="de Codex CLI start niet")
        return _Turn(
            version,
            self._model,
            completed.returncode,
            completed.stdout,
            completed.stderr,
            usage=codex_usage(completed.stdout, self._model),
        )

    def _setup(self, version: str) -> _Setup | str:
        """De features die bij deze CLI-versie uit moeten en de eigen catalogus, of de reden
        waarom geen beurt start. Een onleesbare lijst of catalogus wordt niet onthouden: de
        volgende run probeert opnieuw."""
        with self._features_lock:
            known = self._setups.get(version)
            if known is not None:
                return known
            enabled = self._enabled(())
            if enabled is None:
                return _FEATURES_UNKNOWN
            extra = tuple(sorted(enabled - ALLOWED_FEATURES))
            still = self._enabled(extra)
            if still is None:
                return _FEATURES_UNKNOWN
            left = sorted(still - ALLOWED_FEATURES)
            if left:
                outcome: _Setup | str = f"Codex-feature niet uit te zetten: {left[0][:60]}"
            else:
                catalog = self._catalog()
                if catalog is None:
                    return _CATALOG_UNKNOWN
                tools = self._offered(extra, catalog)
                if tools is None:
                    return _TOOLS_UNKNOWN
                outcome = (
                    f"Codex-tool niet uit te zetten: {tools[0][:60]}"
                    if tools
                    else _Setup(extra, catalog)
                )
            self._setups[version] = outcome
            return outcome

    def _catalog(self) -> str | None:
        """De eigen catalogus: alleen de regel van het model uit de ingebouwde catalogus van
        deze CLI-versie, zonder de velden die een lokale tool geven. None als de catalogus niet
        te lezen is of het model mist."""
        try:
            with tempfile.TemporaryDirectory(prefix="aimm-codex-catalog-") as empty:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    [self._executable, "debug", "models", "--bundled"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=self.environment(Path(empty)),
                    cwd=empty,
                    timeout=_VERSION_TIMEOUT_SECONDS,
                    check=False,
                )
        except OSError, subprocess.TimeoutExpired:
            return None
        data = _json(completed.stdout) if completed.returncode == 0 else None
        models = data.get("models") if isinstance(data, dict) else None
        entry = (
            next(
                (m for m in models if isinstance(m, dict) and m.get("slug") == self._model),
                None,
            )
            if isinstance(models, list)
            else None
        )
        if entry is None:
            return None
        model = {key: value for key, value in entry.items() if key not in _LOCAL_TOOL_FIELDS}
        model["experimental_supported_tools"] = []
        return json.dumps({"models": [model]})

    def _offered(self, disabled: tuple[str, ...], catalog: str) -> tuple[str, ...] | None:
        """De tools die een beurt met deze argumenten het model aanbiedt. De beurt gaat naar een
        eigen provider op 127.0.0.1 die het eerste verzoek bewaart en weigert, met een lege map
        als `HOME`: geen login, geen credits en geen extern netwerk. None als er geen leesbaar
        verzoek kwam."""
        bodies: list[bytes] = []

        class _Provider(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                bodies.append(self.rfile.read(length))
                self.send_response(400)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_: object) -> None:
                pass

        server = HTTPServer(("127.0.0.1", 0), _Provider)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}/v1"
        try:
            with tempfile.TemporaryDirectory(prefix="aimm-codex-tools-") as temp:
                schema, work, catalog_file = Path(temp, "s.json"), Path(temp, "w"), Path(temp, "c")
                work.mkdir()
                schema.write_text(json.dumps(REPORT_SCHEMA), encoding="utf-8")
                catalog_file.write_text(catalog, encoding="utf-8")
                command = self.command(schema, work, disabled, catalog_file)
                provider = ("--config", _PROBE_PROVIDER.format(url=url))
                subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    [
                        *command[:-1],
                        *provider,
                        "--config",
                        'model_provider="aimm_toolcontrole"',
                        "-",
                    ],
                    input="toolcontrole",
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=self.environment(work),
                    cwd=work,
                    timeout=_VERSION_TIMEOUT_SECONDS * 3,
                    check=False,
                )
        except OSError, subprocess.TimeoutExpired:
            return None
        finally:
            server.shutdown()
            server.server_close()
        return _tools(bodies[0]) if bodies else None

    def _enabled(self, disabled: tuple[str, ...]) -> frozenset[str] | None:
        """De aanstaande features volgens `codex features list`, zonder gebruikersconfiguratie
        of regels: een lege map is `HOME`, `CODEX_HOME` en werkmap, zoals de beurt met
        `--ignore-user-config` en `--ignore-rules` de loginmap alleen voor de login leest.
        None als de lijst mislukt of een regel niet te lezen is."""
        try:
            with tempfile.TemporaryDirectory(prefix="aimm-codex-features-") as empty:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    self.features_command(disabled),
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=self.environment(Path(empty)),
                    cwd=empty,
                    timeout=_VERSION_TIMEOUT_SECONDS,
                    check=False,
                )
        except OSError, subprocess.TimeoutExpired:
            return None
        lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
        if completed.returncode != 0 or not lines:
            return None
        enabled: set[str] = set()
        for line in lines:
            found = _FEATURE.fullmatch(line)
            if found is None:
                return None
            if found.group(2) == "true":
                enabled.add(found.group(1))
        return frozenset(enabled)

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


class CodexFigureReader(_CodexCli):
    """Eén beurt van de Codex CLI per figure-run, zonder zoektool."""

    provider: FigureProvider = "codex"

    def read(self, request: FigureRequest) -> FigureReading:
        turn = self._turn(SCHEMA, prompt(request))
        if turn.reason is not None:
            return FigureReading(turn.version, turn.model, reason=turn.reason, usage=turn.usage)
        result = reading(turn.version, self._model, turn.returncode, turn.stdout, turn.stderr)
        return replace(result, usage=turn.usage)


class CodexReportFinder(_CodexCli):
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


def _tools(body: bytes) -> tuple[str, ...] | None:
    """De namen van de aangeboden tools in een verzoek aan de Responses-API: het veld `tools` en
    de invoer van het type `additional_tools`, met naamruimte. None als het verzoek niet te lezen
    is."""
    try:
        request = json.loads(body)
    except ValueError:
        return None
    if not isinstance(request, dict) or not isinstance(request.get("input"), list):
        return None
    groups = [request.get("tools") or []]
    groups += [
        item.get("tools") or []
        for item in request["input"]
        if isinstance(item, dict) and item.get("type") == "additional_tools"
    ]
    names: list[str] = []

    def walk(tools: object, prefix: str) -> bool:
        if not isinstance(tools, list):
            return False
        for tool in tools:
            if not isinstance(tool, dict):
                return False
            name = f"{prefix}{tool.get('name') or tool.get('type')}"
            nested = tool.get("tools")
            if nested is None:
                names.append(name)
            elif not walk(nested, f"{name}."):
                return False
        return True

    return tuple(names) if all(walk(group, "") for group in groups) else None


def codex_usage(stdout: str, model: str | None) -> AiUsage:
    """Het verbruik uit het event `turn.completed` van `codex exec --json`, letterlijk:
    `input_tokens` (inclusief de cache), `cached_input_tokens` en `output_tokens`. Codex noemt
    geen cacheschrijven en geen kosten. Zonder dat event blijven de velden leeg; de beurt zelf
    gaat door."""
    usage: dict[str, object] = {}
    for line in stdout.splitlines():
        event = _json(line)
        if isinstance(event, dict) and event.get("type") == "turn.completed":
            found = event.get("usage")
            usage = found if isinstance(found, dict) else {}
    return AiUsage(
        "codex",
        model,
        input_tokens=_count(usage.get("input_tokens")),
        cache_read_tokens=_count(usage.get("cached_input_tokens")),
        output_tokens=_count(usage.get("output_tokens")),
    )


def _count(value: object) -> int | None:
    """Een aantal tokens: een geheel getal van nul of meer; anders leeg."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def _json(text: str) -> object:
    try:
        return json.loads(text)
    except ValueError:
        return None


def _cli_error(stderr: str) -> str | None:
    """De eigen tekst van de CLI uit de eerste `Error:`-regel op stderr: na `Error:`, tot vóór
    `, data:`. De ingesloten data telt zo nergens mee; de `(code …)` blijft voor de 401."""
    line = next((x for x in stderr.splitlines() if x.startswith("Error:")), None)
    return None if line is None else line.removeprefix("Error:").split(", data:", 1)[0]


def _answer(
    returncode: int, stdout: str, allowed: frozenset[str], stderr: str = ""
) -> tuple[tuple[str, ...], object | str]:
    """De soorten uitvoer uit de JSONL-uitvoer van `codex exec --json`, en het laatste antwoord
    als JSON; of de reden bij een fout, een soort buiten `allowed` (een toolaanroep) of een
    ontbrekend antwoord. Een antwoord dat geen JSON is, wordt None."""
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
    tools = [t for t in found if t not in allowed]
    if tools:
        return found, f"toolaanroep in de CLI-uitvoer ({tools[0]})"
    if failed or returncode != 0:
        error = _cli_error(stderr)
        if unauthorized or re.search(r"\b401\b", error or ""):
            return found, "de Codex-login is ongeldig of verlopen"
        reason = f"de Codex CLI meldde een fout (exitcode {returncode})"
        # De foutzin: vanaf het laatste `failed: ` (of na `Error:`), tot vóór ` (code`.
        message = (error or "").split(" (code", 1)[0].rsplit("failed: ", 1)[-1].strip()
        if returncode != 0 and message:
            reason = f"{reason}: {message}"
        return found, reason[:FIGURE_REASON_MAX_LENGTH]
    if answer is None:
        return found, _INVALID
    return found, _json(answer)


def reading(
    version: str | None, model: str, returncode: int, stdout: str, stderr: str = ""
) -> FigureReading:
    """De uitkomst van een figure-run: de soorten uitvoer, en de voorstellen uit het laatste
    antwoord; een reden bij een fout, een toolaanroep of ongeldige JSON."""
    found, answer = _answer(returncode, stdout, ALLOWED_ITEMS, stderr)
    if isinstance(answer, str):
        return FigureReading(version, model, items=found, reason=answer)
    parsed = proposals(answer)
    if parsed is None:
        return FigureReading(version, model, items=found, reason=_INVALID)
    values, other, quotes = parsed
    return FigureReading(version, model, values, found, other_company=other, quotes=quotes)


def finding(
    version: str | None, model: str, returncode: int, stdout: str, stderr: str = ""
) -> ReportFinding:
    """De uitkomst van een zoekbeurt: de kandidaten uit het laatste antwoord. Naast een
    antwoord en redenering mag alleen de zoektool van de provider in de uitvoer staan."""
    _, answer = _answer(returncode, stdout, SEARCH_ITEMS, stderr)
    if isinstance(answer, str):
        return ReportFinding(version, model, reason=answer)
    found = candidates(answer)
    if found is None:
        return ReportFinding(version, model, reason=_INVALID)
    return ReportFinding(version, model, found)


class CodexJsonReader(_CodexCli):
    """Dezelfde read-only beurt als figure-reader, zonder tools, voor getypeerde JSON."""

    provider: FigureProvider = "codex"

    allowed_items = ALLOWED_ITEMS

    def read_json(self, schema: dict[str, Any], text: str) -> HeadlessReading:
        turn = self._turn(schema, text)
        if turn.reason is not None:
            return HeadlessReading(
                cli_version=turn.version, model=turn.model, reason=turn.reason, usage=turn.usage
            )
        _, output = _answer(turn.returncode, turn.stdout, self.allowed_items, turn.stderr)
        if isinstance(output, str):
            return HeadlessReading(
                cli_version=turn.version, model=turn.model, reason=output, usage=turn.usage
            )
        return HeadlessReading(output, turn.version, turn.model, usage=turn.usage)


class CodexSearchJsonReader(CodexJsonReader):
    """JSON met alleen de zoektool van de provider, zoals Rapporten zoeken."""

    allowed_items = SEARCH_ITEMS

    def __init__(self, login_dir: Path, **options: Any) -> None:
        super().__init__(login_dir, web_search="live", **options)
