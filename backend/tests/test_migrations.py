"""De Alembic-keten heeft precies één head en unieke revisie-ID's.

Twee branches die elk een volgende migratie maken, botsen pas na de merge: dezelfde ID
(Alembic waarschuwt alleen en houdt één bestand) of twee heads (de migratie bij de
deploy faalt). Deze test vangt beide in laag 1, vóór push en deploy.
"""

import ast
from pathlib import Path

from alembic.script import ScriptDirectory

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


def test_same_new_revision_twice_names_id_and_both_files(tmp_path: Path) -> None:
    _write(tmp_path, "0001_basis.py", "0001", None)
    _write(tmp_path, "0002_a.py", "0002", "0001")
    _write(tmp_path, "0002_b.py", "0002", "0001")

    errors = chain_errors(tmp_path)

    assert errors == ["revisie-ID 0002 komt meer dan eens voor: 0002_a.py, 0002_b.py"]


def test_two_successors_of_one_revision_name_both_heads(tmp_path: Path) -> None:
    _write(tmp_path, "0001_basis.py", "0001", None)
    _write(tmp_path, "0002_a.py", "0002", "0001")
    _write(tmp_path, "0003_b.py", "0003", "0001")

    errors = chain_errors(tmp_path)

    assert errors == ["verwacht precies één head, gevonden 2: 0002 (0002_a.py), 0003 (0003_b.py)"]


def test_empty_chain_fails(tmp_path: Path) -> None:
    (tmp_path / "versions").mkdir()

    errors = chain_errors(tmp_path)

    assert errors == ["verwacht precies één head, gevonden 0: geen"]
