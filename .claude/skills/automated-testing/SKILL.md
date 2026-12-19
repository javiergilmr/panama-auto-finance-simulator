---
name: automated-testing
description: How to run and extend the unit, integration and end-to-end tests.
---

# Tests

| Suite | Command | Needs |
|---|---|---|
| Backend and pipeline | `scripts/test-backend.sh [pytest args]` | Docker |
| Frontend | `npm run typecheck && npm test` in `frontend/` | Node 24 |
| End to end | `scripts/test-e2e.sh --browser-channel chrome` | Docker, Python, Chrome |

- Integration tests recreate a database whose name ends in `_test`. The development database is never touched.
- `FakeSource` imitates the bank's site, including shuffled results. Use `overrides` to inject errors.
- End-to-end tests use their own Compose project and synthetic vehicles. `KEEP=1` leaves it running.
- Tests never call the real site.
