# syntax=docker/dockerfile:1

# Frontend de Nexora: Next.js en modo standalone, sin el código fuente ni las
# dependencias de desarrollo en la imagen final.
ARG NODE_VERSION=22

# --- Base: Node con pnpm (la versión exacta sale de "packageManager") ------------
FROM node:${NODE_VERSION}-alpine AS base
ENV NEXT_TELEMETRY_DISABLED=1
RUN corepack enable
WORKDIR /app

# --- Dependencias: se reinstalan solo si cambia el lockfile ----------------------
FROM base AS deps
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN --mount=type=cache,id=pnpm-store,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile

# --- Build ------------------------------------------------------------------------
FROM base AS build
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# public/ puede no existir en un clon (Git no guarda carpetas vacías): se crea
# para que la etapa final siempre la encuentre.
# La URL de la API no se fija al compilar: se lee al ejecutar (NEXORA_API_URL).
RUN mkdir -p public && pnpm build

# --- Imagen final: solo el servidor standalone y los archivos estáticos ------------
FROM node:${NODE_VERSION}-alpine AS runtime
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0
WORKDIR /app

# Usuario sin privilegios ("node" ya viene en la imagen oficial).
COPY --from=build --chown=node:node /app/public ./public
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node

EXPOSE 3000
CMD ["node", "server.js"]