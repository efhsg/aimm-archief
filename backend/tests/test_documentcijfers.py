"""Cijfers uit documenten (documentcijfers): pure regels, zonder database of CLI.

Risico's: een waarde die niet op haar pagina staat of aan de verkeerde regel hangt, een
getalnotatie die stil verkeerd wordt gelezen (duizendtal of decimaal, teken), een
afrondingsmarge die niet past bij het getoonde getal, en een CLI-proces dat geheimen erft,
tools kan gebruiken of een toolaanroep ongemerkt laat passeren. Bij de providers
(ai-providers): een Claude-proces dat geheimen erft of een API-sleutelroute volgt, een
mislukt Claude-resultaat dat toch waarden levert, en een Codex-beurt met een feature buiten
de vaste lijst. Bij cijfers bijwerken: een document dat na een nieuwe catalogusversie niet
opnieuw wordt gelezen, of een ingetrokken document of ander brontype dat toch wordt gelezen.
"""

import json
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from codex_samples import bundled

from aimm.ai.codex import codex_usage
from aimm.application import use_cases
from aimm.application.evidence import Evidence
from aimm.evidence.adapters.claude import ClaudeFigureReader
from aimm.evidence.adapters.codex import CodexFigureReader, reading
from aimm.evidence.adapters.figure_prompt import SCHEMA, prompt
from aimm.evidence.contracts import (
    AiTurn,
    AiUsage,
    Document,
    DocumentExtraction,
    FigureCell,
    FigureEvidenceCell,
    FigureProposal,
    FigureQuestion,
    FigureReading,
    FigureRequest,
    FigureRun,
    FigureRunStatus,
)
from aimm.normalization.api import (
    REREAD_REASON,
    _cell_value,
    outdated_figure_documents,
    ran_at_text,
    read_in_parts,
)
from aimm.normalization.catalog import CATALOG, CATALOG_VERSION
from aimm.normalization.figures import (
    FIGURE_READ_VERSION,
    check_cells,
    check_figure,
    most_precise,
    shown_number,
)

_CONCEPTS = {c.key: c for c in CATALOG}
_NON_NEGATIVE = _CONCEPTS["netto_omzet"]
_FREE = next(c for c in CATALOG if c.unit == "bedrag" and c.sign == "vrij")


def _proposal(
    label: str, shown: str, *, column: str = "2025", scale: int = 1_000_000, currency: str = "EUR"
) -> FigureProposal:
    return FigureProposal("netto_omzet", "2025", 1, label, column, shown, scale, currency)


# --- Paginabinding (Meetbare acceptatie 1) -----------------------------------------------

_PAGE = (
    "€ million                2025\nNet sales            100      120\nOperating income      10\n"
)


@pytest.mark.parametrize(
    ("proposal", "page"),
    [
        (_proposal("Operating income", "100"), _PAGE),
        (_proposal("Net sales", "100", currency="USD"), _PAGE),
    ],
)
def test_ma1_een_waarde_buiten_haar_regel_of_zonder_kop_schaal_of_valuta_wordt_afgewezen(
    proposal: FigureProposal, page: str
) -> None:
    assert isinstance(check_figure(proposal, page, _NON_NEGATIVE), str)


def test_valuta_als_woord_op_de_pagina() -> None:
    page = "in millions of {}   2025\nNet sales   120"
    euros = check_figure(_proposal("Net sales", "120"), page.format("euros"), _NON_NEGATIVE)
    dollars = check_figure(_proposal("Net sales", "120"), page.format("dollars"), _NON_NEGATIVE)

    assert not isinstance(euros, str)
    assert euros.value == Decimal(120_000_000)
    assert isinstance(dollars, str)


def test_ma1_regel_kolomkop_schaal_en_valuta_op_de_pagina_geven_de_waarde() -> None:
    euro = check_figure(
        _proposal("Operating profit", "120"), "€m 2025\nOperating profit 120", _NON_NEGATIVE
    )
    francs = check_figure(
        _proposal("Operating profit", "120", currency="CHF"),
        "CHF Mio.   2025\nOperating profit   120",
        _NON_NEGATIVE,
    )
    # Een kop over twee regels en een voetnootcijfer direct achter het label tellen mee.
    split = check_figure(
        _proposal("Underlying operating income", "994", column="Q4 2025"),
        "€ million       Q4\n                2025\nUnderlying operating income1   994   (12)\n",
        _NON_NEGATIVE,
    )

    assert not isinstance(euro, str)
    assert euro.value == Decimal(120_000_000)
    assert not isinstance(francs, str)
    assert francs.value == Decimal(120_000_000)
    assert not isinstance(split, str)
    assert (split.value, split.line) == (
        Decimal(994_000_000),
        "Underlying operating income1 994 (12)",
    )


# Het eigenaarsbesluit bij R4-F1: hele cellen uit ruwe layout, teken uit de broncel.


# Het eigenaarsbesluit bij R5-F1: de getoonde tekst past mét teken of haakjes op de cel.


# Echte volledige pagina's, ongewijzigd uit pdftotext -enc UTF-8 -layout.
# Bron: https://www.vfb.be/Media/Default/pdf/aholddelhaizeq42025summaryreport.pdf
# PDF SHA-256: 175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd
@pytest.mark.parametrize(
    ("combination", "position", "label", "shown", "expected"),
    [
        (
            ("underlying_bedrijfsresultaat", "2025-Q4"),
            6,
            "Underlying operating income",
            "994",
            994_000_000,
        ),
        (
            ("operationele_kasstroom", "2025-Q4"),
            17,
            "Net cash from operating activities",
            "701",
            None,
        ),
    ],
)
def test_ma7_hele_cellen_op_de_echte_rapportpaginas(
    combination: tuple[str, str], position: int, label: str, shown: str, expected: int | None
) -> None:
    concept, period = combination
    page = (
        Path(__file__).parent / "fixtures" / "ahold-q4-2025" / f"page-{position}.txt"
    ).read_text()
    proposal = FigureProposal(
        concept,
        period,
        position,
        label,
        "Q4 2025" if "Q4" in period else "2025",
        shown,
        1_000_000,
        "EUR",
    )
    result = check_figure(proposal, page, _CONCEPTS[concept])
    if expected is None:
        assert isinstance(result, str)
    else:
        assert not isinstance(result, str)
        assert result.value == Decimal(expected)
        assert result.line.startswith(label)


# Het eigenaarsbesluit bij R5-F3: de vraag laat alleen actieve eigen automatische waarden weg.


# --- Getalnotatie, teken en afronding (Meetbare acceptatie 2) ----------------------------


@pytest.mark.parametrize(
    ("shown", "expected"),
    [("1.234,5", Decimal("1234.5")), ("1,2,3", None)],
)
def test_ma2_getalnotatie(shown: str, expected: Decimal | None) -> None:
    number = shown_number(shown)

    assert (None if number is None else number.magnitude) == expected


def test_ma2_schaal_en_teken_bepalen_de_waarde() -> None:
    page = "€ million 2025\nNet sales 1,234\nResult (56)\n"

    total = check_figure(_proposal("Net sales", "1,234"), page, _NON_NEGATIVE)
    plain = check_figure(_proposal("Result", "(56)"), page, _NON_NEGATIVE)
    signed = check_figure(_proposal("Result", "(56)"), page, _FREE)

    assert not isinstance(total, str)
    assert total.value == Decimal(1_234_000_000)
    assert not isinstance(plain, str)
    assert plain.value == Decimal(56_000_000)
    assert not isinstance(signed, str)
    assert signed.value == Decimal(-56_000_000)


def test_som_bronnen_volgen_de_tekenregel_van_de_cijferrun() -> None:
    """Documentketen 2b: de cellen van een som tellen op tot de vastgelegde waarde."""
    cells = [
        FigureEvidenceCell(p, f"Net sales {s}", "2025", s, 1_000_000)
        for p, s in [(3, "(600)"), (4, "(634)")]
    ]

    omzet = [_cell_value(cell, "netto_omzet") for cell in cells]
    vrij = [_cell_value(cell, _FREE.key) for cell in cells]

    assert omzet == [Decimal(600_000_000), Decimal(634_000_000)]
    assert sum(omzet) == Decimal(1_234_000_000)
    assert vrij == [Decimal(-600_000_000), Decimal(-634_000_000)]


def test_automatische_start_volgt_de_uitkomst_van_de_rondecontrole() -> None:
    """Documentketen 2b: alleen een run die de rondecontrole na de laatste uitleesronde liet
    mislukken (eindtijd onder haar lock, dus na de tekst) houdt de automatische start tegen."""
    t = datetime(2026, 12, 10, 12, tzinfo=UTC)
    document = Document(
        uuid4(), uuid4(), "q4.pdf", "application/pdf", 1, "0" * 64, t, "kwartaalbericht", None
    )
    text = DocumentExtraction(
        document.id, uuid4(), "gereed", "vast", "1", 2, 0, None, t, t.replace(minute=5), uuid4()
    )

    def after(status: FigureRunStatus, reason: str | None, minute: int) -> bool:
        run = FigureRun(
            uuid4(),
            document.id,
            status,
            t,
            "claude",
            t.replace(minute=minute),
            reason,
        )
        return ran_at_text(replace(document, extraction=text, figures=run))

    # Faalgeval: de rondecontrole na de nieuwe tekst liet de run mislukken.
    assert after("mislukt", REREAD_REASON, 6)
    # Normaal: die run eindigde vóór een latere ronde, of las nog zijn eigen ronde en eindigde
    # (na zijn controle) ná de eindtijd die de nieuwe ronde vóór haar lock nam.
    assert not after("mislukt", REREAD_REASON, 4)
    assert not after("gereed", None, 6)


# --- De CLI: omgeving, rechten en uitvoer (Meetbare acceptatie 6 en 8) --------------------


def test_ma8_de_cli_krijgt_alleen_pad_home_en_loginmap_en_start_read_only_zonder_tools(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    secrets = {
        "DATABASE_URL": "postgresql+psycopg://aimm_app:geheim@db/aimm",
        "EODHD_API_KEY": "eodhd-geheim",
        "AIMM_API_KEY": "a" * 64,
    }
    for name, value in secrets.items():
        monkeypatch.setenv(name, value)
    (tmp_path / "auth.json").write_text("{}", encoding="utf-8")
    calls: list[dict[str, Any]] = []

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append({"command": command, **kwargs})
        if (models := bundled(command)) is not None:
            return models
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "codex-cli 0.169.0\n", "")
        if command[1:3] == ["features", "list"]:
            off = {command[i + 1] for i, part in enumerate(command) if part == "--disable"}
            state = "false" if "shell_tool" in off else "true"
            return subprocess.CompletedProcess(command, 0, _features(shell_tool=state), "")
        answer = json.dumps({"other_company": False, "values": [], "quotes": []})
        event = {"type": "item.completed", "item": {"type": "agent_message", "text": answer}}
        return subprocess.CompletedProcess(command, 0, json.dumps(event) + "\n", "")

    monkeypatch.setattr("aimm.ai.codex.subprocess.run", fake_run)
    question = FigureQuestion(
        "netto_omzet", "Netto-omzet", "niet-negatief", "2025", None, date(2025, 12, 28)
    )

    result = CodexFigureReader(tmp_path).read(FigureRequest(uuid4(), (question,), ("p1",)))

    assert result.reason is None
    for call in calls:
        assert set(call["env"]) == {"PATH", "HOME", "CODEX_HOME"}
        assert not any(value in json.dumps(call["env"]) for value in secrets.values())
    command = calls[-1]["command"]
    assert command[command.index("--sandbox") + 1] == "read-only"
    assert {"--ephemeral", "--ignore-user-config"} <= set(command)
    disabled = {command[i + 1] for i, part in enumerate(command) if part == "--disable"}
    assert disabled == {"shell_tool"}


def _features(**states: str) -> str:
    """Uitvoer van `codex features list`: `unified_exec` en `fast_mode` staan in de vaste lijst."""
    states = {"fast_mode": "true", "unified_exec": "true", "apps": "false"} | states
    return "".join(f"{name:<40} stable             {state}\n" for name, state in states.items())


def _codex_features(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, listing: Any
) -> tuple[CodexFigureReader, list[list[str]]]:
    """Een Codex-lezer met nep-CLI; `listing(disabled)` geeft (exitcode, uitvoer) van de lijst."""
    (tmp_path / "auth.json").write_text("{}", encoding="utf-8")
    turns: list[list[str]] = []

    def fake_run(command: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        if (models := bundled(command)) is not None:
            return models
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "codex-cli 0.170.0\n", "")
        disabled = {command[i + 1] for i, part in enumerate(command) if part == "--disable"}
        if command[1:3] == ["features", "list"]:
            returncode, stdout = listing(disabled)
            return subprocess.CompletedProcess(command, returncode, stdout, "")
        turns.append(command)
        return subprocess.CompletedProcess(
            command,
            0,
            _events(_message('{"other_company": false, "values": [], "quotes": []}')),
            "",
        )

    monkeypatch.setattr("aimm.ai.codex.subprocess.run", fake_run)
    return CodexFigureReader(tmp_path), turns


_REQUEST = FigureRequest(
    uuid4(),
    (
        FigureQuestion(
            "netto_omzet", "Netto-omzet", "niet-negatief", "2025", None, date(2025, 12, 28)
        ),
    ),
    ("p1",),
)


@pytest.mark.parametrize(
    ("listing", "reason"),
    [(lambda _: (0, _features(new_tool="true")), "Codex-feature niet uit te zetten: new_tool")],
)
def test_ma4_een_feature_die_aan_blijft_of_een_onbekende_lijst_start_geen_beurt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, listing: Any, reason: str
) -> None:
    reader, turns = _codex_features(tmp_path, monkeypatch, listing)

    result = reader.read(_REQUEST)

    assert (result.reason, result.cli_version, result.model) == (reason, "0.170.0", None)
    assert turns == []


# --- Claude: vlaggen, omgeving en uitkomst (ai-providers, Meetbare acceptatie 1 tot 3) -----


def _claude_cli(
    monkeypatch: pytest.MonkeyPatch, stdout: str | list[str], returncode: int = 0
) -> list[dict[str, Any]]:
    """Een nagebootste Claude CLI; een lijst geeft per beurt de volgende uitvoer."""
    calls: list[dict[str, Any]] = []

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append({"command": command, **kwargs})
        if (models := bundled(command)) is not None:
            return models
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "2.1.326 (Claude Code)\n", "")
        out = stdout.pop(0) if isinstance(stdout, list) else stdout
        return subprocess.CompletedProcess(command, returncode, out, "")

    monkeypatch.setattr("aimm.ai.claude.subprocess.run", fake_run)
    return calls


def _result(**fields: Any) -> str:
    base = {
        "type": "result",
        "is_error": False,
        "permission_denials": [],
        "structured_output": {"other_company": False, "values": [], "quotes": []},
    }
    return json.dumps(base | fields)


def test_ma1_claude_draait_met_vaste_vlaggen_en_alleen_vier_variabelen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name, value in {
        "DATABASE_URL": "postgresql+psycopg://aimm_app:geheim@db/aimm",
        "EODHD_API_KEY": "eodhd-geheim",
        "AIMM_API_KEY": "a" * 64,
    }.items():
        monkeypatch.setenv(name, value)
    calls = _claude_cli(monkeypatch, _result())

    login = "synthetische-login"
    result = ClaudeFigureReader(login, "claude-sonnet-5-5").read(_REQUEST)

    assert result.reason is None
    assert (result.cli_version, result.model, result.items) == ("2.1.326", "claude-sonnet-5-5", ())
    for call in calls:
        assert set(call["env"]) == {"PATH", "HOME", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN"}
        assert call["env"]["CLAUDE_CODE_OAUTH_TOKEN"] == login
    command = calls[-1]["command"]
    assert command == [
        "claude",
        "-p",
        "--output-format",
        "json",
        "--json-schema",
        command[5],
        "--tools",
        "",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--setting-sources",
        "",
        "--disable-slash-commands",
        "--model",
        "claude-sonnet-5-5",
    ]
    assert json.loads(command[5]) == SCHEMA


@pytest.mark.parametrize(
    "reader",
    [
        ClaudeFigureReader(None, "m"),
        ClaudeFigureReader("token", "m", forbidden=("ANTHROPIC_API_KEY",)),
    ],
)
def test_ma2_zonder_token_of_met_een_api_sleutelroute_start_geen_claude(
    monkeypatch: pytest.MonkeyPatch, reader: ClaudeFigureReader
) -> None:
    calls = _claude_cli(monkeypatch, _result())

    result = reader.read(_REQUEST)

    assert result.reason
    assert (result.proposals, result.cli_version, result.model) == ((), None, None)
    assert calls == []


@pytest.mark.parametrize(
    ("stdout", "returncode", "reason"),
    [
        (
            _result(is_error=True, api_error_status=401, result="OAuth token is invalid"),
            1,
            "Claude-login verlopen of ingetrokken",
        ),
        ("geen JSON", 0, None),
    ],
)
def test_ma3_een_mislukt_of_ongeldig_claude_resultaat_geeft_een_vaste_reden(
    monkeypatch: pytest.MonkeyPatch, stdout: str, returncode: int, reason: str | None
) -> None:
    _claude_cli(monkeypatch, stdout, returncode)

    result = ClaudeFigureReader("token", "m").read(_REQUEST)

    assert result.reason is not None
    assert reason is None or result.reason == reason
    assert "OAuth" not in result.reason
    assert result.proposals == ()


def _schema_value(**fields: Any) -> dict[str, Any]:
    """Een voorstel volgens het schema; `fields` vervangt of voegt toe."""
    base = {
        "concept": "netto_omzet",
        "period": "2025",
        "page": 1,
        "label": "Netto-omzet",
        "column": "2025",
        "shown": "1,234",
        "scale": 1_000_000,
        "currency": "EUR",
        "added_cells": [],
    }
    return base | fields


def _events(*events: dict[str, Any]) -> str:
    return "".join(json.dumps(event) + "\n" for event in events)


def _message(text: str) -> dict[str, Any]:
    return {"type": "item.completed", "item": {"type": "agent_message", "text": text}}


# --- Verbruik per AI-beurt (bugfix ai-beurten-op-afroep-en-gemeten) -----------------------


def _recorded() -> tuple[list[AiTurn], use_cases.OpenEvidence]:
    """Een Evidence die alleen vastgelegde AI-beurten bewaart, zonder database."""
    turns: list[AiTurn] = []

    @contextmanager
    def open_evidence() -> Iterator[Evidence]:
        yield cast(Evidence, SimpleNamespace(record_ai_turn=turns.append))

    return turns, open_evidence


def _usage(input_tokens: int, cost: str) -> str:
    return _result(
        usage={
            "input_tokens": input_tokens,
            "cache_read_input_tokens": 3400,
            "cache_creation_input_tokens": 560,
            "output_tokens": 78,
        },
        total_cost_usd=float(cost),
    )


def _claude_usage(input_tokens: int, cost: str) -> AiUsage:
    return AiUsage("claude", "claude-sonnet-5-5", input_tokens, 3400, 560, 78, Decimal(cost))


@pytest.mark.parametrize(
    ("stdouts", "expected"),
    [
        (
            [_usage(12, "0.0123"), _usage(40, "0.02")],
            [_claude_usage(12, "0.0123"), _claude_usage(40, "0.02")],
        ),
        ([_result()], [AiUsage("claude", "claude-sonnet-5-5")]),
    ],
)
def test_claude_legt_per_beurt_in_een_cijferrun_het_verbruik_vast_ook_zonder_usage(
    monkeypatch: pytest.MonkeyPatch, stdouts: list[str], expected: list[AiUsage]
) -> None:
    monkeypatch.setattr("aimm.normalization.figures.FIGURE_TEXT_MAX_CHARS", 2)
    _claude_cli(monkeypatch, stdouts)
    turns, open_evidence = _recorded()
    security_id = uuid4()
    reader = ClaudeFigureReader("token", "claude-sonnet-5-5")
    request = replace(_REQUEST, pages=("p1", "p2")[: len(stdouts)])

    result = read_in_parts(
        request, lambda part: use_cases._read_figures(reader, part, open_evidence, security_id)
    )

    assert (result.reason, result.rejections) == (None, ())
    assert [(t.kind, t.security_id, t.usage) for t in turns] == [
        ("cijfers lezen", security_id, usage) for usage in expected
    ]


@pytest.mark.parametrize(
    ("stdout", "expected"),
    [
        (
            _events(
                {"type": "thread.started", "thread_id": "t"},
                {
                    "type": "turn.completed",
                    "usage": {
                        "input_tokens": 9000,
                        "cached_input_tokens": 8000,
                        "output_tokens": 300,
                        "reasoning_output_tokens": 120,
                    },
                },
            ),
            AiUsage("codex", "gpt-6.1-sol", 9000, 8000, None, 300),
        ),
        (
            _events({"type": "turn.failed", "error": {"message": "x"}}),
            AiUsage("codex", "gpt-6.1-sol"),
        ),
    ],
)
def test_codex_verbruik_komt_uit_turn_completed_en_blijft_anders_leeg(
    stdout: str, expected: AiUsage
) -> None:
    assert codex_usage(stdout, "gpt-6.1-sol") == expected


@pytest.mark.parametrize(
    ("returncode", "stdout"),
    [
        (
            0,
            _events(
                {"type": "item.completed", "item": {"type": "command_execution"}},
                _message('{"other_company": false, "values": [], "quotes": []}'),
            ),
        ),
        (
            0,
            _events(
                _message(
                    json.dumps(
                        {
                            "other_company": False,
                            "values": [_schema_value(), _schema_value(scale=42)],
                            "quotes": [],
                        }
                    )
                )
            ),
        ),
    ],
)
def test_ma6_een_toolaanroep_ongeldige_json_of_cli_fout_geeft_een_reden(
    returncode: int, stdout: str
) -> None:
    result = reading("0.169.0", "model", returncode, stdout)

    assert result.reason is not None
    assert result.proposals == ()


@pytest.mark.parametrize(
    ("stderr", "reason"),
    [
        (
            "Error: turn/start: turn/start failed: Input exceeds the maximum length of 1048576"
            ' characters. (code -32602), data: {"input": "x"}\n',
            "de Codex CLI meldde een fout (exitcode 1): Input exceeds the maximum length of"
            " 1048576 characters.",
        ),
        *(
            (
                "Error: turn/start: turn/start failed: Input exceeds the maximum length of"
                f" 1048576 characters. (code -32602), data: {data}\n",
                "de Codex CLI meldde een fout (exitcode 1): Input exceeds the maximum length of"
                " 1048576 characters.",
            )
            for data in ('{"input":"failed: documenttekst"}', '{"input":"1401"}')
        ),
        *(
            (error, "de Codex-login is ongeldig of verlopen")
            for error in (
                "Error: unexpected status 401 Unauthorized\n",
                "Error: turn/start: turn/start failed: Unauthorized (code 401), data: {}\n",
            )
        ),
        ("", "de Codex CLI meldde een fout (exitcode 1)"),
    ],
)
def test_een_cli_fout_noemt_de_foutzin_van_stderr(stderr: str, reason: str) -> None:
    """Bugfix codex-melding-zichtbaar: de eigen foutzin van de CLI, zonder ingesloten data."""
    assert reading("0.169.0", "model", 1, "", stderr).reason == reason


# --- Cijfers bijwerken na een nieuwe catalogusversie (bugfix 01) --------------------------


# --- Grote jaarverslagen (esef-tags-en-grote-jaarverslagen) -------------------------------

_PAGE_100K = "€ million 2025\n" + "x" * 99_985  # een pagina van 100.000 tekens


def _at(position: int) -> FigureProposal:
    return FigureProposal("netto_omzet", "2025", position, "Net sales", "2025", "1", 1, "EUR")


def _parts_run(
    script: list[FigureReading],
) -> tuple[FigureReading, list[FigureRequest]]:
    """Een document van 700.000 tekens met een neplezer die per deel de volgende uitkomst geeft."""
    request = FigureRequest(uuid4(), _REQUEST.questions, (_PAGE_100K,) * 7, company="ASML Holding")
    asked: list[FigureRequest] = []

    def read(part: FigureRequest) -> FigureReading:
        asked.append(part)
        return script.pop(0)

    return read_in_parts(request, read), asked


def test_een_groot_document_wordt_per_deel_gelezen_met_documentpaginas() -> None:
    reading, asked = _parts_run(
        [
            FigureReading("1", "m", (_at(2),)),
            FigureReading("1", "m", reason="time-out"),
            FigureReading("1", "m", (_at(7), _at(2))),
        ]
    )

    assert [(part.first, len(part.pages)) for part in asked] == [(1, 3), (4, 3), (7, 1)]
    assert '"page": 7' in prompt(asked[2]) and '"page": 1,' not in prompt(asked[2])
    assert reading.reason is None
    assert [p.position for p in reading.proposals] == [2, 7]
    assert [r.reason for r in reading.rejections] == [
        "positie 2 valt buiten deel 3 (pagina 7 tot en met 7)",
        "deel 2: time-out",
    ]


def test_andere_onderneming_in_een_deel_laat_geen_deel_tellen() -> None:
    reading, _ = _parts_run(
        [
            FigureReading("1", "m", (_at(2),)),
            FigureReading("1", "m", (_at(5),)),
            FigureReading("1", "m", other_company=True),
        ]
    )

    assert reading.reason == "deel 3: de tekst gaat over een andere onderneming dan ASML Holding"
    assert reading.proposals == ()


_DEBT_PAGE = "€ million  2025\nLong-term debt  2,709.0\nLoans and borrowings  1,681.9\n"


@pytest.mark.parametrize(
    ("label", "shown", "column", "expected"),
    [
        ("Loans and borrowings", "1,681.9", "2025", Decimal("4390.9") * 1_000_000),
        ("Other debt", "1,681.9", "2025", None),
        # Dezelfde cel twee keer, ook onder een andere kolomkop die op de pagina staat.
        ("Long-term debt", "2,709.0", "2025", None),
        ("Long-term debt", "2,709.0", "25", None),
    ],
)
def test_een_som_telt_alleen_met_echte_cellen(
    label: str, shown: str, column: str, expected: Decimal | None
) -> None:
    # ASML 2025, p. 272: bruto schuld zonder leases als som van twee balansregels.
    second = FigureCell(1, label, column, shown, 1_000_000)
    proposal = replace(_proposal("Long-term debt", "2,709.0"), added=(second,))

    checked = check_cells(proposal, [_DEBT_PAGE], _NON_NEGATIVE)

    if expected is None:
        assert isinstance(checked, str) and checked.startswith("cel p. 1: ")
    else:
        assert not isinstance(checked, str)
        assert sum(figure.value for _, figure in checked) == expected


def test_twee_gelijke_cellen_op_een_regel_tellen_elk_een_keer() -> None:
    # Twee kolommen met elk 100,0 op dezelfde regel: beide tellen, een derde keer niet.
    page = "€ million  Long-term  Short-term\nBorrowings  100.0  100.0\n"
    short = FigureCell(1, "Borrowings", "Short-term", "100.0", 1_000_000)
    proposal = replace(_proposal("Borrowings", "100.0", column="Long-term"), added=(short,))

    both = check_cells(proposal, [page], _NON_NEGATIVE)
    thrice = check_cells(replace(proposal, added=(short, short)), [page], _NON_NEGATIVE)

    assert not isinstance(both, str)
    assert sum(figure.value for _, figure in both) == 200_000_000
    assert thrice == "cel p. 1: de cel staat twee keer in de som"


_ROUNDED_PAGE = "€ million / billion  2025\nA  2.7\nB  2,743.1\nC  2,712.0\n"


@pytest.mark.parametrize(
    ("cells", "expected"),
    [
        ([("A", "2.7", 1_000_000_000), ("B", "2,743.1", 1_000_000)], 1),
        (
            [("A", "2.7", 1_000_000_000), ("B", "2,743.1", 1_000_000), ("C", "2,712.0", 1_000_000)],
            None,
        ),
    ],
)
def test_afgerond_en_exact_geeft_de_preciezste_waarde(
    cells: list[tuple[str, str, int]], expected: int | None
) -> None:
    checked = [
        check_figure(_proposal(label, shown, scale=scale), _ROUNDED_PAGE, _NON_NEGATIVE)
        for label, shown, scale in cells
    ]
    assert all(not isinstance(figure, str) for figure in checked)

    found = most_precise([(f.value, f.rounding) for f in checked if not isinstance(f, str)])

    assert found == expected


# --- Leesversie (spec 38) ------------------------------------------------------------------


def test_een_lagere_leesversie_maakt_een_gelezen_document_verouderd() -> None:
    document = Document(
        uuid4(),
        uuid4(),
        "q4.pdf",
        "application/pdf",
        1,
        "0" * 64,
        datetime(2026, 12, 4, tzinfo=UTC),
        "kwartaalbericht",
        None,
    )
    current = (document.id, "gereed", CATALOG_VERSION, FIGURE_READ_VERSION)
    older = (document.id, "gereed", CATALOG_VERSION, FIGURE_READ_VERSION - 1)
    assert outdated_figure_documents((document,), (current,)) == ()
    assert outdated_figure_documents((document,), (older,)) == (document.id,)


# --- Cijfers uit HTML-tabellen (bugfix html-tabelcijfers) ----------------------------------

# Passages 4434 tot en met 4440 van `asml-20221231.html` (sec.gov), letterlijk uit `html_passages`.
_ASML_2022_LEASES = (
    "Lease liabilities are split between current and non-current. The non-current portion "
    "mainly consists of properties and warehouses. For the year ended December 31, 2022, "
    "Lease liabilities under an operating lease arrangement increased by €35.0 million, mainly "
    "due to new leases of warehouses that commenced during 2022.",
    "Year ended December 31 (€, in millions) | 2021 |  | 2022",
    "Current | 46.6 |  |  | 47.6 |",
    "Non-current | 120.3 |  |  | 151.5 |",
    "Lease liabilities | 166.9 |  |  | 199.1 |",
    "The Consolidated Statements of Operations include the following depreciation charges "
    "relating to these leases:",
    "Year ended December 31 (€, in millions) | 2020 | 2021 |  | 2022",
)


_HEADER = _ASML_2022_LEASES[1]
_ROW = _ASML_2022_LEASES[4]


@pytest.mark.parametrize(
    ("pages", "position", "html", "column", "expected"),
    [
        (_ASML_2022_LEASES, 5, True, "2022", Decimal(199_100_000)),
        (_ASML_2022_LEASES, 5, True, "2020", "kolomkop '2020' staat niet op die pagina"),
        # PDF of tekst: de celgrens blijft zoals hij was.
        (
            (_ASML_2022_LEASES[0], f"{_HEADER}\n{_ROW}"),
            2,
            False,
            "2022",
            "regellabel en getal '199.1' staan niet samen op één regel van die pagina",
        ),
        # HTML-passage zonder ` | `: geen tabelrij, de controle per passage blijft.
        (
            (_ASML_2022_LEASES[0], _HEADER, "Lease liabilities 199.1"),
            3,
            True,
            "2022",
            "kolomkop '2022' staat niet op die pagina",
        ),
    ],
)
def test_html_tabelrij_toetst_kop_schaal_en_valuta_tegen_haar_tabel(
    pages: tuple[str, ...], position: int, html: bool, column: str, expected: Decimal | str
) -> None:
    proposal = FigureProposal(
        "leaseverplichtingen",
        "2022",
        position,
        "Lease liabilities",
        column,
        "199.1",
        1_000_000,
        "EUR",
    )

    checked = check_cells(proposal, pages, _CONCEPTS["leaseverplichtingen"], html=html)

    if isinstance(expected, str):
        assert checked == expected
    else:
        assert not isinstance(checked, str)
        assert checked[0][1].value == expected
