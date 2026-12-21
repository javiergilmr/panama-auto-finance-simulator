# One image runs everything: the API, the daily catalog refresh and the built React app.

FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/srv/backend:/srv
WORKDIR /srv
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir --root-user-action=ignore -r backend/requirements.txt
RUN useradd --create-home --uid 10001 app \
    && mkdir -p data/raw data/processed && chown -R app data
COPY backend backend
COPY pipelines pipelines
COPY data/sample data/sample

FROM base AS test
COPY backend/requirements-dev.txt backend/
RUN pip install --no-cache-dir --root-user-action=ignore -r backend/requirements-dev.txt
COPY pyproject.toml .
COPY e2e e2e
CMD ["pytest"]

FROM node:24-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY frontend ./
RUN npm run build

FROM base AS runtime
COPY --from=web /web/dist /srv/web
ENV STATIC_DIR=/srv/web RUN_SCHEDULER=true
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=4s --start-period=20s \
    CMD python -c "import os, urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", 8000)}/health')"
# Hosts such as Render set PORT. One worker: the rate limiter and the scheduler live in memory.
CMD ["sh", "-c", "alembic -c backend/alembic.ini upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --proxy-headers --forwarded-allow-ips '*'"]
