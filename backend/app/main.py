from contextlib import asynccontextmanager
from pathlib import Path
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import app.models  # noqa: F401
from app.core.config import SERVICE_CITY, settings
from app.core.logging import get_logger, setup_logging
from app.database.base import Base
from app.database.connection import engine, ensure_database
from app.database.migrations import (
    ensure_car_columns,
    ensure_user_columns,
    remove_legacy_branch_and_user_license_schema,
)
from app.routes.auth_routes import router as auth_router
from app.routes.car_routes import router as car_router
from app.routes.dashboard_routes import router as dashboard_router
from app.routes.maintenance_routes import router as maintenance_router
from app.routes.payment_routes import router as payment_router
from app.routes.reservation_routes import router as reservation_router
from app.routes.user_routes import router as user_router

setup_logging()
log = get_logger("api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Create the database (MySQL only) and any missing tables (safe to run again).
    await ensure_database()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await remove_legacy_branch_and_user_license_schema()
    await ensure_car_columns()
    await ensure_user_columns()
    log.info("DriveEase API started. Service area: %s", SERVICE_CITY)
    try:
        yield
    finally:
        await engine.dispose()
        log.info("DriveEase API stopped")


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Transactional backend for the DriveEase Car Rental Management System "
        "(Tagum City, Davao del Norte). Supports vehicle fleet & maintenance, "
        "date-aware reservations, atomic check-out/return handover settlement, "
        "a full payment ledger, and static demo online payments (GCash / Credit Card)."
    ),
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log every request and every error response (not only raised HTTP errors)."""
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception(
            "Unhandled error on %s %s", request.method, request.url.path
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Something went wrong on the server. Please try again."},
        )
    elapsed_ms = (time.perf_counter() - started) * 1000
    client = request.client.host if request.client else "-"
    message = "%s %s -> %s (%.1f ms) client=%s"
    args = (request.method, request.url.path, response.status_code, elapsed_ms, client)
    if response.status_code >= 500:
        log.error(message, *args)
    elif response.status_code >= 400:
        log.warning(message, *args)
    else:
        log.info(message, *args)
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    log.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong on the server. Please try again."},
    )


app.include_router(car_router)
app.include_router(user_router)
app.include_router(reservation_router)
app.include_router(payment_router)
app.include_router(maintenance_router)
app.include_router(auth_router)
app.include_router(dashboard_router)

_UPLOADS_DIR = Path(__file__).resolve().parents[1] / "uploads"
_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(_UPLOADS_DIR)), name="uploads")

_STORAGE_DIR = Path(__file__).resolve().parents[1] / "storage"
_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/storage", StaticFiles(directory=str(_STORAGE_DIR)), name="storage")


@app.get("/", tags=["Health"], summary="Check that the API is running")
async def read_root() -> dict[str, str]:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "service_city": SERVICE_CITY,
        "docs": "Open http://127.0.0.1:8000/docs to try the endpoints",
    }
