# Panama Auto Finance Simulator

[![CI](https://github.com/javiergilmr/panama-auto-finance-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/javiergilmr/panama-auto-finance-simulator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Which new cars can I afford, and what would each one really cost me?**

**[Try the live demo](https://panama-auto-finance.onrender.com)** (free hosting: the first visit can take about a minute while the app wakes up).

Car listings show a price. Buyers need the monthly payment, the interest and the total. This web app calculates them for every car in a catalog, under the same loan conditions, and shows which ones fit a monthly budget.

![Overview: the monthly payment of every car against a $300 budget](docs/screenshots/overview.png)

> **Personal demo with fictional data.** Every brand, model, dealership and price is invented. Rates, insurance premiums and results are estimates, not quotes or credit offers.

**En español:** simulador de financiamiento de autos nuevos en Panamá, hecho como proyecto de demostración con un catálogo ficticio. Calcula la letra, los intereses y el costo final de cada auto, y muestra cuáles caben en tu presupuesto. La interfaz está en español e inglés.

## An example

A fictional Altamar Faro at $17,990, with 40% down, a 7.95% annual rate and 60 months:

| Down payment | Monthly payment | Total interest | Final cost |
|---|---|---|---|
| $7,196.00 | **$218.61** | $2,322.26 | $20,312.26 |

Change any condition and every car is recalculated.

## What you can do

- **Find cars within your budget.** See every payment at once, marked green or red.
- **Calculate a loan.** Choose a car or type a price, set the down payment and a term from 12 to 96 months, and get the full payment schedule.
- **Compare up to three cars** side by side.
- **Plan extra payments** and see the months and interest you save.
- **Estimate insurance**, always kept apart from the loan. A separate card shows payment plus insurance, per month and every two weeks, for cash-flow planning only.
- **See the body type** as a simple drawing of a sedan, hatchback, SUV, pickup or MPV. It is never a photo, since the catalog gives no model year.
- **Follow prices.** Each change in the daily catalog is recorded.
- **Share a simulation** with a link. It holds only the numbers, with no account or personal data.

| Compare cars | Calculate a loan (dark mode) |
|---|---|
| ![Three cars side by side](docs/screenshots/compare.png) | ![Loan calculator](docs/screenshots/calculator-dark.png) |

## How it works

```mermaid
flowchart LR
    market[Fictional market] --> etl[Daily pipeline] --> db[(PostgreSQL)] --> api[FastAPI] --> web[React app]
```

A simulated market publishes a new catalog every morning, with price changes, launches and withdrawals. A data pipeline normalizes it, validates it and saves it with its price history. The market is deterministic, so the same day always gives the same catalog.

## Run it

### On Render

The live demo runs at https://panama-auto-finance.onrender.com. To deploy your own copy:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/javiergilmr/panama-auto-finance-simulator)

The Blueprint in `render.yaml` creates a free web service and a free database. See [the deployment guide](docs/DEPLOYMENT.md) for the free plan's limits.

### On your computer

You need Docker.

```sh
git clone https://github.com/javiergilmr/panama-auto-finance-simulator.git
cd panama-auto-finance-simulator
cp .env.example .env        # then set POSTGRES_PASSWORD
docker compose up -d --build
```

Open http://localhost:8080. The first start builds 120 days of history in a few seconds. API documentation is at http://localhost:8080/docs.

## Engineering highlights

**A market that behaves like a real one.** Prices move on Mondays, models launch and retire, and some listings arrive imperfect: a brand in capitals, missing seats or dealership. The pipeline normalizes what it can, stores gaps as `NULL` and logs every issue on the **Data Pipeline** page.

**Exact money.** Amounts are `Decimal` in Python and `NUMERIC` in PostgreSQL. Payments are rounded to the cent each month and totals are added from those rows, so the summary always matches the schedule. Tests check the invariants over 160 combinations of price, rate and term.

**Failure keeps the last good catalog.** An empty, mostly invalid or suspiciously small catalog never removes vehicles. The app warns on every page from the first failed refresh and retries every hour.

**One container.** The API serves the React app and runs the daily refresh in a thread, so a single free web service is enough. Losing the database loses nothing: the history is rebuilt on start.

## Limits

- The catalog is fictional. Use the calculator's "Other price" option to simulate a real car.
- Loans use fixed payments. Bank fees, taxes and promotions are not included.
- On Render's free plan the app sleeps after 15 minutes without visits and takes about a minute to wake.

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query |
| API | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Data | PostgreSQL 17 |
| Delivery | Docker, Docker Compose, Render, GitHub Actions |

## Tests

```sh
sh scripts/test-backend.sh                     # lint, unit and integration tests in Docker
cd frontend && npm ci && npm test              # frontend unit tests, Node 24

pip install -r e2e/requirements.txt            # end-to-end tests in a real browser
sh scripts/test-e2e.sh --browser-channel chrome
```

## Documentation

- [Architecture and decisions](docs/ARCHITECTURE.md)
- [Data model](docs/DATA_MODEL.md)
- [Deployment and configuration](docs/DEPLOYMENT.md)
- [Working with Claude Code in this repository](CLAUDE.md), with specialized agents and skills in `.claude/`

## About

Built by [Javier Gil](https://github.com/javiergilmr), a data and analytics specialist in Panama City. The app's **About** page tells why.

## License

[MIT](LICENSE)
