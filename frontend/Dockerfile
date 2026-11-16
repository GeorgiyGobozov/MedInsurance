# syntax=docker/dockerfile:1

# --- build stage -----------------------------------------------------------
FROM node:22-alpine AS build

WORKDIR /app

# pnpm is pinned through corepack; the store lives inside the image layer.
RUN corepack enable && corepack prepare pnpm@11.28.5 --activate

# pnpm configuration (nodeLinker, build-script policy) must be present *before* install:
# pnpm reads it from pnpm-workspace.yaml, and without the file it treats the ignored
# esbuild build script as a fatal error.
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
RUN pnpm install --frozen-lockfile

COPY . .

# Empty base URL means same-origin requests; nginx proxies the API prefixes.
ARG VITE_API_BASE_URL=""
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

# Демо-учётки на странице входа: в production-сборке скрыты по умолчанию.
# Для демонстрации передайте --build-arg VITE_SHOW_DEMO_CREDENTIALS=true.
ARG VITE_SHOW_DEMO_CREDENTIALS="false"
ENV VITE_SHOW_DEMO_CREDENTIALS=${VITE_SHOW_DEMO_CREDENTIALS}

RUN pnpm run build

# --- runtime stage ---------------------------------------------------------
FROM nginx:1.27-alpine AS runtime

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
