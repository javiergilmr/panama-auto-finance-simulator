import logging
import time
import uuid

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api import admin, financing, insights, vehicles
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.security import rate_limit
from app.services.financing import FinancingError

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("app")

DESCRIPTION = """
Independent simulator for comparing and financing new cars in Panama.

**Not affiliated with Banco General.** Rates, insurance premiums and results are estimates,
not quotes or credit offers.
"""

app = FastAPI(title="Panama Auto Finance Simulator API", version="1.0.0", description=DESCRIPTION)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = uuid.uuid4().hex
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled_error", extra={"request_id": request_id})
        response = JSONResponse(
            {"detail": "Internal server error.", "request_id": request_id}, status_code=500
        )
    response.headers["X-Request-ID"] = request_id
    if request.url.path != "/health":
        logger.info(
            "request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            },
        )
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(FinancingError)
async def financing_error(_: Request, exc: FinancingError) -> JSONResponse:
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.get("/health", tags=["health"])
def health(db: vehicles.Db) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


api = APIRouter(prefix="/api/v1", dependencies=[Depends(rate_limit)])
for module in (vehicles, financing, insights, admin):
    api.include_router(module.router)
app.include_router(api)
