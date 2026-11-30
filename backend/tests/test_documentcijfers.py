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
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from codex_samples import bundled

from aimm.evidence.adapters.claude import ClaudeFigureReader
from aimm.evidence.adapters.codex import CodexFigureReader, reading
from aimm.evidence.adapters.figure_prompt import SCHEMA, proposals
from aimm.evidence.api import (
    _question_definition,
    outdated_figure_documents,
    without_active_figures,
)
from aimm.evidence.catalog import CATALOG, CATALOG_VERSION
from aimm.evidence.completeness import current_choices
from aimm.evidence.contracts import (
    Choice,
    Document,
    DocumentSourceType,
    FigureEvidence,
    FigureProposal,
    FigureQuestion,
    FigureRequest,
    FiscalPeriod,
    ManualObservation,
)
from aimm.evidence.figures import check_figure, half_unit, shown_number
from aimm.evidence.html_text import html_passages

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
        (_proposal("Operating income", "100"), _PAGE),  # het getal staat op een andere regel
        (_proposal("Net sales", "100", column="Q4 2025"), _PAGE),  # kolomkop ontbreekt
        (_proposal("Net sales", "100"), _PAGE.replace("€ million", "€")),  # schaalwoord ontbreekt
        (_proposal("Net sales", "100", currency="USD"), _PAGE),  # valuta ontbreekt
        # Een deel van een gedrukt getal: de duizendtallen vallen weg.
        (_proposal("Net sales", "234"), "€ million 2025\nNet sales 1 234\n"),
        (_proposal("Net sales", "234"), "€ million 2025\nNet sales 1 234 1 100,5\n"),
    ],
)
def test_ma1_een_waarde_buiten_haar_regel_of_zonder_kop_schaal_of_valuta_wordt_afgewezen(
    proposal: FigureProposal, page: str
) -> None:
    assert isinstance(check_figure(proposal, page, _NON_NEGATIVE), str)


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
@pytest.mark.parametrize("space", [" ", "\u00a0", "\u202f"])
@pytest.mark.parametrize("boundary", ["   ", "\t\t"])
def test_hele_cel_behoudt_duizendtallen_naast_een_anders_gegroepeerde_kolom(
    space: str, boundary: str
) -> None:
    page = f"€ million 2025\nNet sales 1{space}234{boundary}5,678\n"
    full = check_figure(_proposal("Net sales", "1 234"), page, _NON_NEGATIVE)
    partial = check_figure(_proposal("Net sales", "234"), page, _NON_NEGATIVE)

    assert not isinstance(full, str)
    assert full.value == Decimal(1_234_000_000)
    assert isinstance(partial, str)


@pytest.mark.parametrize(
    ("cell", "shown"),
    [("1 23", "23"), ("1,2,3", "3"), ("958 3", "958 3"), ("56x", "56"), ("(-56)", "56")],
)
def test_een_ongeldige_cel_levert_geen_getal(cell: str, shown: str) -> None:
    assert isinstance(
        check_figure(_proposal("Profit", shown), f"€ million 2025\nProfit {cell}", _FREE), str
    )


# Het eigenaarsbesluit bij R5-F1: de getoonde tekst past mét teken of haakjes op de cel.
@pytest.mark.parametrize(
    ("cell", "shown"),
    [("\u2212 56", "\u221256"), ("-56", "\u221256"), ("\u2013 56", "-56"), ("( 56)", "(56)")],
)
def test_het_teken_komt_uit_de_cel_en_de_catalogus(cell: str, shown: str) -> None:
    page = f"€ million 2025\nProfit {cell}"
    free = check_figure(_proposal("Profit", shown), page, _FREE)
    non_negative = check_figure(_proposal("Profit", shown), page, _NON_NEGATIVE)
    assert not isinstance(free, str)
    assert free.value == Decimal(-56_000_000)
    assert not isinstance(non_negative, str)
    assert non_negative.value == Decimal(56_000_000)

    # Zonder het teken van de cel past de getoonde tekst niet.
    assert isinstance(check_figure(_proposal("Profit", "56"), page, _FREE), str)


def test_gelijke_bedragen_met_tegengesteld_teken_kiezen_de_cel_met_dat_teken() -> None:
    page = "€ million 2025\nProfit   56   (56)"
    negative = check_figure(_proposal("Profit", "(56)"), page, _FREE)
    positive = check_figure(_proposal("Profit", "56"), page, _FREE)
    assert not isinstance(negative, str)
    assert negative.value == Decimal(-56_000_000)
    assert not isinstance(positive, str)
    assert positive.value == Decimal(56_000_000)


def test_html_cellen_met_verticale_streep() -> None:
    html = b"<table><tr><td>Net sales (EUR million, 2025)</td><td>1,234</td><td>1,100</td></tr>"
    (page,) = html_passages(html, "utf-8")  # "Net sales (EUR million, 2025) | 1,234 | 1,100"
    result = check_figure(_proposal("Net sales", "1,234"), page, _NON_NEGATIVE)
    assert not isinstance(result, str)
    assert result.value == Decimal(1_234_000_000)


def test_twee_witruimtes_zijn_een_kolomgrens() -> None:
    result = check_figure(
        _proposal("Net sales", "234"), "€ million 2025\nNet sales 1  234", _NON_NEGATIVE
    )
    assert not isinstance(result, str)
    assert result.value == Decimal(234_000_000)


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
            ("underlying_bedrijfsresultaat", "2025"),
            6,
            "Underlying operating income",
            "3,734",
            3_734_000_000,
        ),
        (
            ("resultaat_voor_belasting", "2025-Q4"),
            13,
            "Income before income taxes",
            "733",
            733_000_000,
        ),
        (
            ("operationele_kasstroom", "2025-Q4"),
            17,
            "Net cash from operating activities",
            "2,701",
            2_701_000_000,
        ),
        (("underlying_bedrijfsresultaat", "2025"), 6, "Underlying operating income", "958 3", None),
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
def test_een_keuze_voor_een_ingetrokken_eigen_waarde_blijft_vervallen_in_de_vraag() -> None:
    company, document, now = uuid4(), uuid4(), datetime(2026, 11, 16, tzinfo=UTC)
    quarter = FiscalPeriod(
        company, "kwartaal", "2025-Q4", date(2025, 9, 29), date(2025, 12, 28), "ESEF", None, now
    )
    withdrawn = ManualObservation(
        id=uuid4(), company_id=company, concept="netto_omzet", period_kind="kwartaal",
        period_label="2025-Q4", period_start=quarter.start, period_end=quarter.end,
        value=Decimal(994), unit="bedrag", currency="EUR", document_id=document,
        document_security_id=uuid4(), filename="q4.pdf", media_type="application/pdf",
        position=6, reason="Automatisch uit document", recorded_at=now, withdrawn_at=now,
        figure=FigureEvidence(uuid4(), "Net sales 994", "Q4 2025", "994", 1_000_000),
    )  # fmt: skip
    active = replace(withdrawn, id=uuid4(), withdrawn_at=None)
    choice = Choice(
        id=uuid4(), company_id=company, concept="netto_omzet", period_kind="kwartaal",
        period_label="2025-Q4", period_start=quarter.start, period_end=quarter.end,
        value=Decimal(994), unit="bedrag", currency="EUR", source="document",
        origin=str(withdrawn.id), source_path="q4.pdf p. 6", reason="proef", recorded_at=now,
    )  # fmt: skip

    manual = without_active_figures([withdrawn, active], document)
    current = current_choices([choice], manual, [quarter])

    assert manual == (withdrawn,)
    assert current[choice.concept, choice.target].expired


# --- Getalnotatie, teken en afronding (Meetbare acceptatie 2) ----------------------------


@pytest.mark.parametrize(
    ("shown", "expected"),
    [
        ("1,234", Decimal(1234)),
        ("1.234,5", Decimal("1234.5")),
        ("1,23", Decimal("1.23")),
        ("1 234,5", Decimal("1234.5")),
        (f"1{chr(0xA0)}234,5", Decimal("1234.5")),  # vaste spatie
        (f"1{chr(0x202F)}234,5", Decimal("1234.5")),  # smalle vaste spatie
        ("1'234", Decimal(1234)),
        ("1,2,3", None),
        ("1 23", None),
        ("12a", None),
        ("(-5)", None),
    ],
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


def test_de_halve_afrondingseenheid_volgt_het_laatste_getoonde_cijfer() -> None:
    assert half_unit("994", 1_000_000) == Decimal(500_000)
    assert half_unit("0.65", 1) == Decimal("0.005")
    assert half_unit("1,2,3", 1) is None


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
        answer = json.dumps({"values": []})
        event = {"type": "item.completed", "item": {"type": "agent_message", "text": answer}}
        return subprocess.CompletedProcess(command, 0, json.dumps(event) + "\n", "")

    monkeypatch.setattr("aimm.evidence.adapters.codex.subprocess.run", fake_run)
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
        return subprocess.CompletedProcess(command, 0, _events(_message('{"values": []}')), "")

    monkeypatch.setattr("aimm.evidence.adapters.codex.subprocess.run", fake_run)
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


def test_ma4_een_nieuwe_feature_buiten_de_lijst_gaat_uit_en_de_beurt_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def listing(disabled: set[str]) -> tuple[int, str]:
        return 0, _features(new_tool="false" if "new_tool" in disabled else "true")

    reader, turns = _codex_features(tmp_path, monkeypatch, listing)

    assert reader.read(_REQUEST).reason is None
    (turn,) = turns
    assert [turn[i + 1] for i, part in enumerate(turn) if part == "--disable"] == ["new_tool"]


def test_ma4_de_featurecontrole_negeert_de_gebruikersconfiguratie_zoals_de_beurt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review R1-F1: `features.shell_tool=false` in de loginmap verborg `shell_tool` voor de
    # lijst, terwijl de beurt die configuratie negeert en de tool dan aan had.
    (tmp_path / "config.toml").write_text("[features]\nshell_tool = false\n", encoding="utf-8")
    (tmp_path / "auth.json").write_text("{}", encoding="utf-8")
    turns: list[list[str]] = []

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if (models := bundled(command)) is not None:
            return models
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "codex-cli 0.169.0\n", "")
        if command[1:3] == ["features", "list"]:
            # Zoals de CLI: de gebruikersconfiguratie uit CODEX_HOME telt mee.
            config = Path(kwargs["env"]["CODEX_HOME"], "config.toml")
            off = {command[i + 1] for i, part in enumerate(command) if part == "--disable"}
            hidden = config.is_file() and "shell_tool = false" in config.read_text()
            state = "false" if hidden or "shell_tool" in off else "true"
            return subprocess.CompletedProcess(command, 0, _features(shell_tool=state), "")
        turns.append(command)
        return subprocess.CompletedProcess(command, 0, _events(_message('{"values": []}')), "")

    monkeypatch.setattr("aimm.evidence.adapters.codex.subprocess.run", fake_run)

    assert CodexFigureReader(tmp_path).read(_REQUEST).reason is None
    (turn,) = turns
    assert "--ignore-user-config" in turn
    assert [turn[i + 1] for i, part in enumerate(turn) if part == "--disable"] == ["shell_tool"]


@pytest.mark.parametrize(
    ("listing", "reason"),
    [
        # Blijft aan ondanks --disable: geen beurt, de naam in de reden.
        (lambda _: (0, _features(new_tool="true")), "Codex-feature niet uit te zetten: new_tool"),
        (lambda _: (1, ""), "Codex-features onbekend"),  # de lijst zelf mislukt
        (lambda _: (0, "onleesbaar\n"), "Codex-features onbekend"),
    ],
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
    monkeypatch: pytest.MonkeyPatch, stdout: str, returncode: int = 0
) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append({"command": command, **kwargs})
        if (models := bundled(command)) is not None:
            return models
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "2.1.326 (Claude Code)\n", "")
        return subprocess.CompletedProcess(command, returncode, stdout, "")

    monkeypatch.setattr("aimm.evidence.adapters.claude.subprocess.run", fake_run)
    return calls


def _result(**fields: Any) -> str:
    base = {
        "type": "result",
        "is_error": False,
        "permission_denials": [],
        "structured_output": {"values": []},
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
        ClaudeFigureReader("", "m"),
        ClaudeFigureReader("token", "m", forbidden=("ANTHROPIC_API_KEY",)),
        ClaudeFigureReader("token", "m", forbidden=("ANTHROPIC_BASE_URL",)),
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
        (_result(is_error=True), 1, "fout van de Claude CLI"),
        (
            _result(is_error=True, api_error_status=401, result="OAuth token is invalid"),
            1,
            "Claude-login verlopen of ingetrokken",
        ),
        (_result(permission_denials=[{"tool_name": "Bash"}]), 0, None),
        (_result(structured_output={"values": [{"concept": "netto_omzet"}]}), 0, None),
        (_result(structured_output=None), 0, None),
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
    }
    return base | fields


def test_een_geldig_voorstel_volgens_het_schema_wordt_gelezen() -> None:
    assert len(proposals({"values": [_schema_value()]}) or ()) == 1


def _events(*events: dict[str, Any]) -> str:
    return "".join(json.dumps(event) + "\n" for event in events)


def _message(text: str) -> dict[str, Any]:
    return {"type": "item.completed", "item": {"type": "agent_message", "text": text}}


@pytest.mark.parametrize(
    ("returncode", "stdout"),
    [
        # Een toolaanroep in de JSON-uitvoer, ook naast een geldig antwoord.
        (
            0,
            _events(
                {"type": "item.completed", "item": {"type": "command_execution"}},
                _message('{"values": []}'),
            ),
        ),
        (0, _events(_message("geen JSON"))),  # ongeldige JSON van het model
        (0, _events(_message('{"values": [{"concept": "netto_omzet"}]}'))),  # buiten het schema
        # Review R1-F2: een extra veld, een schaal buiten de lijst, of één ongeldig voorstel
        # naast een geldig: de hele run mislukt, zonder gedeeltelijke waarnemingen.
        (0, _events(_message(json.dumps({"values": [], "extra": 1})))),
        (0, _events(_message(json.dumps({"values": [_schema_value(scale=42)]})))),
        (0, _events(_message(json.dumps({"values": [_schema_value(), _schema_value(scale=42)]})))),
        (1, _events({"type": "turn.failed", "error": {"message": "fout"}})),  # CLI-fout
    ],
)
def test_ma6_een_toolaanroep_ongeldige_json_of_cli_fout_geeft_een_reden(
    returncode: int, stdout: str
) -> None:
    result = reading("0.169.0", "model", returncode, stdout)

    assert result.reason is not None
    assert result.proposals == ()


# --- Cijfers bijwerken na een nieuwe catalogusversie (bugfix 01) --------------------------


def _report(
    source_type: DocumentSourceType = "jaarverslag", *, withdrawn: bool = False
) -> Document:
    now = datetime(2026, 11, 30, tzinfo=UTC)
    withdrawn_at = now if withdrawn else None
    return Document(
        uuid4(),
        uuid4(),
        "r.pdf",
        "application/pdf",
        1,
        "a" * 64,
        now,
        source_type,
        None,
        withdrawn_at=withdrawn_at,
    )


@pytest.mark.parametrize(
    ("status", "version", "outdated"),
    [
        ("gereed", CATALOG_VERSION - 1, True),
        ("gereed", None, True),
        ("gereed", CATALOG_VERSION, False),
        ("mislukt", CATALOG_VERSION, True),
    ],
)
def test_bugfix01_verouderd_naar_status_en_catalogusversie(
    status: str, version: int | None, outdated: bool
) -> None:
    document = _report()
    assert outdated_figure_documents((document,), {(document.id, status, version)}) == (
        (document.id,) if outdated else ()
    )
    assert outdated_figure_documents((document,), ()) == (document.id,)  # zonder run


def test_bugfix01_ingetrokken_en_andere_brontypen_tellen_niet() -> None:
    quarter = _report("kwartaalbericht")
    others = (_report(withdrawn=True), _report("presentatie"), _report("overig"))
    assert outdated_figure_documents((quarter, *others), ()) == (quarter.id,)


@pytest.mark.parametrize(
    ("concept", "expected"),
    [
        (
            "underlying_bedrijfsresultaat",
            "Underlying bedrijfsresultaat volgens de definitie van de onderneming",
        ),
        (
            "resultaat_voor_belasting",
            "Resultaat vóór belasting zoals de onderneming het rapporteert, ook als het aandeel "
            "in het resultaat van joint ventures en deelnemingen daarbuiten valt",
        ),
        ("guidance", "definitie van de onderneming"),
    ],
)
def test_bugfix02_de_vraag_volgt_de_definitie_van_de_onderneming(
    concept: str, expected: str
) -> None:
    question = _question_definition(concept)
    assert expected in question
    assert "Ahold" not in question


def test_bugfix02_geen_catalogusdefinitie_noemt_een_onderneming() -> None:
    assert [c.key for c in CATALOG if "Ahold" in c.definition] == []
