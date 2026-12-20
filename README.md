# Panama Auto Finance Simulator

[![CI](https://github.com/javiergilmr/panama-auto-finance-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/javiergilmr/panama-auto-finance-simulator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Which new cars in Panama can I afford, and what would each one really cost me?**

Listings show the price of a car. Buyers need the monthly payment, the interest and the total. This web app calculates them for every new car in a public listing, under the same loan conditions, and shows which ones fit a monthly budget.

![Overview: the monthly payment of every car against a $300 budget](docs/screenshots/overview.png)

> **Independent, personal project.** It is not an official Banco General tool and is not affiliated with the bank. Rates, insurance premiums and results are estimates, not quotes or credit offers.

**En español:** simulador independiente para comparar autos nuevos en Panamá. Calcula la letra mensual, los intereses y el costo final de cada auto, y muestra cuáles caben en tu presupuesto. La interfaz está en español e inglés.

## An example

A Kia Sonet listed at $17,995 in December 2026, with 40% down, a 7.95% annual rate and 60 months:

| Down payment | Monthly payment | Total interest | Final cost |
|---|---|---|---|
| $7,198.00 | **$218.67** | $2,322.90 | $20,317.90 |

Change any condition and every car is recalculated.

## What you can do

- **Find cars within your budget.** See every payment at once, marked green or red.
- **Calculate a loan.** Choose a car or type a price, set the down payment and a term from 12 to 96 months, and get the full payment schedule.
- **Compare up to three cars** side by side.
- **Plan extra payments** and see the months and interest you save.
- **Estimate insurance**, always kept apart from the loan.
- **Follow prices.** Each change found by the daily refresh is recorded.
- **Share a simulation** with a link. It holds only the numbers, with no account or personal data. The link works for anyone who can reach your copy of the app.

| Compare cars | Calculate a loan (dark mode) |
|---|---|
| ![Three cars side by side](docs/screenshots/compare.png) | ![Loan calculator](docs/screenshots/calculator-dark.png) |

## How it works

```mermaid
flowchart LR
    source[Clasificados BG] --> etl[Daily ETL] --> db[(PostgreSQL)] --> api[FastAPI] --> web[React app]
```

Once a day, a data pipeline reads the public listing, checks it and saves it in a database. The app reads only from that database, so using it never sends requests to the source.

## Run it

There is no public demo: the app runs on your own computer. You need Docker.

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

## Limits

- The listing is filtered to cars of up to $25,000.
- The source does not publish the model year, so the app does not show one.
- Loans use fixed payments. Bank fees, taxes and promotions are not included.
- Price history starts on the day you first run the app.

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
