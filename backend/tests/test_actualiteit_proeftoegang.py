"""De Ahold-proef geeft alleen haar AI-zoekproces toegang, ook bij afbreken."""

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from aimm.evidence.contracts import ReportCandidateOutcome, ReportCandidateResult

_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("failure", [0, 1, 2])
def test_actualiteitsproef_isoleert_zoektoegang(tmp_path: Path, failure: int) -> None:
    script = (_ROOT / "scripts/verify-ahold-keten-live.sh").read_text()
    function = script.split("stap_actualiteit() {", 1)[1].split("\nstap_ouderrun()", 1)[0]
    # Vervang uitsluitend de containergrens: de echte shellfunctie en heredocs draaien.
    container = tmp_path / "container.py"
    container.write_text(
        """import ast, os, sys
from pathlib import Path
source = sys.stdin.read()
assert source.strip()
ast.parse(source)
trace = Path(os.environ["TRACE"])
stages = trace.read_text().splitlines() if trace.exists() else []
stage = len(stages) + 1
has_token = bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"))
assert has_token == (stage == 2)
assert ("-e" in sys.argv) == (stage == 2)
assert "EODHD_API_KEY" not in os.environ
with trace.open("a") as log:
    log.write(f"{stage}:{has_token}\\n")
if stage == int(os.environ["FAILURE"]):
    sys.exit(7)
"""
    )
    trace = tmp_path / "trace"
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"CLAUDE_CODE_OAUTH_TOKEN", "EODHD_API_KEY"}
    }
    env.update(
        TRACE=str(trace),
        FAILURE=str(failure),
        PYTHON=sys.executable,
        CONTAINER=str(container),
        SCRATCH=str(tmp_path),
    )
    result = subprocess.run(
        ["/bin/sh"],
        input="""set -eu
scratch=$SCRATCH
security_id=proef
claude_token=synthetisch-token
begin() { :; }
dc() { "$PYTHON" "$CONTAINER" "$@"; }
must() { "$@" </dev/null || exit "$?"; }
stap_actualiteit() {"""
        + function
        + """
stap_actualiteit
[ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]
""",
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    assert result.returncode == (7 if failure else 0), result.stderr
    assert trace.read_text().splitlines() == ["1:False", "2:True", "3:False"][: failure or 3]


@pytest.mark.parametrize(
    ("extra_period", "outcome", "missing", "succeeds"),
    [
        (None, "toegevoegd", None, True),
        ("2021", "toegevoegd", None, True),
        ("2025", "toegevoegd", None, True),
        ("2024-Q3", "toegevoegd", None, True),
        ("2026-Q4", "toegevoegd", None, False),
        ("2021", "al aanwezig", None, True),
        ("2024-Q3", "overgeslagen", None, True),
        (None, "toegevoegd", "2026-Q2", False),
        ("2025", "toegevoegd", "document-id", False),
    ],
)
def test_actualiteitsproef_toetst_alle_toegevoegde_perioden(
    extra_period: str | None,
    outcome: ReportCandidateOutcome,
    missing: str | None,
    succeeds: bool,
) -> None:
    script = (_ROOT / "scripts/verify-ahold-keten-live.sh").read_text()
    control = script.split('cat >"$scratch/actualiteit-controle.py"', 1)[1]
    # Voer de echte proefasserties uit, vóór de tekstextractie/containergrens.
    assertions = (
        "assert search is not None"
        + control.split("assert search is not None", 1)[1].split(
            "for candidate in search.candidates:", 1
        )[0]
    )
    candidates = [
        ReportCandidateResult(
            "https://example.org/" + label, label, "toegevoegd", document_id=uuid4()
        )
        for label in ("2026-Q1", "2026-Q2", "2026-Q3")
        if label != missing
    ]
    if extra_period:
        candidates.append(
            ReportCandidateResult(
                "https://example.org/extra",
                extra_period,
                outcome,
                document_id=None if missing == "document-id" else uuid4(),
            )
        )
    search = SimpleNamespace(
        status="gereed",
        candidates=candidates,
        periods=[
            SimpleNamespace(label=label)
            for label in ("2026-Q1", "2026-Q2", "2026-Q3", "2021", "2025", "2024-Q3")
        ],
    )
    if succeeds:
        exec(assertions, {"search": search})  # noqa: S102 — eigen proefcode, geen externe invoer
    else:
        with pytest.raises(AssertionError):
            exec(assertions, {"search": search})  # noqa: S102 — dezelfde eigen proefcode
