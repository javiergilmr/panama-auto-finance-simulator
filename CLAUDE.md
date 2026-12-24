# Panama Auto Finance Simulator

Web app to browse, compare and simulate financing for new cars in Panama, as a public portfolio demo.
Every vehicle, brand, dealership and price is fictional: a simulated market in `pipelines/extract/market.py` publishes a new catalog each day.
Only the About page names Banco General, as the author's inspiration, together with a no-affiliation statement. Never add its data, branding or links anywhere else.

## Architecture

| Path | Contents |
|---|---|
| `backend/app` | FastAPI: `api` (routes), `schemas`, `services` (rules), `repositories` (queries), `models` |
| `pipelines` | ETL: `extract` (fictional market), `transform`, `validation`, `load`, `runner.py`, `schedule.py` |
| `frontend/src` | React app: `pages`, `components`, `hooks`, `services`, `utils` |
| `e2e` | Playwright tests (Python) |
| `docs` | Architecture, data model, deployment |

One Docker image runs the API, the daily refresh (a thread) and the built React app. Services: `db` and `app`. Render deploys the same image from `render.yaml`. See `docs/ARCHITECTURE.md`.

## Commands

```sh
docker compose up -d --build                      # whole app on http://localhost:8080
docker compose exec app python -m pipelines run   # load any missing market day now
sh scripts/test-backend.sh                        # lint + unit + integration tests
sh scripts/test-e2e.sh --browser-channel chrome   # end-to-end tests, fixed test catalog
```

Frontend, with Node 24 inside `frontend/`: `npm run typecheck`, `npm test`, `npm run dev`.

## Branches

- Work on `dev`. When a change is ready, open a pull request from `dev` to `main`.
- Never commit straight to `main`: Render deploys every push to `main`, so the live demo changes only when a pull request is merged.
- CI runs on pushes to `main` and `dev` and on every pull request.

## Code conventions

- Python 3.12, formatted and linted by Ruff (`pyproject.toml`). TypeScript in strict mode.
- Money is `Decimal` / `NUMERIC(12,2)`. Never `float`.
- Loan math exists only in `backend/app/services/financing.py`. The browser never computes loans.
- The market is deterministic: the catalog of a given day must always be the same.
- UI texts use `t("español", "English")`. Code, comments and docs are in English.
- Comments explain why, not what.

## Rules that must not break

- Insurance is never added to the loan payment, the final cost or the budget check. The Calculator's "payment + insurance" card is the only place they appear together: it is informational, adds in whole cents and feeds nothing else.
- Missing data is stored as `NULL`. Never invent values to fill a gap.
- A suspicious catalog (empty, mostly invalid, or a sharp drop) never deactivates vehicles.
- The UI always says that the catalog is fictional.
- Never use real brands, models, dealerships or prices in the market or in test data.

## Security

- No secrets in the repository; configuration comes from `.env` or the host's dashboard.
- `/api/v1/admin/*` needs `ADMIN_API_KEY` and is disabled when it is empty, as on Render.
- Do not request or store personal or banking data.

## Agents

| Agent | Responsible for |
|---|---|
| `solution-architect` | Cross-cutting design |
| `data-engineer` | `pipelines/` |
| `backend-engineer` | `backend/app`, migrations |
| `frontend-engineer` | `frontend/` |
| `financial-calculation-validator` | Independent check of every calculation (read-only) |
| `qa-engineer` | Tests |
| `security-reviewer` | Security review (read-only) |
| `documentation-specialist` | README, `docs/`, this file |

## Testing strategy

- Unit: formulas, the fictional market, normalization, formatting.
- Integration: pipeline, schedule and API against real PostgreSQL.
- End to end: main user flows in a browser, on a disposable stack with the fixed catalog in `data/sample/test_catalog.json`.
- Every bug fix starts with a failing test.

## Definition of done

1. Lint, type checks and all three test suites pass.
2. Calculation changes were verified by a method independent of the code.
3. UI changes were viewed at 375 px and 1440 px, in light and dark mode.
4. Schema changes include a migration and an updated diagram.
5. Documentation and `.env.example` match the behavior.
