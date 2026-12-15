"""API endpoints for vehicle maintenance logs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies import require_admin, require_staff
from app.models.user import User
from app.schemas.maintenance import MaintenanceCreate, MaintenanceRead, MaintenanceUpdate
from app.service.maintenance_service import maintenance_service

router = APIRouter(prefix="/maintenance", tags=["Maintenance"])


@router.get("", response_model=list[MaintenanceRead])
def list_maintenance(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    car_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> list[MaintenanceRead]:
    return maintenance_service.list_records(db, skip, limit, car_id)


@router.post("", response_model=MaintenanceRead, status_code=status.HTTP_201_CREATED)
def create_maintenance(
    payload: MaintenanceCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> MaintenanceRead:
    return maintenance_service.create_record(db, payload)


@router.put("/{record_id}", response_model=MaintenanceRead)
def update_maintenance(
    record_id: int,
    payload: MaintenanceUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> MaintenanceRead:
    return maintenance_service.update_record(db, record_id, payload)
