# Architecture

```mermaid
flowchart LR
    market["Fictional market<br/>publishes daily at 6:00"]
    subgraph app[One container]
        schedule["Scheduler thread<br/>checks every 10 minutes"]
        pipeline["Pipeline<br/>normalize, validate, load"]
        api["FastAPI<br/>/api/v1"]
        web["React app<br/>static files"]
    end
    db[("PostgreSQL")]
    browser[Browser]
    market --> schedule --> pipeline --> db
    api --> db
    browser --> web
    browser --> api
```

Locally, Docker Compose runs the container and PostgreSQL. On Render, `render.yaml` runs the same image as a free web service with a free database.

## Daily refresh

```mermaid
flowchart TD
    A[Find the oldest published day not loaded yet] --> B{Any?}
    B -- no --> Z[Wait ten minutes]
    B -- yes --> C[Ask the market for that day's catalog]
    C --> D[Normalize and validate every record]
    D --> E{Empty or mostly invalid?}
    E -- yes --> F[Keep the last catalog<br/>FAILED, retry in an hour]
    E -- no --> G[Upsert vehicles and record price changes]
    G --> H{Sharp drop in vehicles?}
    H -- yes --> I[Deactivate nothing<br/>PARTIAL]
    H -- no --> J[Deactivate missing vehicles<br/>SUCCESS]
    J --> A
    I --> A
```

Each run is dated at the market's publication time, so the price history keeps real dates even when several days are loaded at once. Loading happens in one transaction, and a PostgreSQL advisory lock prevents two refreshes at once.

## Decisions

**A fictional market instead of real listings.** The demo is public. Invented brands, models and prices keep it free of anyone else's content while the pipeline, the history and the dashboards behave as they would with real data. The market publishes imperfect records on purpose (a brand written in capitals, missing seats or dealership) so the normalization and validation steps have work to do.

**A deterministic market.** Randomness is seeded with each vehicle and week, so the catalog of any day is always the same. The history can be rebuilt at any time, tests can check it, and losing the database loses nothing.

**One container.** The API serves the built React app and runs the scheduler in a thread. A free Render web service is enough, and there is only one thing to deploy. The cost is a single process: the rate limiter and the scheduler live in memory, so the app must run with one worker.

**One implementation of the loan math.** The backend calculates everything with `Decimal`. The frontend asks for results after a 250 ms pause in typing. A copy in TypeScript would respond slightly faster but would be a second formula to keep correct.

**Totals come from the schedule.** Each row is rounded to the cent and totals add those rows, so the summary, the table and the chart always agree. `payment × months` would differ by some cents.

**Price history stores changes, not snapshots.** A new row is written only when a price differs, which keeps the table small and makes "what changed" a direct query.

**Saved scenarios are anonymous.** Sharing a simulation stores only its numbers under a random UUID. There are no accounts and no personal data.

## Known limits

- On Render's free plan the service sleeps after 15 minutes without visits and takes about a minute to wake. The missing days load as soon as it starts.
- Render's free PostgreSQL expires after 30 days. Because the data is rebuilt on start, a new database is enough; see `docs/DEPLOYMENT.md`.
- Behind Render's proxy the API trusts the forwarded client address, which a client can forge. The rate limit is a courtesy, not a defense.
