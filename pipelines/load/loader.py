"""Idempotent load into PostgreSQL. Runs inside the caller's transaction."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.models import Brand, Dealership, Vehicle, VehiclePriceHistory, VehicleType
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from pipelines.transform.normalize import VehicleRecord
from pipelines.validation.issues import Issue

LARGE_CHANGE = Decimal("0.30")


@dataclass
class LoadStats:
    loaded: int = 0
    new: int = 0
    price_changes: int = 0
    deactivated: int = 0


def _pairs(db: Session, stmt) -> dict:
    return dict(db.execute(stmt).all())


def _upsert_names(
    db: Session, model: type[Brand] | type[Dealership], names: set[str]
) -> dict[str, int]:
    if names:
        rows = [{"name": n} for n in sorted(names)]
        db.execute(insert(model).values(rows).on_conflict_do_nothing())
    key = next(iter(model.__table__.primary_key.columns))
    return _pairs(db, select(model.name, key).where(model.name.in_(names)))


def load_vehicles(
    db: Session, records: list[VehicleRecord], run_id: int, now: datetime
) -> tuple[LoadStats, list[Issue]]:
    stats, issues = LoadStats(), []
    brands = _upsert_names(db, Brand, {r.brand for r in records})
    dealers = _upsert_names(db, Dealership, {r.dealership for r in records if r.dealership})
    types = _pairs(db, select(VehicleType.code, VehicleType.vehicle_type_id))
    old_prices = _pairs(
        db,
        select(Vehicle.source_slug, Vehicle.price_usd).where(
            Vehicle.source_slug.in_([r.slug for r in records])
        ),
    )

    for r in records:
        values = {
            "source_slug": r.slug,
            "source_url": r.source_url,
            "brand_id": brands[r.brand],
            "vehicle_type_id": types.get(r.type_code),
            "dealership_id": dealers.get(r.dealership),
            "model": r.model,
            "source_type_label": r.type_label,
            "price_usd": r.price_usd,
            "fuel_type": r.fuel_type,
            "passengers": r.passengers,
            "doors": r.doors,
            "image_url": r.image_url,
            "availability": r.availability,
            "extracted_at": now,
            "last_seen_at": now,
            "is_active": True,
        }
        if r.detail_fetched:  # otherwise keep the transmission we already have
            values |= {"transmission": r.transmission, "detail_extracted_at": now}
        stmt = insert(Vehicle).values(**values, first_seen_at=now)
        vehicle_id = db.scalar(
            stmt.on_conflict_do_update(
                index_elements=[Vehicle.source_slug],
                set_={k: stmt.excluded[k] for k in values if k != "source_slug"},
            ).returning(Vehicle.vehicle_id)
        )
        stats.loaded += 1

        previous = old_prices.get(r.slug)
        if previous == r.price_usd:
            continue
        db.add(
            VehiclePriceHistory(
                vehicle_id=vehicle_id,
                run_id=run_id,
                price_usd=r.price_usd,
                previous_price_usd=previous,
                observed_at=now,
            )
        )
        if previous is None:
            stats.new += 1
            continue
        stats.price_changes += 1
        if abs(r.price_usd - previous) / previous > LARGE_CHANGE:
            issues.append(
                Issue.warning(
                    "large_price_change",
                    f"The price moved from {previous} to {r.price_usd}",
                    slug=r.slug,
                    field="price_usd",
                    value=str(r.price_usd),
                )
            )
    db.flush()
    return stats, issues


def active_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Vehicle).where(Vehicle.is_active)) or 0


def mark_seen(db: Session, slugs: list[str], now: datetime) -> None:
    """Vehicles still published but with invalid data keep their last valid values."""
    db.execute(update(Vehicle).where(Vehicle.source_slug.in_(slugs)).values(last_seen_at=now))


def deactivate_missing(db: Session, seen_slugs: list[str]) -> int:
    result = db.execute(
        update(Vehicle)
        .where(Vehicle.is_active, Vehicle.source_slug.not_in(seen_slugs))
        .values(is_active=False)
    )
    return result.rowcount
