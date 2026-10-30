# syntax=docker/dockerfile:1
# Buildcontext: de worktree-root (zie .dockerignore).

# Tooling: gepinde Node en pnpm (geen corepack) voor lockfile en dependencywijzigingen.
# Gebruik met frontend/ gemount op /work (zie README).
FROM node:26.13.0-trixie-slim AS tooling
RUN npm install --global pnpm@12.16.1 \
    && npm cache clean --force \
    && install -d -o node -g node /work /app
ENV NEXT_TELEMETRY_DISABLED=1
USER node
WORKDIR /work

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
