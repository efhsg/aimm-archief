# syntax=docker/dockerfile:1
# Buildcontext: de worktree-root (zie .dockerignore).

# Tooling: gepinde Python en uv, gelijk aan de PromptManager-runner; basis van de
# andere stages.
FROM python:3.15.2-slim-trixie AS tooling
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /uvx /usr/local/bin/
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv
# /data/documents: een nieuw volume `documents` neemt deze eigenaar (UID 1000) over.
RUN groupadd --gid 1000 aimm \
    && useradd --uid 1000 --gid 1000 --create-home aimm \
    && install -d -o 1000 -g 1000 /opt/venv /work /app \
    && install -d -o 1000 -g 1000 -m 755 /data/documents
# pdftotext voor de tekstextractie van Evidence (F2.8); prlimit komt uit util-linux. De vrije
# lettertypen Liberation Sans en DejaVu voor het rapport (R2, `aimm/report/fonts.py`).
RUN apt-get update \
    && apt-get install -y --no-install-recommends poppler-utils fonts-liberation fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
USER 1000:1000
WORKDIR /work

# Manifest en lockfile met vaste modus 644. De cachesleutel van een COPY uit de
# buildcontext telt de bestandsmodus mee, en die volgt de umask van de checkout (main
# 664, een nieuwe worktree 644); zo kreeg elk project een eigen dependencylaag. Een COPY
# uit deze stage heeft overal dezelfde sleutel, dus delen alle projecten die laag.
FROM scratch AS manifests
COPY --chmod=644 backend/pyproject.toml backend/uv.lock backend/.python-version /

# Lockfilecontrole als build-stap, zonder mounts: faalt als uv.lock niet bij
# pyproject.toml past (`docker build --target lockcheck`, zie README).
FROM tooling AS lockcheck
COPY --from=manifests --chown=1000:1000 / ./
RUN uv lock --check

# De CLI's van Codex en Claude Code voor cijfers uit documenten (ai-providers), voor de
# architectuur van de build. Standaard de nieuwste release uit de officiële bron: de
# GitHub-release van Codex en het release-manifest van Claude; `.env` kan per CLI een versie
# vastzetten (AIMM_CODEX_VERSION, AIMM_CLAUDE_VERSION). Elk binair bestand wordt gecontroleerd
# op de SHA-256 uit dezelfde bron; ontbreekt die of wijkt ze af, dan faalt de build. Deze laag
# blijft in de buildcache tot een nieuwe waarde van AIMM_AI_CLI_REFRESH haar ververst
# (scripts/update-ai-clis.sh). Alleen de app-image krijgt de binaire bestanden.
FROM tooling AS ai-clis
ARG TARGETARCH
ARG AIMM_CODEX_VERSION=latest
ARG AIMM_CLAUDE_VERSION=latest
ARG AIMM_AI_CLI_REFRESH=
RUN python - <<'PY' && /tmp/ai-clis/codex --version && /tmp/ai-clis/claude --version
import hashlib, json, os, re, sys, tarfile, urllib.request
from pathlib import Path

arch = os.environ["TARGETARCH"]
if arch not in ("amd64", "arm64"):
    sys.exit(f"architectuur {arch} niet ondersteund")
out = Path("/tmp/ai-clis")
out.mkdir()


def get(url):
    with urllib.request.urlopen(url, timeout=600) as answer:
        return answer.read()


def checked(url, sha256):
    if not re.fullmatch("[0-9a-f]{64}", sha256 or ""):
        sys.exit(f"geen SHA-256 in de officiële bron voor {url}")
    data = get(url)
    found = hashlib.sha256(data).hexdigest()
    if found != sha256:
        sys.exit(f"SHA-256 wijkt af voor {url}: {found}, verwacht {sha256}")
    print(f"SHA-256 klopt: {url}")
    return data


# Codex: de GitHub-release en de digest van het asset in dezelfde release.
version = os.environ["AIMM_CODEX_VERSION"]
api = "https://api.github.com/repos/openai/codex/releases/"
release = json.loads(get(api + ("latest" if version == "latest" else f"tags/rust-v{version}")))
target = {"amd64": "x86_64", "arm64": "aarch64"}[arch] + "-unknown-linux-musl"
name = f"codex-{target}.tar.gz"
asset = next((a for a in release["assets"] if a["name"] == name), None)
if asset is None:
    sys.exit(f"{name} ontbreekt in release {release['tag_name']}")
digest = asset.get("digest") or ""
archive = out / name
archive.write_bytes(checked(asset["browser_download_url"], digest.removeprefix("sha256:")))
with tarfile.open(archive) as tar:
    tar.extract(f"codex-{target}", out, filter="data")
archive.unlink()
(out / f"codex-{target}").rename(out / "codex")

# Claude Code: het release-manifest en de controlesom per platform daarin.
base = "https://downloads.claude.ai/claude-code-releases"
version = os.environ["AIMM_CLAUDE_VERSION"]
if version == "latest":
    version = get(f"{base}/latest").decode().strip()
if not re.fullmatch(r"[0-9A-Za-z.+-]+", version):
    sys.exit("ongeldige Claude-versie")
platform = {"amd64": "linux-x64", "arm64": "linux-arm64"}[arch]
manifest = json.loads(get(f"{base}/{version}/manifest.json"))
checksum = manifest.get("platforms", {}).get(platform, {}).get("checksum")
(out / "claude").write_bytes(checked(f"{base}/{version}/{platform}/claude", checksum))
for cli in ("codex", "claude"):
    (out / cli).chmod(0o755)
PY

# App: dependencies uitsluitend uit uv.lock, zonder dev-dependencies.
FROM tooling AS app
ENV UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1
# De CLI's (een laag van ruim 600 MB) vóór de broncode: een codewijziging hoeft die laag
# dan niet opnieuw te exporteren.
COPY --from=ai-clis /tmp/ai-clis/codex /tmp/ai-clis/claude /usr/local/bin/
# /data/codex: een nieuw volume `codex` neemt deze eigenaar (UID 1000) over (compose.yaml).
USER root
RUN install -d -o 1000 -g 1000 -m 700 /data/codex
USER 1000:1000
WORKDIR /app
COPY --from=manifests --chown=1000:1000 / ./
RUN uv sync --locked --no-dev --no-install-project
COPY --chown=1000:1000 backend/src ./src
RUN uv sync --locked --no-dev --no-editable
COPY --chown=1000:1000 backend/alembic.ini ./
COPY --chown=1000:1000 backend/migrations ./migrations
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["uvicorn", "aimm.application.http:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

# Test: met dev-dependencies en tests, voor de integratietests tegen de aparte
# testdatabase (`docker compose run --rm test`, laag 2). Geen bronmounts. `-n auto`:
# vier werkers als elke werkerdatabase klopt, anders serieel (backend/tests/conftest.py).
FROM tooling AS test
# Voorgecompileerde bytecode: elke werker van de parallelle suite start zonder eerst
# de dependencies te compileren (PYTHONDONTWRITEBYTECODE laat geen cache achter).
ENV UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1
WORKDIR /app
COPY --from=manifests --chown=1000:1000 / ./
RUN uv sync --locked --no-install-project
COPY --chown=1000:1000 backend/src ./src
COPY --chown=1000:1000 backend/alembic.ini ./
COPY --chown=1000:1000 backend/migrations ./migrations
COPY --chown=1000:1000 backend/tests ./tests
RUN uv sync --locked --no-editable
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1
CMD ["pytest", "-m", "integration", "-n", "auto", "-p", "no:cacheprovider"]
