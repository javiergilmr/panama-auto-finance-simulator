---
name: synthetic-market
description: How the fictional car market and the daily catalog refresh work. Use when editing pipelines/extract/market.py or pipelines/schedule.py, or when a run is PARTIAL or FAILED.
---

# The fictional market

- `MODELS` lists every vehicle: brand, model, type, base price, seats, doors, fuel, transmission, dealership, and the weeks it is listed (`since_week`, `until_week`, counted from `EPOCH`).
- Prices may change at the start of each week (12% odds, -6% to +5%), stay within 85% to 112% of the base price and end in 90.
- Randomness is seeded with the slug and the week, so `publish(day)` is always the same for a given day. Do not use the clock or unseeded randomness.
- Some listings are imperfect on purpose (`brand_as_published`, missing seats or dealership) so the pipeline's normalization and NULL handling stay visible.

# The schedule

- The market publishes at `MARKET_PUBLISH_HOUR` in Panama (UTC-5). `catch_up()` loads every missing day, oldest first, one run per day, dated at its publication time.
- On an empty database it builds `MARKET_HISTORY_DAYS` of history first (about five seconds for 120 days).
- After a failure it waits an hour before trying again. Inside the app the check runs every ten minutes when `RUN_SCHEDULER=true`.

# Adding a vehicle

Add a `Model` with invented names, keep the slug unique, and run `sh scripts/test-backend.sh -k Market`.
