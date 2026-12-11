# Imagen oficial de uv: instala las dependencias exactas de uv.lock.
FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# Primero solo las dependencias: esta capa se reutiliza mientras uv.lock no cambie.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# Luego el código del proyecto.
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

# ------------------------------------------------------------------- ejecución
# Solo el entorno ya instalado y el código: sin uv ni herramientas de compilación.
FROM python:3.13-slim-trixie AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

RUN groupadd --system --gid 1000 nexora \
    && useradd --system --uid 1000 --gid nexora --home-dir /app nexora

WORKDIR /app
COPY --from=builder --chown=nexora:nexora /app /app

# Carpetas que se montan como volúmenes: deben pertenecer al usuario sin privilegios.
RUN mkdir -p /app/DATA /app/.cache/models \
    && chown -R nexora:nexora /app/DATA /app/.cache

USER nexora

EXPOSE 1930

# La API por defecto; el worker usa este mismo contenedor con otro comando.
CMD ["nexora"]