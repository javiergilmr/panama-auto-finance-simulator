FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/srv/backend:/srv
WORKDIR /srv
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir --root-user-action=ignore -r backend/requirements.txt
RUN useradd --create-home --uid 10001 app \
    && mkdir -p data/raw data/processed && chown -R app data
COPY backend backend
COPY pipelines pipelines
COPY data/sample data/sample
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--proxy-headers", "--forwarded-allow-ips", "*"]

FROM runtime AS test
USER root
COPY backend/requirements-dev.txt backend/
RUN pip install --no-cache-dir --root-user-action=ignore -r backend/requirements-dev.txt
COPY pyproject.toml .
COPY e2e e2e
CMD ["pytest"]
