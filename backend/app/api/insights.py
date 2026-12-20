"""Insurance, analytics and pipeline status."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BeforeValidator

from app.api.vehicles import Db
from app.core.config import get_settings
from app.models import InsuranceRate
from app.repositories import catalog as repo
from app.schemas.analytics import AnalyticsOverview, EtlRunOut, EtlStatus, QualityErrorOut
from app.schemas.common import AmountIn, Term
from app.schemas.financing import Conditions, InsuranceRateOut
from app.schemas.vehicle import VehicleFilters
from app.services.analytics import build_overview
from app.services.financing import monthly_insurance
from app.services.refresh import refresh_state

router = APIRouter()


def _to_int(value: object) -> object:
    """``Literal`` does not coerce query strings, so convert digits first."""
    return int(value) if isinstance(value, str) and value.isdecimal() else value


class OverviewQuery(VehicleFilters, Conditions):
    term_months: Annotated[Term, BeforeValidator(_to_int)] = 60
    monthly_budget: AmountIn = Decimal(300)


def to_rate_out(rate: InsuranceRate) -> InsuranceRateOut:
    return InsuranceRateOut(
        vehicle_type=rate.vehicle_type.code,
        vehicle_type_name=rate.vehicle_type.name,
        annual_premium_usd=rate.annual_premium_usd,
        monthly_premium_usd=monthly_insurance(rate.annual_premium_usd),
        updated_at=rate.updated_at,
    )


@router.get("/insurance/rates", tags=["insurance"], summary="Estimated full-coverage premiums")
def insurance_rates(db: Db) -> list[InsuranceRateOut]:
    return [to_rate_out(r) for r in repo.insurance_rates(db)]


@router.get("/analytics/overview", tags=["analytics"])
def analytics_overview(db: Db, query: Annotated[OverviewQuery, Query()]) -> AnalyticsOverview:
    return build_overview(db, query, query, query.monthly_budget)


@router.get("/etl/status", tags=["etl"])
def etl_status(db: Db) -> EtlStatus:
    runs = repo.recent_runs(db)
    valid = repo.last_valid_run(db)
    updated_at = valid.finished_at if valid else None
    interval = timedelta(hours=get_settings().etl_interval_hours)
    state, cause = refresh_state(runs, updated_at, datetime.now(UTC), interval)
    finished = next((r for r in runs if r.status != "RUNNING"), None)
    errors = repo.quality_errors(db, finished.run_id) if finished else []
    return EtlStatus(
        catalog_updated_at=updated_at,
        refresh_state=state,
        failure_cause=cause,
        data_source=valid.data_source if valid else None,
        active_vehicles=repo.count_vehicles(db, VehicleFilters()),
        inactive_vehicles=repo.count_vehicles(db, VehicleFilters(status="inactive")),
        last_run=EtlRunOut.model_validate(runs[0]) if runs else None,
        recent_runs=[EtlRunOut.model_validate(r) for r in runs],
        quality_errors=[QualityErrorOut.model_validate(e) for e in errors],
    )
