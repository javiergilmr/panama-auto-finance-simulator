# Panama Auto Finance Simulator

Compare the new cars on sale in Panama and see what each one would cost per month.

The app reads a public car listing once a day, keeps its price history, and applies the same loan conditions to every vehicle, so you can see which ones fit your budget.

> **Independent project.** This is not an official Banco General tool and is not affiliated with the bank. Rates, insurance premiums and results are estimates, not quotes or credit offers.

![Overview: monthly payment of every vehicle against the budget](docs/screenshots/overview.png)

## Features

- **Loan calculator**: fixed-payment loans from 12 to 96 months, down payment in dollars or percent, any vehicle or a custom price, full payment schedule, shareable links.
- **Comparison**: every vehicle under the same conditions, marked green or red against your monthly budget, with filters, sorting and a three-way side-by-side view.
- **Extra payments**: months and interest saved by paying additional principal.
- **Insurance**: an editable estimate by vehicle type, always shown apart from the loan.
- **Price history**: every price change found by the daily refresh.
- **Data pipeline page**: what was read, when, and any quality problems.
- Spanish and English, light and dark mode, phone to desktop.

| Comparison | Calculator (dark) |
|---|---|
| ![Comparison](docs/screenshots/compare.png) | ![Calculator](docs/screenshots/calculator-dark.png) |

## Run it

You need Docker.

```sh
git clone https://github.com/javiergilmr/panama-auto-finance-simulator.git
cd panama-auto-finance-simulator
cp .env.example .env        # then set POSTGRES_PASSWORD
docker compose up -d --build
```

Open http://localhost:8080. The first catalog load takes about two minutes. API documentation is at http://localhost:8000/docs.

## If the source stops working

The catalog depends on one public page, which can go offline, move or change its design at any time.

**What the app does on its own**

- Keeps the last valid catalog. A failed read never deletes or withdraws vehicles.
- Tries again every hour while the app is running.
- Shows a yellow notice on every page from the **first** failed refresh, with the date of the prices on screen. It also appears when the catalog is more than 48 hours old, for example after the computer was off.
- Explains the cause on the **Data Pipeline** page ("Fuente de datos"), which also confirms in green when the data is up to date.

There are no emails or push notifications: the notice is only visible inside the app.

**What needs a person**

| Cause shown | What to do |
|---|---|
| The link could not be opened | Open it in a browser. If the address changed, set the new one as `SOURCE_URL` in `.env` and run `docker compose up -d` |
| The page changed | Update the selectors in `pipelines/extract/parser.py` |
| Automated reading was not allowed | Stop the refresh with `docker compose stop etl`. Do not work around it |
| Unexpected error | Read `docker compose logs etl` |

To try again without waiting: `docker compose exec etl python -m pipelines run`.

## Engineering highlights

**The source shuffles its results.** Reading its two pages once returned 49 cards but only 39 different vehicles: a fifth of the catalog was missing and nothing had failed. The pipeline counts what it should find, reads the listing through its type filters, repeats when needed, and reports the run as incomplete if anything is still missing. An incomplete run never removes vehicles.

**Exact money.** Amounts are `Decimal` in Python and `NUMERIC` in PostgreSQL. Payments are rounded to the cent each month and totals are added from those rows, so the summary always matches the schedule. Tests check the invariants over 160 combinations of price, rate and term.

**Failure keeps the last good catalog.** If the site is offline, refuses access or changes its layout, the app keeps working with the previous data and warns from the first failure. See [If the source stops working](#if-the-source-stops-working).

**Polite extraction.** One request per second, bounded retries, robots.txt checked on each run, no evasion, and no reuse of the publisher's images.

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query |
| API | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Pipeline | HTTPX, BeautifulSoup |
| Data | PostgreSQL 17 |
| Delivery | Docker Compose, nginx, GitHub Actions |

```mermaid
flowchart LR
    source[Clasificados BG] --> etl[Daily ETL] --> db[(PostgreSQL)] --> api[FastAPI] --> web[React app]
```

## Tests

```sh
scripts/test-backend.sh                        # lint, unit and integration tests in Docker
cd frontend && npm ci && npm test              # frontend unit tests, Node 24

pip install -r e2e/requirements.txt            # end-to-end tests in a real browser
scripts/test-e2e.sh --browser-channel chrome
```

Tests use synthetic data and never contact the real site.

## Documentation

- [Architecture and decisions](docs/ARCHITECTURE.md)
- [Data model](docs/DATA_MODEL.md)
- [Deployment and administration](docs/DEPLOYMENT.md)
- [Implementation plan and source analysis](IMPLEMENTATION_PLAN.md)
- [Working with Claude Code in this repository](CLAUDE.md), with specialized agents and skills in `.claude/`

## License

[MIT](LICENSE) for the code. Catalog data belongs to its publishers.
