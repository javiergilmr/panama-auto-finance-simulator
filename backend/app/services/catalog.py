from app.models import Vehicle, VehiclePriceHistory
from app.schemas.vehicle import PricePoint, VehicleOut
from app.services.financing import money


def to_vehicle_out(v: Vehicle) -> VehicleOut:
    return VehicleOut(
        vehicle_id=v.vehicle_id,
        brand=v.brand.name,
        model=v.model,
        version=v.version,
        vehicle_type=v.vehicle_type.code if v.vehicle_type else None,
        vehicle_type_name=v.vehicle_type.name if v.vehicle_type else None,
        source_type_label=v.source_type_label,
        price_usd=v.price_usd,
        fuel_type=v.fuel_type,
        transmission=v.transmission,
        passengers=v.passengers,
        doors=v.doors,
        dealership=v.dealership.name if v.dealership else None,
        image_url=v.image_url,
        source_url=v.source_url,
        availability=v.availability,
        first_seen_at=v.first_seen_at,
        extracted_at=v.extracted_at,
        last_seen_at=v.last_seen_at,
        is_active=v.is_active,
    )


def to_price_point(row: VehiclePriceHistory) -> PricePoint:
    previous = row.previous_price_usd
    change = None if previous is None else row.price_usd - previous
    return PricePoint(
        observed_at=row.observed_at,
        price_usd=row.price_usd,
        previous_price_usd=previous,
        change_usd=change,
        change_pct=None if change is None else money(change / previous * 100),
    )
