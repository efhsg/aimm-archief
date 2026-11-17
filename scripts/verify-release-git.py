"""Git- en gegevensbehoud bij parallelle wijzigingen tijdens een release."""

# ruff: noqa: S101 -- dit bestand bevat uitsluitend regressieproeven met assertions.

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT, SCRATCH = map(Path, sys.argv[1:])
SCRATCH.mkdir()
GIT = shutil.which("git") or sys.exit("git ontbreekt")
SH = shutil.which("sh") or sys.exit("sh ontbreekt")


def git(repo, *args):
    return subprocess.check_output([GIT, *args], cwd=repo, text=True).strip()  # noqa: S603 -- vaste Git-proefcommando's


RELEASE = git(ROOT, "show", "HEAD:scripts/release.sh").encode() + b"\n"


def commit(repo, path, value):
    (repo / path).write_text(value)
    git(repo, "add", path)
    git(repo, "commit", "-qm", "proef: " + path)
    return git(repo, "rev-parse", "HEAD")


def fixture(name):
    repo = SCRATCH / name
    remote = SCRATCH / (name + ".git")
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "verify-release-git")
    git(repo, "config", "user.email", "verify@aimm.invalid")
    (repo / "scripts").mkdir()
    (repo / "scripts/release.sh").write_bytes(RELEASE)
    (repo / ".gitignore").write_text(".env\nartifacts/\n")
    (repo / ".env").write_text("COMPOSE_PROJECT_NAME=git-proef\n")
    (repo / "app.txt").write_text("basis\n")
    (repo / "other.txt").write_text("basis\n")
    (repo / "draft.txt").write_text("basis\n")
    (repo / "README.md").write_text("basis\n")
    (repo / "scripts/check.sh").write_text("""#!/bin/sh
printf 'check\\n' >> "$PROBE_REPO/.git/checks"
if [ -f "$PROBE_REPO/.git/check-action" ]; then
    sh "$PROBE_REPO/.git/check-action" || exit 1
fi
[ "$(cat app.txt)" != rood ]
""")
    (repo / "scripts/deploy.sh").write_text("""#!/bin/sh
for arg in "$@"; do [ "$arg" != --check ] || exit 0; done
while [ "$#" -gt 0 ]; do
    case $1 in --commit) sha=$2; shift ;; esac
    shift
done
git merge-base --is-ancestor "$sha" origin/main || exit 1
mkdir -p artifacts
deploy_log=artifacts/deploy-proef.log
printf 'proef DEPLOY GESLAAGD: git-proef op %s; back-up: fixture\\n' "$sha" > "$deploy_log"
printf '%s\\n' "$sha" > .git/deployed
""")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "proefbasis")
    git(SCRATCH, "init", "--bare", "-q", str(remote))
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-q", "origin", "main")
    git(repo, "switch", "-qc", "feature")
    tip = commit(repo, "app.txt", "feature\n")
    git(repo, "switch", "-q", "main")
    return repo, remote, tip


def release(repo, expected=0):
    env = dict(os.environ, PROBE_REPO=str(repo))
    result = subprocess.run(  # noqa: S603 -- eigen script in een wegwerprepository
        [SH, "scripts/release.sh", "feature"],
        check=False,
        cwd=repo,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    (ROOT / "artifacts" / (SCRATCH.name.removeprefix(".") + "-" + repo.name + ".log")).write_text(
        result.stdout
    )
    if result.returncode != expected:
        print(result.stdout)
    assert result.returncode == expected, (repo.name, result.returncode, expected)
    print(repo.name, "exit", result.returncode, flush=True)


# Andere code op origin/main en een ongepushte lokale commit zijn geen conflict.
repo, remote, tip = fixture("andere-code-en-lokaal-werk")
git(repo, "switch", "-qc", "remote-wijziging")
other = commit(repo, "other.txt", "andere code\n")
git(repo, "push", "-q", "origin", "HEAD:main")
git(repo, "switch", "-q", "main")
local = commit(repo, "README.md", "ongepushte notitie\n")
(repo / "draft.txt").write_text("lokale invoer\n")
git(repo, "add", "draft.txt")
staged = git(repo, "diff", "--cached", "--binary")
(repo / "draft.txt").write_text("lokale invoer met verdere wijziging\n")
release(repo)
for sha in (tip, other, local):
    git(repo, "merge-base", "--is-ancestor", sha, "HEAD")
assert git(remote, "rev-parse", "main") == git(repo, "rev-parse", "HEAD")
assert (repo / "draft.txt").read_text() == "lokale invoer met verdere wijziging\n"
assert git(repo, "diff", "--cached", "--binary") == staged

# De concrete storing: een nieuwe lokale commit tussen push en eindcontrole.
repo, remote, tip = fixture("commit-tijdens-push")
hook = repo / ".git/hooks/pre-push"
hook.write_text("""#!/bin/sh
rm "$0"
printf 'gelijktijdige notitie\\n' >> README.md
git commit -qam 'proef: gelijktijdige notitie'
""")
hook.chmod(0o755)
release(repo)
deployed = (repo / ".git/deployed").read_text().strip()
assert deployed == git(remote, "rev-parse", "main")
assert git(repo, "rev-parse", "HEAD") != deployed
git(repo, "merge-base", "--is-ancestor", deployed, "HEAD")
assert "gelijktijdige notitie" in (repo / "README.md").read_text()
assert len((repo / ".git/checks").read_text().splitlines()) == 1

# Een echte concurrerende remote push: zonder force-push samenvoegen en opnieuw toetsen.
repo, remote, tip = fixture("remote-push-tijdens-release")
git(repo, "switch", "-qc", "remote-wijziging")
other = commit(repo, "other.txt", "gelijktijdige code\n")
git(repo, "switch", "-q", "main")
hook = repo / ".git/hooks/pre-push"
hook.write_text("""#!/bin/sh
rm "$0"
git push -q origin remote-wijziging:main
""")
hook.chmod(0o755)
release(repo)
for sha in (tip, other):
    git(repo, "merge-base", "--is-ancestor", sha, "HEAD")
assert git(remote, "rev-parse", "main") == git(repo, "rev-parse", "HEAD")
assert len((repo / ".git/checks").read_text().splitlines()) == 2

# Een echt inhoudelijk conflict stopt vóór merge, push of deploy.
repo, remote, tip = fixture("inhoudelijk-conflict")
main = commit(repo, "app.txt", "conflicterende code\n")
git(repo, "push", "-q", "origin", "main")
release(repo, 3)
assert git(repo, "rev-parse", "HEAD") == git(remote, "rev-parse", "main") == main
assert not (repo / ".git/deployed").exists()

# Een rode controle mag een nieuwe commit van een andere schrijver nooit terugzetten.
repo, remote, tip = fixture("rode-controle-met-andere-commit")
git(repo, "switch", "-q", "feature")
commit(repo, "app.txt", "rood\n")
git(repo, "switch", "-q", "main")
base = git(repo, "rev-parse", "HEAD")
(repo / ".git/check-action").write_text("""#!/bin/sh
cd "$PROBE_REPO" || exit 1
rm .git/check-action
printf 'bewaar deze invoer\\n' >> README.md
git commit -qam 'proef: bewaren'
""")
release(repo, 1)
assert "bewaar deze invoer" in (repo / "README.md").read_text()
assert git(repo, "rev-parse", "HEAD") != base
assert git(remote, "rev-parse", "main") == base
assert not (repo / ".git/deployed").exists()

print("Git-regressies geslaagd; commits, staged werk en lokale invoer behouden.", flush=True)
