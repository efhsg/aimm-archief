"""De Alembic-keten heeft precies één head en unieke revisie-ID's, en een migratie laat
opgeslagen snapshots ongewijzigd.

Twee branches die elk een volgende migratie maken, botsen pas na de merge: dezelfde ID
(Alembic waarschuwt alleen en houdt één bestand) of twee heads (de migratie bij de
deploy faalt). Deze test vangt beide in laag 1, vóór push en deploy.
"""

import ast
import json
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from aimm.evidence.adapters.postgres import PostgresEvidenceStore

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


def _revision_id(path: Path) -> str | None:
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        elif isinstance(node, ast.AnnAssign):
            target = node.target
        else:
            continue
        value = node.value
        if (
            isinstance(target, ast.Name)
            and target.id == "revision"
            and isinstance(value, ast.Constant)
            and isinstance(value.value, str)
        ):
            return value.value
    return None


def _head(script: ScriptDirectory, head: str) -> str:
    found = script.get_revision(head)
    return f"{head} ({Path(found.path).name if found else '?'})"


def chain_errors(migrations: Path) -> list[str]:
    """Meldingen over botsende revisie-ID's of een ander aantal heads dan één."""
    paths: dict[str, list[str]] = {}
    for path in sorted((migrations / "versions").glob("*.py")):
        revision = _revision_id(path)
        if revision is not None:
            paths.setdefault(revision, []).append(path.name)
    errors = [
        f"revisie-ID {revision} komt meer dan eens voor: {', '.join(names)}"
        for revision, names in paths.items()
        if len(names) > 1
    ]
    if errors:
        return errors
    script = ScriptDirectory(str(migrations))
    heads = sorted(script.get_heads())
    if len(heads) != 1:
        found = ", ".join(_head(script, head) for head in heads)
        errors.append(f"verwacht precies één head, gevonden {len(heads)}: {found or 'geen'}")
    return errors


def _write(migrations: Path, name: str, revision: str, down_revision: str | None) -> None:
    versions = migrations / "versions"
    versions.mkdir(parents=True, exist_ok=True)
    (versions / name).write_text(
        f"revision = {revision!r}\ndown_revision = {down_revision!r}\n"
        "branch_labels = None\ndepends_on = None\n",
        encoding="utf-8",
    )


def test_chain_on_main_has_one_head_and_unique_ids() -> None:
    errors = chain_errors(MIGRATIONS)

    assert not errors, "\n".join(errors)


def test_two_successors_of_one_revision_name_both_heads(tmp_path: Path) -> None:
    _write(tmp_path, "0001_basis.py", "0001", None)
    _write(tmp_path, "0002_a.py", "0002", "0001")
    _write(tmp_path, "0003_b.py", "0003", "0001")

    errors = chain_errors(tmp_path)

    assert len(errors) == 1
    assert all(part in errors[0] for part in ("0002_a.py", "0003_b.py"))


@pytest.mark.integration
@pytest.mark.parametrize("test_database_url", ["0049"], indirect=True)
def test_keuzes_weg_keeps_old_snapshot_with_its_choice(test_database_url: str) -> None:
    """0050 wist de keuzetabellen; een oud snapshot leest dezelfde keuzewaarde."""
    company, choice, snapshot = uuid4(), uuid4(), uuid4()
    period = {"kind": "boekjaar", "label": "2025", "start": "2025-01-01", "end": "2025-12-31"}
    value = {
        "concept": "netto_omzet",
        "period": period,
        "on_date": None,
        "value": "1000",
        "unit": "bedrag",
        "currency": "EUR",
        "origin": "keuze",
        "sources": [
            {"source": "eodhd", "origin": "levering", "source_path": "x", "value": "1000"},
            {"source": "esef", "origin": "filing", "source_path": "y", "value": "990"},
        ],
        "document_confirmed": False,
        "choice_id": str(choice),
        "choice_reason": "proef",
    }
    completeness = {"outcome": "onvolledig", "combinations": [], "concepts": []}
    engine = create_engine(test_database_url, hide_parameters=True)
    with engine.begin() as connection:
        connection.execute(
            text("""
            INSERT INTO evidence.choices (id, company_id, concept, period_kind, period_label,
                period_start, period_end, value, unit, currency, source, origin, source_path,
                reason, recorded_at)
            VALUES (:choice, :company, 'netto_omzet', 'boekjaar', '2025', '2025-01-01',
                '2025-12-31', 1000, 'bedrag', 'EUR', 'eodhd', 'levering', 'x', 'proef', now())
            """),
            {"choice": choice, "company": company},
        )
        connection.execute(
            text("""
            INSERT INTO evidence.snapshots (id, company_id, reference_date, catalog_version,
                outcome, fingerprint, snapshot_values, completeness, recorded_at)
            VALUES (:snapshot, :company, '2026-03-01', 1, 'onvolledig', 'oud',
                CAST(:snapshot_values AS jsonb), CAST(:completeness AS jsonb), now())
            """),
            {
                "company": company,
                "snapshot": snapshot,
                "snapshot_values": json.dumps([value]),
                "completeness": json.dumps(completeness),
            },
        )
    command.upgrade(Config("alembic.ini"), "0050")
    with Session(engine) as session:
        tables = tuple(
            session.execute(
                text(
                    "SELECT to_regclass('evidence.choices'), "
                    "to_regclass('evidence.choice_withdrawals')"
                )
            ).one()
        )
        stored = PostgresEvidenceStore(session).snapshot(snapshot)
    engine.dispose()
    assert tables == (None, None)
    assert stored is not None
    (read,) = stored.values
    assert (read.origin, read.value, read.choice_id, read.choice_reason) == (
        "keuze",
        Decimal(1000),
        choice,
        "proef",
    )
