from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from statistics import median

from sqlalchemy.orm import Session

from app.repositories import catalog as repo
from app.schemas.analytics import (
    AnalyticsOverview,
    BrandPrice,
    Kpis,
    PriceBucket,
    TypeCount,
    VehiclePayment,
)
from app.schemas.financing import Conditions
from app.schemas.vehicle import PriceChangeOut, VehicleFilters
from app.services.catalog import to_price_point
from app.services.comparison import compare_vehicles
from app.services.financing import money

RECENT_DAYS = 30
MAX_BUCKETS = 12
_BUCKET_WIDTHS = (1_000, 2_000, 2_500, 5_000, 10_000, 20_000, 50_000, 100_000)


def price_buckets(prices: list[Decimal]) -> list[PriceBucket]:
    """Histogram with round bin edges; bins are [lower, upper)."""
    if not prices:
        return []
    low, high = min(prices), max(prices)
    for width in _BUCKET_WIDTHS:
        start = int(low // width) * width
        count = int((high - start) // width) + 1
        if count <= MAX_BUCKETS:
            break
    totals = [0] * count
    for price in prices:
        totals[int((price - start) // width)] += 1
    return [
        PriceBucket(
            lower=Decimal(start + i * width), upper=Decimal(start + (i + 1) * width), vehicles=n
        )
        for i, n in enumerate(totals)
    ]


def build_overview(
    db: Session, filters: VehicleFilters, conditions: Conditions, budget: Decimal
) -> AnalyticsOverview:
    vehicles = repo.list_vehicles(db, filters)
    names = {v.vehicle_id: f"{v.brand.name} {v.model}" for v in vehicles}
    prices = [v.price_usd for v in vehicles]
    rows = compare_vehicles(vehicles, conditions, [], budget)

    since = datetime.now(UTC) - timedelta(days=RECENT_DAYS)
    changes = repo.price_changes_since(db, since, list(names))
    # Vehicles loaded by the very first run are the baseline, not "new" ones.
    baseline = repo.first_valid_run_id(db)
    new = (
        0
        if baseline is None
        else repo.vehicles_first_seen_after_run(db, baseline, since, list(names))
    )

    by_brand: dict[str, list[Decimal]] = defaultdict(list)
    by_type: dict[tuple[str | None, str | None], int] = defaultdict(int)
    for v in vehicles:
        by_brand[v.brand.name].append(v.price_usd)
        kind = v.vehicle_type
        by_type[(kind.code, kind.name) if kind else (None, None)] += 1

    return AnalyticsOverview(
        recent_days=RECENT_DAYS,
        kpis=Kpis(
            vehicles=len(vehicles),
            brands=len(by_brand),
            average_price=money(sum(prices) / len(prices)) if prices else None,
            median_price=money(median(prices)) if prices else None,
            min_price=min(prices, default=None),
            max_price=max(prices, default=None),
            within_budget=sum(bool(r.within_budget) for r in rows),
            new_vehicles=new,
            price_changes=len({c.vehicle_id for c in changes}),
        ),
        average_price_by_brand=sorted(
            (
                BrandPrice(brand=b, average_price=money(sum(p) / len(p)), vehicles=len(p))
                for b, p in by_brand.items()
            ),
            key=lambda b: b.average_price,
        ),
        price_distribution=price_buckets(prices),
        vehicles_by_type=sorted(
            (
                TypeCount(vehicle_type=code, name=name, vehicles=n)
                for (code, name), n in by_type.items()
            ),
            key=lambda t: -t.vehicles,
        ),
        monthly_payments=sorted(
            (
                VehiclePayment(
                    vehicle_id=r.vehicle.vehicle_id,
                    name=names[r.vehicle.vehicle_id],
                    monthly_payment=r.loan.monthly_payment,
                    within_budget=bool(r.within_budget),
                )
                for r in rows
            ),
            key=lambda p: p.monthly_payment,
        ),
        recent_price_changes=[
            PriceChangeOut(
                **to_price_point(c).model_dump(), vehicle_id=c.vehicle_id, name=names[c.vehicle_id]
            )
            for c in changes
        ],
    )
