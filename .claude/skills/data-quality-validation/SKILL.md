---
name: data-quality-validation
description: Rules that decide whether a vehicle record is loaded, flagged or rejected. Use when editing pipelines/validation or pipelines/transform.
---

# Data quality rules

| Situation | Severity | Effect |
|---|---|---|
| Missing brand, model or price; price not numeric or outside 3,000 to 1,000,000 | ERROR | Record rejected. An existing vehicle keeps its last valid data and stays active |
| More than half of the records rejected | run fails | Nothing is loaded |
| Missing seats, doors, fuel, dealership or type | WARNING | Loaded with NULL |
| Price moved more than 30% | WARNING | Loaded and flagged |
| Same brand and model twice | WARNING | Both kept; they may be trims |
| Fewer than half the active vehicles | ERROR | Run is PARTIAL; nothing is deactivated |
| Empty catalog | run fails | The last catalog is kept |

To add a rule: return an `Issue` from `validate`, choose ERROR only if the record must not be loaded, and add a test in `test_transform.py`.
New brand spellings go in `BRAND_ALIASES`.
