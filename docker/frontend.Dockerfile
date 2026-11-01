# syntax=docker/dockerfile:1
# Buildcontext: de worktree-root (zie .dockerignore).

# Tooling: gepinde Node en pnpm (geen corepack), gelijk aan de PromptManager-runner;
# basis van de andere stages.
FROM node:26.13.0-trixie-slim AS tooling
RUN npm install --global pnpm@12.16.1 \
    && npm cache clean --force \
    && install -d -o node -g node /work /app
ENV NEXT_TELEMETRY_DISABLED=1
USER node
WORKDIR /work

# Lockfilecontrole als build-stap, zonder mounts: faalt als pnpm-lock.yaml niet bij
# package.json past (`docker build --target lockcheck`, zie README).
FROM tooling AS lockcheck
COPY --chown=node:node frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --lockfile-only --frozen-lockfile

# App: dependencies uitsluitend uit pnpm-lock.yaml; de build heeft geen draaiende API nodig.
FROM tooling AS app
WORKDIR /app
COPY --chown=node:node frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY --chown=node:node frontend/ ./
# Next.js legt rewrites vast tijdens de build; de interne API-URL is daarom een build-argument.
ARG AIMM_API_URL
RUN test -n "$AIMM_API_URL" && pnpm exec next build
ENV NODE_ENV=production
EXPOSE 3000
CMD ["node", "node_modules/next/dist/bin/next", "start", "--hostname", "0.0.0.0", "--port", "3000"]

# E2E: de Playwright-smoketest (`docker compose run --rm e2e`, laag 2). De officiële
# image levert Chromium met systeembibliotheken, in dezelfde versie als @playwright/test
# in pnpm-lock.yaml; Node en pnpm komen uit de tooling-stage, dependencies uitsluitend
# uit de lockfile.
FROM mcr.microsoft.com/playwright:v1.64.1-noble AS e2e
COPY --from=tooling /usr/local/bin/node /usr/local/bin/node
COPY --from=tooling /usr/local/lib/node_modules/pnpm /usr/local/lib/node_modules/pnpm
RUN ln -s /usr/local/lib/node_modules/pnpm/pnpm /usr/local/bin/pnpm \
    && install -d -o pwuser -g pwuser /e2e
ENV NEXT_TELEMETRY_DISABLED=1 \
    CI=1
USER pwuser
WORKDIR /e2e
COPY --chown=pwuser:pwuser frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY --chown=pwuser:pwuser frontend/playwright.config.ts frontend/tsconfig.json ./
COPY --chown=pwuser:pwuser frontend/tests ./tests
CMD ["pnpm", "exec", "playwright", "test"]
