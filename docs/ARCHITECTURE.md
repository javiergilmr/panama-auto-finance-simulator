# Architecture

```mermaid
flowchart LR
    source["Clasificados BG<br/>(public site)"]
    subgraph compose[Docker Compose]
        etl["etl<br/>daily scheduler"]
        db[("db<br/>PostgreSQL 17")]
        api["api<br/>FastAPI"]
        web["web<br/>nginx + React build"]
    end
    browser[Browser]
    admin[Administrator]
    source -- "HTML, one request per second" --> etl
    etl -- upsert --> db
    api -- read --> db
    browser --> web
    web -- "/api/*" --> api
    admin -- "API key, port 8000 only" --> api
```

Users never cause traffic to the source: the API reads only from PostgreSQL.

## Catalog refresh

```mermaid
flowchart TD
    A[Check robots.txt] --> B[Walk the full listing:<br/>cards counted = expected total]
    B --> C[Read each vehicle-type listing]
    C --> D{All vehicles seen?}
    D -- no --> E[Walk again, up to 8 passes] --> D
    D -- yes --> F[Fetch vehicle pages<br/>not read in the last 7 days]
    F --> G[Normalize and validate]
    G --> H[Upsert and record price changes]
    H --> I{Complete and<br/>not a suspicious drop?}
    I -- yes --> J[Deactivate missing vehicles<br/>SUCCESS]
    I -- no --> K[Deactivate nothing<br/>PARTIAL]
    B -- "offline or new layout" --> L[Keep the last catalog<br/>FAILED]
```

Loading happens in one transaction, and a PostgreSQL advisory lock prevents two refreshes at once.

## Decisions

**Measure completeness instead of assuming it.** The source returns results in random order on every request. In a test, its two pages held 49 cards but only 39 distinct vehicles, so a normal crawler would lose a fifth of the catalog without any error. The type filters avoid the problem, because each fits on one page, and they also supply the vehicle type, which the cards omit.

**No headless browser for extraction.** The HTML is rendered on the server. HTTPX and BeautifulSoup do the job with less load on the source.

**One implementation of the loan math.** The backend calculates everything with `Decimal`. The frontend asks for results after a 250 ms pause in typing. A copy in TypeScript would respond slightly faster but would be a second formula to keep correct.

**Totals come from the schedule.** Each row is rounded to the cent and totals add those rows, so the summary, the table and the chart always agree. `payment x months` would differ by some cents.

**Price history stores changes, not snapshots.** A new row is written only when a price differs, which keeps the table small and makes "what changed" a direct query.

**The scheduler is a small loop, not Airflow or Celery.** There is one daily job. It reads the last run from the database, so restarts do not cause extra runs.

**Images are not reused.** The source reserves all rights, so the pipeline drops image URLs unless `STORE_IMAGE_URLS=true`. Each vehicle links to its original page.

**Source labels are kept.** The bank lists some hatchbacks (Kia Picanto, Hyundai Grand i10 HB) as sedans. The app shows what is published, and the insurance premium can be edited by the user. "Camioneta" is mapped to SUV, with the original label stored next to it.

**Saved scenarios are anonymous.** Sharing a simulation stores only its numbers under a random UUID. There are no accounts and no personal data.

## Known limits

- The configured source URL has a $25,000 price filter. A vehicle whose price rises above it disappears from the catalog and is marked as withdrawn. Set `SOURCE_URL` to change it.
- Rate limits are kept in memory, per API process. Running several API replicas needs a shared store such as Redis.
- The published prices are "from" prices. Some vehicle pages mention a version in their description, but the pipeline does not read it yet, so `version` is empty.
- If the site changes its layout, the refresh fails safely but needs a code change in `pipelines/extract/parser.py`.
