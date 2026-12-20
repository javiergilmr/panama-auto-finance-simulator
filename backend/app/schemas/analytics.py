from datetime import datetime
from typing import Literal

from app.schemas.common import JsonDecimal, Schema
from app.schemas.vehicle import PriceChangeOut

RefreshState = Literal["pending", "ok", "partial", "failed", "stale"]
FailureCause = Literal["unreachable", "denied", "layout", "other"]


class Kpis(Schema):
    vehicles: int
    brands: int
    average_price: JsonDecimal | None
    median_price: JsonDecimal | None
    min_price: JsonDecimal | None
    max_price: JsonDecimal | None
    within_budget: int
    new_vehicles: int
    price_changes: int


class BrandPrice(Schema):
    brand: str
    average_price: JsonDecimal
    vehicles: int


class PriceBucket(Schema):
    lower: JsonDecimal
    upper: JsonDecimal
    vehicles: int


class TypeCount(Schema):
    vehicle_type: str | None
    name: str | None
    vehicles: int


class VehiclePayment(Schema):
    vehicle_id: int
    name: str
    monthly_payment: JsonDecimal
    within_budget: bool


class AnalyticsOverview(Schema):
    recent_days: int
    kpis: Kpis
    average_price_by_brand: list[BrandPrice]
    price_distribution: list[PriceBucket]
    vehicles_by_type: list[TypeCount]
    monthly_payments: list[VehiclePayment]
    recent_price_changes: list[PriceChangeOut]


class EtlRunOut(Schema):
    run_id: int
    status: Literal["RUNNING", "SUCCESS", "PARTIAL", "FAILED"]
    trigger: str
    data_source: str
    started_at: datetime
    finished_at: datetime | None
    expected_count: int | None
    extracted_count: int
    loaded_count: int
    rejected_count: int
    new_count: int
    price_change_count: int
    deactivated_count: int
    request_count: int
    message: str | None


class QualityErrorOut(Schema):
    source_slug: str | None
    rule: str
    severity: str
    field: str | None
    raw_value: str | None
    message: str


class EtlStatus(Schema):
    catalog_updated_at: datetime | None
    refresh_state: RefreshState
    failure_cause: FailureCause | None
    data_source: Literal["bgeneral", "synthetic"] | None
    active_vehicles: int
    inactive_vehicles: int
    last_run: EtlRunOut | None
    recent_runs: list[EtlRunOut]
    quality_errors: list[QualityErrorOut]
