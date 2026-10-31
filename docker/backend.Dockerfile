# syntax=docker/dockerfile:1
# Buildcontext: de worktree-root (zie .dockerignore).

# Tooling: gepinde Python en uv voor lockfiles en dependencywijzigingen.
# Gebruik met backend/ gemount op /work (zie README); de omgeving blijft in de container.
FROM python:3.15.2-slim-trixie AS tooling
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /uvx /usr/local/bin/
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv
RUN groupadd --gid 1000 aimm \
    && useradd --uid 1000 --gid 1000 --create-home aimm \
    && install -d -o 1000 -g 1000 /opt/venv /work /app
USER 1000:1000
WORKDIR /work

# App: dependencies uitsluitend uit uv.lock, zonder dev-dependencies.
FROM tooling AS app
ENV UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1
WORKDIR /app
COPY --chown=1000:1000 backend/pyproject.toml backend/uv.lock backend/.python-version ./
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
# testdatabase (`docker compose run --rm test`, laag 2). Geen bronmounts.
FROM tooling AS test
ENV UV_NO_CACHE=1
WORKDIR /app
COPY --chown=1000:1000 backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --locked --no-install-project
COPY --chown=1000:1000 backend/src ./src
COPY --chown=1000:1000 backend/alembic.ini ./
COPY --chown=1000:1000 backend/migrations ./migrations
COPY --chown=1000:1000 backend/tests ./tests
RUN uv sync --locked --no-editable
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1
CMD ["pytest", "-m", "integration", "-p", "no:cacheprovider"]
