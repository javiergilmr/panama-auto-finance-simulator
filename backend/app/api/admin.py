"""Protected operations. Every route needs the X-Admin-Api-Key header."""

import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Path
from sqlalchemy import select

from app.api.insights import to_rate_out
from app.api.vehicles import Db
from app.core.security import require_admin, write_rate_limit
from app.models import InsuranceRate, VehicleType
from app.schemas.financing import InsuranceRateOut, InsuranceRateUpdate
from pipelines.runner import PipelineBusy, is_running
from pipelines.schedule import catch_up

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    # The limiter runs first so a wrong key cannot be brute-forced.
    dependencies=[Depends(write_rate_limit), Depends(require_admin)],
)


def _run_in_background() -> None:
    try:
        catch_up(trigger="api")
    except PipelineBusy:
        logger.info("etl_skipped_already_running")


@router.post(
    "/etl/run", status_code=202, summary="Load any published day that is missing, in the background"
)
def trigger_etl(background: BackgroundTasks) -> dict[str, str]:
    if is_running():
        raise HTTPException(409, "A catalog refresh is already running.")
    background.add_task(_run_in_background)
    return {"status": "accepted"}


@router.put("/insurance/rates/{vehicle_type}")
def update_insurance_rate(
    db: Db, vehicle_type: Annotated[str, Path(max_length=30)], body: InsuranceRateUpdate
) -> InsuranceRateOut:
    rate = db.scalar(
        select(InsuranceRate)
        .join(InsuranceRate.vehicle_type)
        .where(VehicleType.code == vehicle_type)
    )
    if rate is None:
        raise HTTPException(404, "Vehicle type not found.")
    rate.annual_premium_usd = body.annual_premium_usd
    rate.updated_at = datetime.now(UTC)
    db.commit()
    return to_rate_out(rate)
