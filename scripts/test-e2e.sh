#!/bin/sh
# End-to-end tests on a separate, disposable stack loaded with synthetic data.
#   scripts/test-e2e.sh [pytest args]      e.g. --browser-channel chrome
# Needs: pip install -r e2e/requirements.txt
set -e
cd "$(dirname "$0")/.."
export COMPOSE_PROJECT_NAME=pafs-e2e COMPOSE_FILE=docker-compose.yml COMPOSE_DISABLE_ENV_FILE=1
export POSTGRES_USER=e2e POSTGRES_PASSWORD=e2e-only POSTGRES_DB=e2e
export WEB_PORT=8090 API_PORT=8091 DB_PORT=5441
export RATE_LIMIT_PER_MINUTE=100000 # all test browsers share one address
# KEEP=1 leaves the stack running, to repeat the tests quickly.
[ -n "$KEEP" ] || trap 'docker compose down -v >/dev/null 2>&1' EXIT
docker compose up -d --build --wait api web
docker compose run --rm -T --no-deps etl python -m pipelines seed-synthetic
"${PYTHON:-python}" -m pytest e2e -c e2e/pytest.ini -n 4 --base-url http://localhost:8090 "$@"
