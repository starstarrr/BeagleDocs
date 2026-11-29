# syntax=docker/dockerfile:1.7
# One image for API + worker: web app built with Node, C++ engine compiled, slim non-root runtime.

FROM node:26-bookworm-slim AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.12.7 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY engine/ engine/
COPY services/api/pyproject.toml services/api/
COPY services/api/papertrail services/api/papertrail
RUN uv sync --frozen --no-dev --package papertrail --extra azure --extra llm --extra mcp \
    && uv pip install --python .venv/bin/python ./engine \
    && .venv/bin/python -c "import ptcore; print('ptcore ok')"

FROM python:3.12-slim-bookworm AS runtime
# Pick up Debian security fixes released after the base image was built (Trivy fails the build otherwise).
# CI passes today's date so the build cache cannot keep a stale upgrade layer for more than a day.
ARG SECURITY_REFRESH=unset
RUN echo "security refresh: ${SECURITY_REFRESH}" && apt-get update && apt-get -y upgrade --no-install-recommends && rm -rf /var/lib/apt/lists/*
RUN groupadd --system app && useradd --system --gid app --home /app --no-create-home app
WORKDIR /app/services/api
COPY --from=build /app/.venv /app/.venv
COPY services/api/papertrail ./papertrail
COPY services/api/alembic.ini ./
COPY --from=web /web/dist ./web
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    PAPERTRAIL_ENV=prod PAPERTRAIL_STORAGE_DIR=/tmp/papertrail-storage
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status == 200 else 1)"
# API by default; the worker container runs `papertrail-worker` with the same image.
CMD ["uvicorn", "papertrail.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-server-header"]
