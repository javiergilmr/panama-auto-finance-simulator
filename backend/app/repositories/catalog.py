"""Read queries over the catalog, history, insurance and ETL tables."""

from datetime import datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, contains_eager

from app.models import (
    Brand,
    Dealership,
    EtlDataQualityError,
    EtlExecutionLog,
    InsuranceRate,
    Vehicle,
    VehiclePriceHistory,
    VehicleType,
)
from app.schemas.vehicle import VehicleFilters

# PARTIAL runs refresh prices too, so they count as valid catalog updates.
VALID_STATUSES = ("SUCCESS", "PARTIAL")

_ORDER = {
    "price_asc": (Vehicle.price_usd.asc(),),
    "price_desc": (Vehicle.price_usd.desc(),),
    "name": (Brand.name, Vehicle.model),
}


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _apply_filters(stmt: Select, f: VehicleFilters) -> Select:
    stmt = stmt.join(Vehicle.brand).outerjoin(Vehicle.vehicle_type).outerjoin(Vehicle.dealership)
    if f.status != "all":
        stmt = stmt.where(Vehicle.is_active == (f.status == "active"))
    if f.brand:
        stmt = stmt.where(Brand.name == f.brand)
    if f.model:
        name = Brand.name + " " + Vehicle.model
        stmt = stmt.where(name.ilike(f"%{_escape_like(f.model)}%", escape="\\"))
    if f.vehicle_type:
        stmt = stmt.where(VehicleType.code == f.vehicle_type)
    if f.dealership:
        stmt = stmt.where(Dealership.name == f.dealership)
    if f.fuel_type:
        stmt = stmt.where(Vehicle.fuel_type == f.fuel_type)
    if f.min_price is not None:
        stmt = stmt.where(Vehicle.price_usd >= f.min_price)
    if f.max_price is not None:
        stmt = stmt.where(Vehicle.price_usd <= f.max_price)
    if f.availability == "immediate":
        stmt = stmt.where(Vehicle.availability.is_not(None))
    elif f.availability == "unspecified":
        stmt = stmt.where(Vehicle.availability.is_(None))
    return stmt


def list_vehicles(
    db: Session,
    filters: VehicleFilters,
    sort: str = "price_asc",
    limit: int | None = None,
    offset: int = 0,
    ids: list[int] | None = None,
) -> list[Vehicle]:
    stmt = _apply_filters(select(Vehicle), filters).options(
        contains_eager(Vehicle.brand),
        contains_eager(Vehicle.vehicle_type),
        contains_eager(Vehicle.dealership),
    )
    if ids is not None:
        stmt = stmt.where(Vehicle.vehicle_id.in_(ids))
    stmt = stmt.order_by(*_ORDER[sort], Vehicle.vehicle_id).offset(offset).limit(limit)
    return list(db.scalars(stmt))


def count_vehicles(db: Session, filters: VehicleFilters) -> int:
    return db.scalar(_apply_filters(select(func.count(Vehicle.vehicle_id)), filters)) or 0


def get_vehicle(db: Session, vehicle_id: int) -> Vehicle | None:
    return db.get(Vehicle, vehicle_id)


def brands_with_counts(db: Session) -> list[tuple[str, int]]:
    stmt = (
        select(Brand.name, func.count())
        .join(Vehicle, Vehicle.brand_id == Brand.brand_id)
        .where(Vehicle.is_active)
        .group_by(Brand.name)
        .order_by(Brand.name)
    )
    return [tuple(row) for row in db.execute(stmt)]


def types_with_counts(db: Session) -> list[tuple[str, str, int]]:
    stmt = (
        select(VehicleType.code, VehicleType.name, func.count(Vehicle.vehicle_id))
        .outerjoin(
            Vehicle,
            (Vehicle.vehicle_type_id == VehicleType.vehicle_type_id) & Vehicle.is_active,
        )
        .group_by(VehicleType.vehicle_type_id)
        .order_by(VehicleType.name)
    )
    return [tuple(row) for row in db.execute(stmt)]


def dealership_names(db: Session) -> list[str]:
    stmt = (
        select(Dealership.name)
        .join(Vehicle, Vehicle.dealership_id == Dealership.dealership_id)
        .where(Vehicle.is_active)
        .distinct()
        .order_by(Dealership.name)
    )
    return list(db.scalars(stmt))


def fuel_types(db: Session) -> list[str]:
    stmt = (
        select(Vehicle.fuel_type)
        .where(Vehicle.is_active, Vehicle.fuel_type.is_not(None))
        .distinct()
        .order_by(Vehicle.fuel_type)
    )
    return list(db.scalars(stmt))


def price_history(db: Session, vehicle_id: int) -> list[VehiclePriceHistory]:
    stmt = (
        select(VehiclePriceHistory)
        .where(VehiclePriceHistory.vehicle_id == vehicle_id)
        .order_by(VehiclePriceHistory.observed_at)
    )
    return list(db.scalars(stmt))


def price_changes_since(
    db: Session, since: datetime, vehicle_ids: list[int]
) -> list[VehiclePriceHistory]:
    stmt = (
        select(VehiclePriceHistory)
        .where(
            VehiclePriceHistory.previous_price_usd.is_not(None),
            VehiclePriceHistory.observed_at >= since,
            VehiclePriceHistory.vehicle_id.in_(vehicle_ids),
        )
        .order_by(VehiclePriceHistory.observed_at.desc())
    )
    return list(db.scalars(stmt))


def insurance_rates(db: Session) -> list[InsuranceRate]:
    return list(db.scalars(select(InsuranceRate).order_by(InsuranceRate.annual_premium_usd)))


def recent_runs(db: Session, limit: int = 10) -> list[EtlExecutionLog]:
    stmt = select(EtlExecutionLog).order_by(EtlExecutionLog.run_id.desc()).limit(limit)
    return list(db.scalars(stmt))


def last_valid_run(db: Session) -> EtlExecutionLog | None:
    stmt = (
        select(EtlExecutionLog)
        .where(EtlExecutionLog.status.in_(VALID_STATUSES))
        .order_by(EtlExecutionLog.run_id.desc())
        .limit(1)
    )
    return db.scalar(stmt)


def first_valid_run_id(db: Session) -> int | None:
    stmt = select(func.min(EtlExecutionLog.run_id)).where(
        EtlExecutionLog.status.in_(VALID_STATUSES)
    )
    return db.scalar(stmt)


def vehicles_first_seen_after_run(
    db: Session, run_id: int, since: datetime, vehicle_ids: list[int]
) -> int:
    """Vehicles whose initial price row was written by a later run than ``run_id``."""
    stmt = select(func.count()).where(
        VehiclePriceHistory.previous_price_usd.is_(None),
        VehiclePriceHistory.run_id > run_id,
        VehiclePriceHistory.observed_at >= since,
        VehiclePriceHistory.vehicle_id.in_(vehicle_ids),
    )
    return db.scalar(stmt) or 0


def quality_errors(db: Session, run_id: int) -> list[EtlDataQualityError]:
    stmt = (
        select(EtlDataQualityError)
        .where(EtlDataQualityError.run_id == run_id)
        .order_by(EtlDataQualityError.severity, EtlDataQualityError.error_id)
    )
    return list(db.scalars(stmt))
