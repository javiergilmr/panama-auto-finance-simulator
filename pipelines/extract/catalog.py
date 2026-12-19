"""Catalog extraction.

The source shuffles its results on every request, so walking the pages once silently misses
vehicles (39 of 49 in our tests). Completeness is therefore measured, not assumed:

1. the unfiltered listing gives the expected number of vehicles;
2. each vehicle-type filter is read separately, which also supplies the vehicle type;
3. any listing with several pages is walked again until every vehicle has been seen.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pipelines.extract.client import AccessDenied, PoliteClient, SourceError
from pipelines.extract.parser import (
    RawVehicle,
    SourceStructureError,
    parse_detail,
    parse_listing,
    parse_type_options,
)
from pipelines.validation.issues import Issue

logger = logging.getLogger(__name__)
MAX_PAGES = 100


@dataclass
class ExtractionResult:
    vehicles: list[RawVehicle]
    expected_count: int
    complete: bool
    issues: list[Issue] = field(default_factory=list)


def with_type(url: str, code: str) -> str:
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True)) | {"tipo-de-auto": code}
    return urlunsplit(parts._replace(query=urlencode(query)))


def _walk(client: PoliteClient, url: str, first_html: str | None = None) -> list[RawVehicle]:
    """All cards from one pass over a listing, duplicates included."""
    cards: list[RawVehicle] = []
    visited: set[str] = set()
    next_url: str | None = url
    while next_url:
        if next_url in visited or len(visited) >= MAX_PAGES:
            raise SourceStructureError(f"Pagination does not end: {next_url}")
        visited.add(next_url)
        html = first_html if first_html is not None else client.get(next_url)
        first_html = None
        page = parse_listing(html)
        cards += page.vehicles
        next_url = page.next_url
    return cards


def _collect(
    client: PoliteClient, url: str, max_passes: int, first_pass: list[RawVehicle] | None = None
) -> tuple[dict[str, RawVehicle], int]:
    """Distinct vehicles of a listing and how many it should have."""
    cards = first_pass if first_pass is not None else _walk(client, url)
    expected = len(cards)
    found = {c.slug: c for c in cards}
    passes = 1
    while len(found) < expected and passes < max_passes:
        cards = _walk(client, url)
        expected = len(cards)
        found |= {c.slug: c for c in cards}
        passes += 1
    logger.info(
        "listing_read",
        extra={"url": url, "expected": expected, "found": len(found), "passes": passes},
    )
    return found, expected


def extract_catalog(
    client: PoliteClient,
    source_url: str,
    max_passes: int,
    needs_detail: Callable[[RawVehicle], bool],
) -> ExtractionResult:
    issues: list[Issue] = []
    complete = True

    first_html = client.get(source_url)
    types = parse_type_options(first_html)
    overall = _walk(client, source_url, first_html)
    expected = len(overall)

    vehicles: dict[str, RawVehicle] = {}
    for code, label in types.items():
        try:
            found, type_expected = _collect(client, with_type(source_url, code), max_passes)
        except AccessDenied:
            raise
        except (SourceError, SourceStructureError) as exc:
            complete = False
            issues.append(Issue.error("type_listing_failed", str(exc), field="type", value=code))
            continue
        if len(found) < type_expected:
            complete = False
        for slug, vehicle in found.items():
            if slug in vehicles:
                message = f"Also published as {label}; kept {vehicles[slug].type_label}"
                issues.append(
                    Issue.warning("multiple_types", message, slug=slug, field="type", value=code)
                )
                continue
            vehicle.type_code, vehicle.type_label = code, label
            vehicles[slug] = vehicle

    untyped = {c.slug: c for c in overall if c.slug not in vehicles}
    if len(vehicles) + len(untyped) < expected:
        # Some vehicles have no type (or a type listing failed): finish with the full listing.
        everything, expected = _collect(client, source_url, max_passes, overall)
        untyped = {s: v for s, v in everything.items() if s not in vehicles}
    vehicles |= untyped

    if len(vehicles) < expected:
        complete = False
    if not complete:
        issues.append(
            Issue.error(
                "incomplete_extraction",
                f"The source reports {expected} vehicles; {len(vehicles)} were read. "
                "No vehicle will be deactivated.",
            )
        )

    for vehicle in vehicles.values():
        if needs_detail(vehicle):
            _add_detail(client, vehicle, issues)
    return ExtractionResult(list(vehicles.values()), expected, complete, issues)


def _add_detail(client: PoliteClient, vehicle: RawVehicle, issues: list[Issue]) -> None:
    """Details are optional: a failure is recorded but does not stop the run."""
    try:
        detail = parse_detail(client.get(vehicle.source_url))
    except AccessDenied:
        raise
    except (SourceError, SourceStructureError) as exc:
        issues.append(Issue.warning("detail_unavailable", str(exc), slug=vehicle.slug))
        return
    vehicle.transmission = detail["transmission"]
    vehicle.detail_fetched = True
    if detail["price"] != vehicle.price:
        issues.append(
            Issue.warning(
                "price_mismatch",
                f"Listing shows {vehicle.price}; vehicle page shows {detail['price']}. "
                "The listing price was used.",
                slug=vehicle.slug,
                field="price_usd",
                value=detail["price"],
            )
        )
