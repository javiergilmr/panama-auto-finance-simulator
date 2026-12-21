import logging
import threading
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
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
Loan simulator for new cars in Panama, running on a **fictional catalog**: every brand,
model, dealership and price is invented. Rates, insurance premiums and results are estimates,
not quotes or credit offers.
"""

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}
# Swagger UI loads its scripts from a CDN, so the strict policy covers the app only.
CSP = (
    "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)
DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")


@asynccontextmanager
async def lifespan(_: FastAPI):
    stop = threading.Event()
    if settings.run_scheduler:
        from pipelines.schedule import run_forever

        threading.Thread(target=run_forever, args=(stop,), name="scheduler", daemon=True).start()
    yield
    stop.set()


app = FastAPI(
    title="Panama Auto Finance Simulator API",
    version="2.0.0",
    description=DESCRIPTION,
    lifespan=lifespan,
)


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
    path = request.url.path
    response.headers["X-Request-ID"] = request_id
    response.headers.update(SECURITY_HEADERS)
    if not path.startswith(DOCS_PATHS):
        response.headers["Content-Security-Policy"] = CSP
    if path.startswith("/assets/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    if path != "/health":
        logger.info(
            "request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": path,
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


def serve_frontend(target: FastAPI, root: Path) -> None:
    """Serves the built React app; unknown paths get index.html so client routes work."""
    root = root.resolve()
    target.mount("/assets", StaticFiles(directory=root / "assets"), name="assets")

    @target.get("/{path:path}", include_in_schema=False)
    def frontend(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(404, "Not found.")
        file = (root / path).resolve()
        if path and file.is_file() and root in file.parents:
            return FileResponse(file)
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})


if settings.static_dir:
    serve_frontend(app, Path(settings.static_dir))
