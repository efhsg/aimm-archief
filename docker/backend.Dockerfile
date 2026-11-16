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
# pdftotext voor de tekstextractie van Evidence (F2.8); prlimit komt uit util-linux.
RUN apt-get update \
    && apt-get install -y --no-install-recommends poppler-utils \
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

# Codex CLI voor cijfers uit documenten (documentcijfers): de gepinde release voor
# x86_64, gecontroleerd op SHA-256. Alleen de app-image krijgt het binaire bestand.
FROM tooling AS codex
ADD --chmod=644 --checksum=sha256:9af4d751fce183faedea629437d5252dbf458eeb04130cf4f97be844621ea985 \
    https://github.com/openai/codex/releases/download/rust-v0.169.0/codex-x86_64-unknown-linux-musl.tar.gz \
    /tmp/codex.tar.gz
RUN tar -xzf /tmp/codex.tar.gz -C /tmp \
    && install -m 755 /tmp/codex-x86_64-unknown-linux-musl /tmp/codex

# App: dependencies uitsluitend uit uv.lock, zonder dev-dependencies.
FROM tooling AS app
ENV UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1
WORKDIR /app
COPY --from=manifests --chown=1000:1000 / ./
RUN uv sync --locked --no-dev --no-install-project
COPY --chown=1000:1000 backend/src ./src
RUN uv sync --locked --no-dev --no-editable
COPY --chown=1000:1000 backend/alembic.ini ./
COPY --chown=1000:1000 backend/migrations ./migrations
COPY --from=codex /tmp/codex /usr/local/bin/codex
# /data/codex: een nieuw volume `codex` neemt deze eigenaar (UID 1000) over (compose.yaml).
USER root
RUN install -d -o 1000 -g 1000 -m 700 /data/codex
USER 1000:1000
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["uvicorn", "aimm.application.http:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

# Test: met dev-dependencies en tests, voor de integratietests tegen de aparte
# testdatabase (`docker compose run --rm test`, laag 2). Geen bronmounts.
FROM tooling AS test
ENV UV_NO_CACHE=1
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
CMD ["pytest", "-m", "integration", "-p", "no:cacheprovider"]
