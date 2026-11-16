"""Cijfers uit documenten (documentcijfers): pure regels, zonder database of CLI.

Risico's: een waarde die niet op haar pagina staat of aan de verkeerde regel hangt, een
getalnotatie die stil verkeerd wordt gelezen (duizendtal of decimaal, teken), een
afrondingsmarge die niet past bij het getoonde getal, en een CLI-proces dat geheimen erft,
tools kan gebruiken of een toolaanroep ongemerkt laat passeren.
"""

import json
import subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from aimm.evidence.adapters.codex import CodexFigureReader, reading
from aimm.evidence.catalog import CATALOG
from aimm.evidence.contracts import FigureProposal, FigureQuestion, FigureRequest
from aimm.evidence.figures import check_figure, half_unit, shown_number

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
        # Een deel van een gedrukt getal: de duizendtallen of het teken vallen weg.
        (_proposal("Net sales", "234"), "€ million 2025\nNet sales 1 234\n"),
        (_proposal("Net sales", "56"), "€ million 2025\nNet sales \u221256\n"),
        (_proposal("Net sales", "234"), "€ million 2025\nNet sales 1  234\n"),
        (_proposal("Net sales", "234"), "€ million 2025\nNet sales 1 234 1 100,5\n"),
        (_proposal("Net sales", "56"), "€ million 2025\nNet sales \u2212 56\n"),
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

    # Kolommen uit pdftotext -layout (Ahold Q4 2025, p. 6 en p. 13): na normalisatie lijkt
    # `994 958` een getal met spatiescheiding, maar de regel groepeert met `,` (`3,734`).
    quarter = check_figure(
        _proposal("Underlying operating income", "994", column="Q4 2025"),
        "€ million  Q4 2025\nUnderlying operating income1      994      958    3.8 %"
        "    9.2 %    3,734    3,608   3.5 %\n",
        _NON_NEGATIVE,
    )
    taxes = check_figure(
        _proposal("Income before income taxes", "733"),
        "€ million   Note   2025   2024\n"
        "Income before income taxes      733    468   2,895   2,222\n",
        _NON_NEGATIVE,
    )

    assert not isinstance(euro, str)
    assert euro.value == Decimal(120_000_000)
    assert not isinstance(quarter, str)
    assert quarter.value == Decimal(994_000_000)
    assert not isinstance(taxes, str)
    assert taxes.value == Decimal(733_000_000)
    assert not isinstance(francs, str)
    assert francs.value == Decimal(120_000_000)
    assert not isinstance(split, str)
    assert (split.value, split.line) == (
        Decimal(994_000_000),
        "Underlying operating income1 994 (12)",
    )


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
        if command[1:] == ["--version"]:
            return subprocess.CompletedProcess(command, 0, "codex-cli 0.169.0\n", "")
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
    assert {"incremental_tools", "shell_tool", "unified_exec", "apps"} <= disabled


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
        (1, _events({"type": "turn.failed", "error": {"message": "fout"}})),  # CLI-fout
    ],
)
def test_ma6_een_toolaanroep_ongeldige_json_of_cli_fout_geeft_een_reden(
    returncode: int, stdout: str
) -> None:
    result = reading("0.169.0", "model", returncode, stdout)

    assert result.reason is not None
    assert result.proposals == ()
