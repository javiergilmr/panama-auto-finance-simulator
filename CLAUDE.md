# Panama Auto Finance Simulator

Web app to browse, compare and simulate financing for new cars in Panama. The catalog comes from the public Clasificados BG listing.
It is an independent project. Never describe it, in the UI or in documents, as official or affiliated with Banco General.

## Architecture

| Path | Contents |
|---|---|
| `backend/app` | FastAPI: `api` (routes), `schemas`, `services` (rules), `repositories` (queries), `models` |
| `pipelines` | ETL: `extract`, `transform`, `validation`, `load`, orchestrated by `runner.py` |
| `frontend/src` | React app: `pages`, `components`, `hooks`, `services`, `utils` |
| `e2e` | Playwright tests (Python) |
| `docs` | Architecture, data model, deployment |

Services: `db`, `api`, `etl` (scheduler, same image as `api`), `web` (nginx). See `docs/ARCHITECTURE.md`.

## Commands

```sh
docker compose up -d --build                      # whole app on http://localhost:8080
docker compose exec etl python -m pipelines run   # refresh the catalog now
scripts/test-backend.sh                           # lint + unit + integration tests
scripts/test-e2e.sh --browser-channel chrome      # end-to-end tests, synthetic data
```

Frontend, with Node 24 inside `frontend/`: `npm run typecheck`, `npm test`, `npm run dev`.

## Code conventions

- Python 3.12, formatted and linted by Ruff (`pyproject.toml`). TypeScript in strict mode.
- Money is `Decimal` / `NUMERIC(12,2)`. Never `float`.
- Loan math exists only in `backend/app/services/financing.py`. The browser never computes loans.
- Site-specific selectors exist only in `pipelines/extract/parser.py`.
- UI texts use `t("español", "English")`. Code, comments and docs are in English.
- Comments explain why, not what.

## Rules that must not break

- Insurance is never added to the loan payment, the final cost or the budget check.
- Missing data is stored as `NULL`. Never invent prices, models or features.
- An incomplete extraction never deactivates vehicles.
- Synthetic data is always labelled and never shares a database with real data.
- Using the app never triggers a request to the source.

## Security

- No secrets in the repository; configuration comes from `.env`.
- `/api/v1/admin/*` needs `ADMIN_API_KEY` and is not exposed by nginx.
- Do not request or store personal or banking data.
- Respect robots.txt, 401 and 403. Never add evasion (proxies, fake user agents, CAPTCHA solving).
- Images are not stored unless `STORE_IMAGE_URLS=true`, which needs the publisher's permission.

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

- Unit: formulas, parsing, normalization, formatting.
- Integration: pipeline and API against real PostgreSQL, with a fake source that shuffles results like the real one.
- End to end: main user flows in a browser, on a disposable stack.
- Tests never call the real site. Every bug fix starts with a failing test.

## Definition of done

1. Lint, type checks and all three test suites pass.
2. Calculation changes were verified by a method independent of the code.
3. UI changes were viewed at 375 px and 1440 px, in light and dark mode.
4. Schema changes include a migration and an updated diagram.
5. Documentation and `.env.example` match the behavior.
