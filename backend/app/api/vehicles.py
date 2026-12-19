from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Vehicle
from app.repositories import catalog as repo
from app.schemas.vehicle import (
    BrandOut,
    CatalogOptions,
    PriceHistoryOut,
    VehicleOut,
    VehiclePage,
    VehicleQuery,
    VehicleTypeOut,
)
from app.services.catalog import to_price_point, to_vehicle_out

router = APIRouter(tags=["catalog"])
Db = Annotated[Session, Depends(get_db)]
VehicleId = Annotated[int, Path(gt=0, le=2_147_483_647)]


def vehicle_or_404(db: Session, vehicle_id: int) -> Vehicle:
    vehicle = repo.get_vehicle(db, vehicle_id)
    if vehicle is None:
        raise HTTPException(404, "Vehicle not found.")
    return vehicle


@router.get("/vehicles")
def list_vehicles(db: Db, query: Annotated[VehicleQuery, Query()]) -> VehiclePage:
    items = repo.list_vehicles(db, query, query.sort, query.limit, query.offset)
    return VehiclePage(
        items=[to_vehicle_out(v) for v in items],
        total=repo.count_vehicles(db, query),
        limit=query.limit,
        offset=query.offset,
    )


@router.get("/vehicles/options", summary="Values available for the catalog filters")
def catalog_options(db: Db) -> CatalogOptions:
    return CatalogOptions(
        brands=[name for name, _ in repo.brands_with_counts(db)],
        vehicle_types=vehicle_types(db),
        dealerships=repo.dealership_names(db),
        fuel_types=repo.fuel_types(db),
    )


@router.get("/vehicles/{vehicle_id}")
def get_vehicle(db: Db, vehicle_id: VehicleId) -> VehicleOut:
    return to_vehicle_out(vehicle_or_404(db, vehicle_id))


@router.get("/vehicles/{vehicle_id}/price-history")
def get_price_history(db: Db, vehicle_id: VehicleId) -> PriceHistoryOut:
    vehicle = vehicle_or_404(db, vehicle_id)
    return PriceHistoryOut(
        vehicle=to_vehicle_out(vehicle),
        points=[to_price_point(p) for p in repo.price_history(db, vehicle_id)],
    )


@router.get("/brands")
def brands(db: Db) -> list[BrandOut]:
    return [BrandOut(name=n, active_vehicles=c) for n, c in repo.brands_with_counts(db)]


@router.get("/vehicle-types")
def vehicle_types(db: Db) -> list[VehicleTypeOut]:
    return [
        VehicleTypeOut(code=code, name=name, active_vehicles=n)
        for code, name, n in repo.types_with_counts(db)
    ]
