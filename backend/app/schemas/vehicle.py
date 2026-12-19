from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.schemas.common import JsonDecimal, Schema, StrictRequest

Text = Annotated[str, Field(min_length=1, max_length=160)]


class VehicleFilters(StrictRequest):
    brand: Text | None = None
    model: Text | None = Field(default=None, description="Case-insensitive partial match")
    vehicle_type: Text | None = Field(default=None, description="Type code, e.g. `suv`")
    dealership: Text | None = None
    fuel_type: Text | None = None
    min_price: Annotated[Decimal, Field(ge=0)] | None = None
    max_price: Annotated[Decimal, Field(ge=0)] | None = None
    availability: Literal["immediate", "unspecified"] | None = None
    status: Literal["active", "inactive", "all"] = "active"

    @model_validator(mode="after")
    def check_price_range(self):
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price cannot be greater than max_price")
        return self


class VehicleQuery(VehicleFilters):
    sort: Literal["price_asc", "price_desc", "name"] = "price_asc"
    limit: int = Field(default=50, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class VehicleOut(Schema):
    vehicle_id: int
    brand: str
    model: str
    version: str | None
    vehicle_type: str | None = Field(description="Normalized type code")
    vehicle_type_name: str | None
    source_type_label: str | None = Field(description="Type exactly as the source labels it")
    price_usd: JsonDecimal
    fuel_type: str | None
    transmission: str | None
    passengers: int | None
    doors: int | None
    dealership: str | None
    image_url: str | None
    source_url: str
    availability: str | None
    first_seen_at: datetime
    extracted_at: datetime
    last_seen_at: datetime
    is_active: bool


class VehiclePage(Schema):
    items: list[VehicleOut]
    total: int
    limit: int
    offset: int


class BrandOut(Schema):
    name: str
    active_vehicles: int


class VehicleTypeOut(Schema):
    code: str
    name: str
    active_vehicles: int


class CatalogOptions(Schema):
    brands: list[str]
    vehicle_types: list[VehicleTypeOut]
    dealerships: list[str]
    fuel_types: list[str]


class PricePoint(Schema):
    observed_at: datetime
    price_usd: JsonDecimal
    previous_price_usd: JsonDecimal | None
    change_usd: JsonDecimal | None
    change_pct: JsonDecimal | None


class PriceHistoryOut(Schema):
    vehicle: VehicleOut
    points: list[PricePoint]


class PriceChangeOut(PricePoint):
    vehicle_id: int
    name: str
