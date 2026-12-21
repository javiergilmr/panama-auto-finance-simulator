---
name: automated-testing
description: How to run and extend the unit, integration and end-to-end tests.
---

# Tests

| Suite | Command | Needs |
|---|---|---|
| Backend and pipeline | `sh scripts/test-backend.sh [pytest args]` | Docker |
| Frontend | `npm run typecheck && npm test` in `frontend/` | Node 24 |
| End to end | `sh scripts/test-e2e.sh --browser-channel chrome` | Docker, Python, Chrome |

- Integration tests recreate a database whose name ends in `_test`. The development database is never touched.
- Pipeline tests build catalogs with `car()` in `test_pipeline.py`; the market itself has its own tests.
- End-to-end tests use their own Compose project and the fixed catalog in `data/sample/test_catalog.json`. `KEEP=1` leaves it running.
- All test data is fictional.
