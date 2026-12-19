---
name: web-data-extraction
description: How the Clasificados BG catalog is read and how to repair it when the site changes. Use when editing pipelines/extract or when a run is PARTIAL or FAILED.
---

# Reading the catalog

## Facts about the source
- Server-rendered WordPress (Avada). No browser is needed.
- Results come in random order on every request, so pages overlap.
- Cards hold brand, model, price, seats, doors, fuel and dealership. Attributes are identified only by icon (`fa-user`, `car-door`, `car-fuel`, `car-gearbox`).
- The vehicle type exists only as a filter. Transmission exists only on the vehicle page.
- On a vehicle page use `#price-data`. `.format-price` also matches the related cars.

## Diagnosing a failed run
1. Read `message` in `etl_execution_logs` and the rows in `etl_data_quality_errors`.
2. `SourceStructureError`: the markup changed. Save one page locally, compare it with the selectors in `parser.py`, reproduce it in `backend/tests/fake_source.py`, then fix the parser.
3. `AccessDenied`: stop. Do not change the user agent, add proxies or retry harder. Tell the project owner.
4. `incomplete_extraction`: compare `expected_count` with `extracted_count`. Temporary listing errors clear on the next run.

## Limits
One request at a time, one second apart, three attempts at most. Do not raise these.
