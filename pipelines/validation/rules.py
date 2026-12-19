"""Record validation. Invalid records are rejected and logged, never repaired by guessing."""

from decimal import Decimal

from pipelines.transform.normalize import VehicleRecord, parse_count
from pipelines.validation.issues import Issue

MIN_PRICE = Decimal(3_000)
MAX_PRICE = Decimal(1_000_000)


def validate(record: VehicleRecord) -> list[Issue]:
    issues: list[Issue] = []

    def add(severity: str, rule: str, field: str, message: str, value: str | None = None) -> None:
        issues.append(Issue(severity, rule, message, record.slug, field, value))

    raw = record.raw
    for field in ("brand", "model"):
        if not getattr(record, field):
            add("ERROR", "missing_required", field, f"The {field} is not published")

    if not raw.price:
        add("ERROR", "missing_price", "price_usd", "The price is not published")
    elif record.price_usd is None:
        add("ERROR", "invalid_price", "price_usd", "The price is not a number", raw.price)
    elif not MIN_PRICE <= record.price_usd <= MAX_PRICE:
        add("ERROR", "price_out_of_range", "price_usd", "Implausible price", raw.price)

    for field, high in (("passengers", 60), ("doors", 10)):
        value = getattr(raw, field)
        if not value:
            add("WARNING", "missing_optional", field, f"{field} is not published")
        elif parse_count(value, high) is None:
            add("WARNING", "invalid_count", field, f"{field} is not a valid count", value)
    for field in ("fuel_type", "dealership"):
        if not getattr(record, field):
            add("WARNING", "missing_optional", field, f"{field} is not published")
    if not raw.type_code:
        add("WARNING", "missing_optional", "vehicle_type", "The vehicle type is not published")
    elif not record.type_code:
        add("WARNING", "unknown_type", "vehicle_type", "Type without mapping", raw.type_code)
    return issues


def find_lookalikes(records: list[VehicleRecord]) -> list[Issue]:
    """Same brand and model under different pages: reported, not merged (may be trims)."""
    seen: dict[tuple[str, str], str] = {}
    issues = []
    for record in records:
        key = (record.brand.casefold(), record.model.casefold())
        if key in seen:
            message = f"Same brand and model as '{seen[key]}'; both were kept"
            issues.append(
                Issue.warning(
                    "possible_duplicate",
                    message,
                    slug=record.slug,
                    field="model",
                    value=record.model,
                )
            )
        else:
            seen[key] = record.slug
    return issues
