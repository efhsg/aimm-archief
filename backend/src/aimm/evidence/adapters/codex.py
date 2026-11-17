"""Codex CLI als `FigureReader` van Evidence (documentcijfers): één headless beurt.

De CLI staat in de backendimage (de nieuwste release bij de build, ai-providers) en logt in
met het abonnement uit de loginmap (het externe volume `aimm-codex`, README). Er is geen
API-sleutelroute en geen andere provider.

Elke aanroep heeft een vaste argumentenlijst zonder shell en een minimale omgeving: alleen
`PATH`, `HOME` en `CODEX_HOME` (de loginmap); geen database-URL, AIMM-sleutel of
leverancierssleutel. De CLI draait read-only, zonder tools en zonder sessiebestanden, in een
lege werkmap, met een tijdlimiet. Alleen de paginatekst en de vraag gaan mee, via stdin; het
antwoord is JSON volgens een vast schema. Meldt de JSON-uitvoer toch een andere soort dan
een antwoord of redenering (een toolaanroep), dan mislukt de beurt. De reden bij falen is een
eigen korte tekst, zonder documenttekst of foutuitvoer van de CLI.

Vóór de eerste beurt van een CLI-versie leest de adapter `codex features list` met zijn eigen
vlaggen en zet elke aanstaande feature buiten `ALLOWED_FEATURES` uit; staat er daarna nog een
aan, of is de lijst niet te lezen, dan start geen beurt. `features list` kent
`--ignore-user-config` en `--ignore-rules` niet (CLI 0.169.0); de lijst draait daarom met een
lege map als `HOME`, `CODEX_HOME` en werkmap. Zo ziet ze, net als de beurt, geen
`config.toml` of regels uit de loginmap: een feature die alleen de gebruikersconfiguratie
uitzet, telt als aan en gaat met `--disable` uit.
"""

import json
import re
import subprocess
import tempfile
import threading
from pathlib import Path

from aimm.evidence.adapters.figure_prompt import SCHEMA, prompt, proposals
from aimm.evidence.contracts import FigureProvider, FigureReading, FigureRequest

# Het model van de beurt.
CODEX_MODEL = "gpt-6.1-sol"
_PATH = "/usr/local/bin:/usr/bin:/bin"
_VERSION = re.compile(r"codex-cli (\S+)")
_VERSION_TIMEOUT_SECONDS = 10
# Soorten uitvoer zonder actie: het antwoord, de redenering en een melding van de CLI zelf.
ALLOWED_ITEMS = frozenset({"agent_message", "reasoning", "error"})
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
# Alleen instellingen zonder tool; `--disable` komt erbij per CLI-versie.
_CONFIG = ("--config", 'model_reasoning_effort="medium"', "--config", 'web_search="disabled"')


class CodexFigureReader:
    """Eén beurt van de Codex CLI per figure-run; de limieten zijn per instantie instelbaar.
    De uitkomst van de featurecontrole geldt per CLI-versie zolang het proces leeft."""

    provider: FigureProvider = "codex"

    def __init__(
        self,
        login_dir: Path,
        *,
        timeout_seconds: float = 900,
        executable: str = "codex",
        model: str = CODEX_MODEL,
    ) -> None:
        self._login = login_dir
        self._timeout = timeout_seconds
        self._executable = executable
        self._model = model
        # Per CLI-versie de extra uit te zetten features, of de reden waarom geen beurt start.
        self._features: dict[str, tuple[str, ...] | str] = {}
        self._features_lock = threading.Lock()

    def environment(self, home: Path | None = None) -> dict[str, str]:
        """De volledige omgeving van het CLI-proces: alleen deze drie variabelen. `home` is
        standaard de loginmap."""
        home = self._login if home is None else home
        return {"PATH": _PATH, "HOME": str(home), "CODEX_HOME": str(home)}

    def command(self, schema: Path, work: Path, disabled: tuple[str, ...]) -> list[str]:
        """De vaste argumentenlijst: read-only, zonder tools, gebruikersconfiguratie of
        sessiebestanden; de vraag komt via stdin."""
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
            *_flags(disabled),
            "-",
        ]

    def features_command(self, disabled: tuple[str, ...]) -> list[str]:
        """`codex features list` met dezelfde instellingen en uitgezette features als de beurt;
        zonder gebruikersconfiguratie via een lege map (`_enabled`)."""
        return [self._executable, "features", "list", *_flags(disabled)]

    def read(self, request: FigureRequest) -> FigureReading:
        if not (self._login / "auth.json").is_file():
            return FigureReading(
                None,
                None,
                reason="geen Codex-login; maak die met scripts/verify-documentcijfers-live.sh "
                "--login",
            )
        version = self._version()
        if version is None:
            return FigureReading(None, None, reason="de Codex CLI is niet beschikbaar")
        disabled = self._disabled(version)
        if isinstance(disabled, str):
            return FigureReading(version, None, reason=disabled)
        with tempfile.TemporaryDirectory(prefix="aimm-figures-") as temp:
            schema, work = Path(temp, "schema.json"), Path(temp, "work")
            work.mkdir()
            schema.write_text(json.dumps(SCHEMA), encoding="utf-8")
            try:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, geen shell
                    self.command(schema, work, disabled),
                    input=prompt(request),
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
                return FigureReading(
                    version, self._model, reason=f"time-out na {self._timeout:g} seconden"
                )
            except OSError:
                return FigureReading(version, None, reason="de Codex CLI start niet")
        return reading(version, self._model, completed.returncode, completed.stdout)

    def _disabled(self, version: str) -> tuple[str, ...] | str:
        """De features die bij deze CLI-versie uit moeten, of de reden waarom geen beurt
        start. Een onleesbare lijst wordt niet onthouden: de volgende run probeert opnieuw."""
        with self._features_lock:
            known = self._features.get(version)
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
            outcome = f"Codex-feature niet uit te zetten: {left[0][:60]}" if left else extra
            self._features[version] = outcome
            return outcome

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


def _flags(disabled: tuple[str, ...]) -> list[str]:
    return [*_CONFIG, *(part for name in disabled for part in ("--disable", name))]


def _json(text: str) -> object:
    try:
        return json.loads(text)
    except ValueError:
        return None


def reading(version: str | None, model: str, returncode: int, stdout: str) -> FigureReading:
    """De uitkomst uit de JSONL-uitvoer van `codex exec --json`: de soorten uitvoer, en de
    voorstellen uit het laatste antwoord; een reden bij een fout, een toolaanroep of
    ongeldige JSON."""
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
    tools = [t for t in found if t not in ALLOWED_ITEMS]
    if tools:
        return FigureReading(
            version, model, items=found, reason=f"toolaanroep in de CLI-uitvoer ({tools[0]})"
        )
    if failed or returncode != 0:
        reason = (
            "de Codex-login is ongeldig of verlopen"
            if unauthorized
            else f"de Codex CLI meldde een fout (exitcode {returncode})"
        )
        return FigureReading(version, model, items=found, reason=reason)
    values = None if answer is None else proposals(_json(answer))
    if values is None:
        return FigureReading(version, model, items=found, reason="ongeldige JSON van het model")
    return FigureReading(version, model, values, found)
