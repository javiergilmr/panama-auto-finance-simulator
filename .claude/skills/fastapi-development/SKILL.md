---
name: fastapi-development
description: Conventions for adding or changing API endpoints in this repository.
---

# Adding an endpoint

1. Schema in `app/schemas`. Requests extend `StrictRequest` (unknown fields are refused) and every number has bounds.
2. Query in `app/repositories/catalog.py`.
3. Rule in `app/services`.
4. Router in `app/api`, with a return type, so OpenAPI documents it.
5. Tests in `backend/tests/test_api.py`: success, invalid input, not found.

Money leaves the API as a JSON number through `JsonDecimal`. Impossible loans raise `FinancingError`, which becomes a 422.
`Literal` integers do not accept query strings; see `_to_int` in `insights.py`.

Run `sh scripts/test-backend.sh`. API docs: http://localhost:8080/docs
