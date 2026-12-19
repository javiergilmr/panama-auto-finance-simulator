# Implementation plan

## 1. Source feasibility (checked 2026-12-18)

| Question | Finding | Consequence |
|---|---|---|
| Is the catalog server-rendered? | Yes | HTTPX + BeautifulSoup are enough; Playwright is not used for extraction |
| robots.txt | 404 (no restrictions published) | The pipeline still checks it on every run and stops if a rule ever disallows the path |
| Published terms on automated access | None found; footer says "Todos los derechos reservados" | Facts (price, model) are stored with a link to the source; images are **not** reused by default |
| Pagination | 2 pages, 49 vehicles at `precio-max=25000` | Follow the `rel=next` link, never guess page counts |
| **Result order** | **Shuffled on every request** | One walk of both pages returned only 39 of 49 distinct vehicles. See section 2 |
| Vehicle type | Missing from cards; available as a filter | Query once per type |
| Transmission | Only on the detail page | Fetch details politely and cache them for 7 days |
| Version/trim | Never published as its own field | Stored as `NULL`, not guessed |

## 2. Completeness strategy

1. Walk the unfiltered listing once. The number of cards is the expected total.
2. Query each vehicle-type filter. Each fits on one page today, so the shuffle is harmless, and the filter supplies the type.
3. If a listing spans several pages, repeat the walk (bounded) until the distinct vehicles match the cards counted.
4. If the total still does not match, the run is `PARTIAL`: prices are updated but no vehicle is deactivated.

## 3. Risks

| Risk | Mitigation |
|---|---|
| Markup changes | Structure checks raise an error; the last valid catalog stays in place |
| Source offline or blocking | Bounded retries; 401/403 stops immediately; no evasion |
| A bad extraction wipes the catalog | Deactivation needs a complete run and at least 50% of the active catalog |
| Floating-point money | `Decimal` in Python, `NUMERIC(12,2)` in PostgreSQL |
| Estimates read as bank offers | Disclaimer on every page and in the API description |

## 4. Architecture

Four containers: `db` (PostgreSQL), `api` (FastAPI), `etl` (scheduler, same image as the API) and `web` (nginx with the React build, proxying `/api`).
All financial math lives in the backend; the browser only renders results, so there is one formula to validate.

## 5. Phases

1. Planning: source analysis, data model, this document
2. Data engineering: extract, transform, validate, load
3. Backend: financial engine, API
4. Frontend: seven views
5. Testing: unit, integration, end-to-end
6. Deployment: Compose, CI
7. Portfolio: README, diagrams, screenshots
