"""Rapporten zoeken (rapporten-zoeken): pure regels en de zoek-CLI, zonder database.

Risico's: een rapport van een andere onderneming dat toch cijfers levert (naamcontrole), een
zoekactie die steeds dezelfde perioden vraagt, een zoek-CLI met een lokale tool of met een
AIMM-geheim in zijn omgeving, een schema-ongeldig antwoord dat toch kandidaten levert, en een
geweigerd verzoek dat toch zoekt of ophaalt.
"""

import json
import re
import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from codex_samples import MODEL, bundled
from fastapi.testclient import TestClient
from pydantic import SecretStr

from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.claude import ClaudeFigureReader, ClaudeReportFinder
from aimm.evidence.adapters.codex import CodexFigureReader, CodexReportFinder
from aimm.evidence.adapters.report_prompt import REPORT_SCHEMA
from aimm.evidence.api import report_periods
from aimm.evidence.contracts import (
    FigureProvider,
    FiscalPeriod,
    ReportFinding,
    ReportPeriod,
    ReportSearchRequest,
    WebPage,
)
from aimm.evidence.figures import names_company

_SECRETS = {
    "DATABASE_URL": "postgresql+psycopg://aimm_app:geheim@db/aimm",
    "EODHD_API_KEY": "eodhd-geheim",
    "AIMM_API_KEY": "a" * 64,
}
_REQUEST = ReportSearchRequest(
    "Koninklijke Ahold Delhaize N.V.",
    "NL0011794037",
    (ReportPeriod("kwartaal", "2025-Q1", date(2024, 12, 30), date(2025, 4, 20)),),
)
_CANDIDATE = {
    "url": "https://example.org/q1-2025.pdf",
    "title": "Q1 2025 Report",
    "source_type": "kwartaalbericht",
    "period": "2025-Q1",
}


# --- Naamcontrole (Meetbare acceptatie 3) --------------------------------------------------


@pytest.mark.parametrize(
    ("first_page", "company", "expected"),
    [
        (
            "Koninklijke Ahold Delhaize N.V.\n\nQ4 2025 Report",
            "Koninklijke Ahold Delhaize N.V.",
            True,
        ),
        # Zonder rechtsvorm, andere hoofdletters en witruimte.
        ("KONINKLIJKE  AHOLD\u00a0DELHAIZE reports", "Koninklijke Ahold Delhaize N.V.", True),
        ("Annual report of ASML Holding", "ASML Holding NV", True),
        ("Siemens results", "Siemens AG", True),
        # Een concurrent: de naam staat niet op de eerste pagina.
        ("Jumbo Groep Holding\n\nKwartaalbericht", "Koninklijke Ahold Delhaize N.V.", False),
        ("Ahold reports", "Koninklijke Ahold Delhaize N.V.", False),
    ],
)
def test_ma3_de_eerste_pagina_noemt_de_onderneming_zonder_rechtsvorm(
    first_page: str, company: str, *, expected: bool
) -> None:
    assert names_company(first_page, company) is expected


# --- Welke perioden de zoekactie vraagt (Meetbare acceptatie 5) ----------------------------


def _quarters(count: int) -> list[FiscalPeriod]:
    """`count` opeenvolgende kwartalen, het oudste eerst."""
    start = date(2020, 1, 1)
    periods = []
    for index in range(count):
        end = start + timedelta(days=90)
        periods.append(
            FiscalPeriod(
                uuid4(),
                "kwartaal",
                f"Q{index:02d}",
                start,
                end,
                "test",
                None,
                datetime(2026, 1, 1, tzinfo=UTC),
            )
        )
        start = end + timedelta(days=1)
    return periods


def test_ma5_nooit_gezochte_perioden_eerst_daarna_het_langst_geleden_gezocht() -> None:
    calendar = _quarters(14)
    open_labels = [p.label for p in calendar[1:]]  # 13 open perioden; Q00 is bruikbaar
    first = report_periods(calendar, open_labels, {})
    assert [p.label for p in first] == [f"Q{i:02d}" for i in range(13, 1, -1)]

    # De nieuwste 12 zijn gezocht: de volgende zoekrun vraagt eerst de dertiende.
    searched = dict.fromkeys((p.label for p in first), datetime(2026, 11, 1, tzinfo=UTC))
    searched["Q13"] = datetime(2026, 11, 2, tzinfo=UTC)  # het laatst gezocht
    second = report_periods(calendar, open_labels, searched)
    assert second[0].label == "Q01"
    assert "Q13" not in {p.label for p in second}
    assert len(second) == 12


# --- De zoek-CLI: tools en omgeving (Meetbare acceptatie 2 en 4) --------------------------


def _features() -> str:
    return "".join(
        f"{name:<40} stable             true\n" for name in ("fast_mode", "unified_exec")
    )


_CATALOG_ARG = re.compile(r'model_catalog_json="(.+)"')


def _codex(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    items: tuple[str, ...],
    answer: str,
    **cli: Any,
) -> list[dict[str, Any]]:
    """Een nep-Codex-CLI; elke beurt bewaart de inhoud van zijn eigen catalogus (`catalog`).
    `cli` gaat naar `bundled`: een eigen ingebouwde catalogus (`stdout`) of de tools die de
    toolcontrole aangeboden krijgt (`tools`)."""
    (tmp_path / "auth.json").write_text("{}", encoding="utf-8")
    calls: list[dict[str, Any]] = []

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append({"command": command, **kwargs})
        if (models := bundled(command, **cli)) is not None:
            return models
        found = [m for part in command if (m := _CATALOG_ARG.fullmatch(part))]
        if found:
            calls[-1]["catalog"] = json.loads(Path(found[0].group(1)).read_text("utf-8"))
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "codex-cli 0.169.0\n", "")
        if command[1:3] == ["features", "list"]:
            return subprocess.CompletedProcess(command, 0, _features(), "")
        events = [{"type": "item.completed", "item": {"type": item}} for item in items]
        events.append({"type": "item.completed", "item": {"type": "agent_message", "text": answer}})
        return subprocess.CompletedProcess(command, 0, "\n".join(map(json.dumps, events)), "")

    monkeypatch.setattr("aimm.evidence.adapters.codex.subprocess.run", fake_run)
    return calls


def _without_paths(command: list[str]) -> list[str]:
    """De argumenten zonder de tijdelijke paden van schema, werkmap en catalogus."""
    return [
        _CATALOG_ARG.sub("model_catalog_json", part) for part in command if not part.startswith("/")
    ]


def test_ma4_codex_zoekt_alleen_met_web_search_live_en_verder_de_vlaggen_van_cijfers_lezen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, value in _SECRETS.items():
        monkeypatch.setenv(name, value)
    calls = _codex(
        tmp_path, monkeypatch, ("reasoning", "web_search"), json.dumps({"candidates": [_CANDIDATE]})
    )

    found = CodexReportFinder(tmp_path).find(_REQUEST)

    assert found.reason is None
    assert [c.url for c in found.candidates] == [_CANDIDATE["url"]]
    for call in calls:
        assert set(call["env"]) == {"PATH", "HOME", "CODEX_HOME"}
        assert not any(value in json.dumps(call["env"]) for value in _SECRETS.values())
    search = calls[-1]["command"]
    figures = CodexFigureReader(tmp_path).command(Path("/s"), Path("/w"), (), Path("/c"))
    expected = [
        'web_search="live"' if part == 'web_search="disabled"' else part
        for part in _without_paths(figures)
    ]
    assert _without_paths(search) == expected
    features = [c["command"] for c in calls if c["command"][1:3] == ["features", "list"]]
    assert features
    assert all('web_search="live"' in command for command in features)
    # Geen code mode (elke tool via de lokale host), bestandstool, subagents of klok: alleen de
    # modelregel zonder die velden.
    local = {"tool_mode", "apply_patch_tool_type", "multi_agent_version"}
    model = {k: v for k, v in MODEL.items() if k not in local} | {
        "experimental_supported_tools": []
    }
    assert calls[-1]["catalog"] == {"models": [model]}
    assert "tools.experimental_request_user_input.enabled=false" in search


def test_ma4_een_lokale_tool_in_de_toolcontrole_start_geen_codex_beurt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review R3-F1: de beurt bood subagent- en vraagtools aan; de uitvoercontrole kwam pas na de
    # beurt.
    calls = _codex(
        tmp_path,
        monkeypatch,
        ("web_search",),
        json.dumps({"candidates": [_CANDIDATE]}),
        tools=("collaboration.spawn_agent",),
    )

    found = CodexReportFinder(tmp_path).find(_REQUEST)

    assert (found.candidates, found.reason) == (
        (),
        "Codex-tool niet uit te zetten: collaboration.spawn_agent",
    )
    turns = [c for c in calls if c["command"][1] == "exec"]
    assert len(turns) == 1  # alleen de toolcontrole, tegen de eigen provider
    assert 'model_provider="aimm_toolcontrole"' in turns[0]["command"]


def test_ma4_zonder_modelregel_in_de_ingebouwde_catalogus_start_geen_codex_beurt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _codex(
        tmp_path,
        monkeypatch,
        ("web_search",),
        json.dumps({"candidates": [_CANDIDATE]}),
        stdout=json.dumps({"models": [{"slug": "ander-model"}]}),
    )

    found = CodexReportFinder(tmp_path).find(_REQUEST)

    assert (found.candidates, found.reason) == ((), "Codex-modelgegevens onbekend")
    assert not [c for c in calls if c["command"][1] == "exec"]


@pytest.mark.parametrize(
    ("items", "answer", "reason"),
    [
        (("command_execution",), json.dumps({"candidates": []}), "toolaanroep"),
        ((), json.dumps({"candidates": [_CANDIDATE | {"extra": 1}]}), "ongeldige JSON"),
        ((), json.dumps({"candidates": [_CANDIDATE | {"source_type": "transcript"}]}), "ongeldige"),
        ((), "geen json", "ongeldige JSON"),
    ],
)
def test_ma2_een_lokale_tool_of_een_schema_ongeldig_antwoord_levert_geen_kandidaat(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    items: tuple[str, ...],
    answer: str,
    reason: str,
) -> None:
    _codex(tmp_path, monkeypatch, items, answer)

    found = CodexReportFinder(tmp_path).find(_REQUEST)

    assert found.candidates == ()
    assert found.reason is not None
    assert reason in found.reason


def test_ma4_claude_zoekt_met_alleen_websearch_en_vier_variabelen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name, value in _SECRETS.items():
        monkeypatch.setenv(name, value)
    calls: list[dict[str, Any]] = []

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append({"command": command, **kwargs})
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "2.1.326 (Claude Code)\n", "")
        result = {
            "type": "result",
            "is_error": False,
            "permission_denials": [],
            "structured_output": {"candidates": [_CANDIDATE]},
        }
        return subprocess.CompletedProcess(command, 0, json.dumps(result), "")

    monkeypatch.setattr("aimm.evidence.adapters.claude.subprocess.run", fake_run)

    found = ClaudeReportFinder("synthetische-login", "m").find(_REQUEST)

    assert found.reason is None
    assert len(found.candidates) == 1
    for call in calls:
        assert set(call["env"]) == {"PATH", "HOME", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN"}
    command = calls[-1]["command"]
    figures = ClaudeFigureReader("t", "m").command(REPORT_SCHEMA)
    tools = figures.index("--tools")
    assert command[: tools + 1] == figures[: tools + 1]
    assert command[tools + 1 : tools + 4] == ["WebSearch", "--allowedTools", "WebSearch"]
    assert command[tools + 4 :] == figures[tools + 2 :]
    assert json.loads(command[5]) == REPORT_SCHEMA


# --- Toegang (Beschermde invarianten) -------------------------------------------------------


class _Spy:
    """Zoeker en webbron die elke aanroep tellen."""

    provider: FigureProvider = "codex"

    def __init__(self) -> None:
        self.calls = 0

    def find(self, request: ReportSearchRequest) -> ReportFinding:
        self.calls += 1
        return ReportFinding(None, None)

    def fetch(self, url: str) -> WebPage:
        self.calls += 1
        raise AssertionError(url)


def test_een_geweigerd_verzoek_zoekt_en_haalt_niets_op() -> None:
    spy = _Spy()
    runtime = Runtime(
        Settings(database_url="postgresql+psycopg://aimm:x@127.0.0.1:1/aimm"),
        web=spy,
        finder=spy,
    )
    origin = "http://aimm-dev.localhost:8504"
    client = TestClient(
        build_app(runtime, AuthSettings(api_key=SecretStr("a" * 64), web_origin=origin))
    )
    path = f"/api/v1/securities/{uuid4()}/report-searches"

    for headers in ({}, {"Authorization": "Bearer fout", "Origin": origin}, {"Origin": origin}):
        assert client.post(path, headers=headers).status_code == 401

    assert spy.calls == 0
