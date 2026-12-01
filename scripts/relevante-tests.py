"""Welke pytest-bestanden een wijziging raakt, afgeleid uit de importgraaf.

Gebruik vanuit de repository-root of een worktree:
    uv run --locked --project backend python -I scripts/relevante-tests.py unit|integratie [<base>]

Drukt `ALLE` af, of de testbestanden relatief aan backend/ (één per regel), of niets.
Een test is relevant als hij een gewijzigde module importeert, direct of via andere modules.
Gedeelde testinfrastructuur selecteert alles; zonder bruikbare git-geschiedenis ook.
"""

import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "backend" / "src"
TESTS = ROOT / "backend" / "tests"
ALLE = {"backend/pyproject.toml", "backend/uv.lock", "backend/tests/conftest.py"}
# Composition roots sluiten alles aan; via hen gaat een wijziging niet verder (bedrading is geen gebruik).
KNOOPPUNTEN = {"aimm.application.bootstrap", "aimm.application.http", "aimm.application.cli"}
ALLE_INTEGRATIE = ("backend/migrations/", "backend/alembic.ini", "docker/backend.Dockerfile", "docker/db", "compose.yaml")


def git(*args: str) -> list[str]:
    uitvoer = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True)
    return [regel for regel in uitvoer.stdout.splitlines() if regel]


def gewijzigd(base: str) -> list[str]:
    splitsing = git("merge-base", base, "HEAD")[0]
    lokaal = git("diff", "--name-only", "HEAD") + git("ls-files", "--others", "--exclude-standard")
    if splitsing == git("rev-parse", "HEAD")[0] and not lokaal:
        splitsing = git("rev-parse", "HEAD~1")[0]  # Op main zelf: de laatste commit.
    return git("diff", "--name-only", f"{splitsing}...HEAD") + lokaal


def modules() -> dict[str, Path]:
    gevonden = {}
    for pad in SRC.rglob("*.py"):
        delen = list(pad.relative_to(SRC).with_suffix("").parts)
        if delen[-1] == "__init__":
            delen.pop()
        gevonden[".".join(delen)] = pad
    for pad in TESTS.glob("*.py"):
        gevonden[pad.stem] = pad
    return gevonden


def importen(naam: str, pad: Path, bekend: dict[str, Path]) -> set[str]:
    doelen = set()
    pakket = naam if pad.name == "__init__.py" else naam.rpartition(".")[0]
    for knoop in ast.walk(ast.parse(pad.read_text(encoding="utf-8"))):
        if isinstance(knoop, ast.Import):
            namen = [alias.name for alias in knoop.names]
        elif isinstance(knoop, ast.ImportFrom):
            basis = knoop.module or ""
            if knoop.level:
                basis = ".".join(pakket.split(".")[: len(pakket.split(".")) - knoop.level + 1] + ([basis] if basis else []))
            namen = [basis] + [f"{basis}.{alias.name}" for alias in knoop.names]
        else:
            continue
        doelen.update(n for n in namen if n in bekend)
    return doelen


def relevant(soort: str, paden: list[str]) -> list[str] | None:
    if any(p in ALLE for p in paden) or (soort == "integratie" and any(p.startswith(ALLE_INTEGRATIE) for p in paden)):
        return None
    bekend = modules()
    terug: dict[str, set[str]] = {}
    for naam, pad in bekend.items():
        for doel in importen(naam, pad, bekend):
            terug.setdefault(doel, set()).add(naam)
    geraakt = {naam for naam, pad in bekend.items() if str(pad.relative_to(ROOT)) in paden}
    startpunt = set(geraakt)
    rij = list(geraakt)
    while rij:
        module = rij.pop()
        # Een knooppunt of een testbestand geeft een wijziging alleen door als het zelf gewijzigd is.
        if (module in KNOOPPUNTEN or bekend[module].parent == TESTS) and module not in startpunt:
            continue
        for afnemer in terug.get(module, ()):
            if afnemer not in geraakt:
                geraakt.add(afnemer)
                rij.append(afnemer)
    tests = []
    for naam in geraakt:
        pad = bekend[naam]
        if pad.parent == TESTS and pad.name.startswith("test_"):
            integratie = "pytest.mark.integration" in pad.read_text(encoding="utf-8")
            if integratie == (soort == "integratie"):
                tests.append(f"tests/{pad.name}")
    return sorted(tests)


def main() -> None:
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in ("unit", "integratie"):
        sys.exit("Gebruik: relevante-tests.py unit|integratie [<base>]")
    try:
        paden = gewijzigd(sys.argv[2] if len(sys.argv) == 3 else "main")
    except (subprocess.CalledProcessError, IndexError):
        print("ALLE")
        return
    tests = relevant(sys.argv[1], paden)
    print("ALLE" if tests is None else "\n".join(tests), end="\n" if tests != [] else "")


main()
