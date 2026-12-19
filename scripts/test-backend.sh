#!/bin/sh
# Run backend checks inside Python 3.12 without rebuilding images: scripts/test-backend.sh [pytest args]
set -e
cd "$(dirname "$0")/.."
. ./.env
docker build -q --target test -f backend/Dockerfile -t pafs-test . >/dev/null
docker compose up -d --wait db 2>/dev/null
MSYS_NO_PATHCONV=1 docker run --rm --network panama-auto-finance_default \
  -v "$(pwd -W 2>/dev/null || pwd):/work" -w /work \
  -e PYTHONPATH=/work/backend:/work -e PYTHONDONTWRITEBYTECODE=1 \
  -e TEST_DATABASE_URL="postgresql+psycopg://$POSTGRES_USER:$POSTGRES_PASSWORD@db:5432/pafs_test" \
  pafs-test sh -c 'set -e; ruff format --check backend pipelines e2e; ruff check backend pipelines e2e; pytest "$@"' -- "$@"
