from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import app.models  # noqa: F401
from app.core.config import settings
from app.database.base import Base
from app.database.connection import engine
from app.database.schema_sync import ensure_schema
from app.routes.auth_routes import router as auth_router
from app.routes.car_routes import router as car_router
from app.routes.dashboard_routes import router as dashboard_router
from app.routes.maintenance_routes import router as maintenance_router
from app.routes.payment_routes import router as payment_router
from app.routes.reservation_routes import router as reservation_router
from app.routes.user_routes import router as user_router

Base.metadata.create_all(bind=engine)
ensure_schema(engine)

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Transactional backend for the DriveEase Car Rental Management System (Philippines). "
        "Supports vehicle fleet & maintenance, date-aware reservations, atomic check-out/return "
        "handover settlement, and a full payment ledger."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
def read_root() -> dict[str, str]:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "docs": "Open http://127.0.0.1:8001/docs to try the endpoints",
    }
