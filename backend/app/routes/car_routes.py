import base64
import binascii
import datetime
from pathlib import Path
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies import require_admin, require_staff
from app.models.user import User
from app.schemas.car import CarCreate, CarImageUpload, CarRead, CarUpdate
from app.service.car_service import car_service

router = APIRouter(prefix="/cars", tags=["Cars"])

_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "cars"
_ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
_MAX_IMAGE_BYTES = 5 * 1024 * 1024


@router.post(
    "",
    response_model=CarRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new car to the fleet (staff/admin)",
)
def create_car(
    payload: CarCreate,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> CarRead:
    return car_service.create_car(db, payload)


@router.get("", response_model=list[CarRead], summary="List cars")
def list_cars(
    skip: int = Query(default=0, ge=0, description="How many rows to skip"),
    limit: int = Query(
        default=100, ge=1, le=100, description="Maximum rows to return"
    ),
    available_only: bool = Query(default=False),
    available_from: datetime.date | None = Query(default=None),
    available_to: datetime.date | None = Query(default=None),
    search: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
) -> list[CarRead]:
    if (available_from is None) != (available_to is None):
        raise HTTPException(422, "available_from and available_to must be provided together")
    if available_from and available_to and available_to < available_from:
        raise HTTPException(422, "available_to must be on or after available_from")
    return car_service.list_cars(
        db, skip, limit, available_only, available_from, available_to, search
    )


@router.get("/{car_id}", response_model=CarRead, summary="Get one car")
def get_car(car_id: int, db: Session = Depends(get_db)) -> CarRead:
    return car_service.get_car(db, car_id)


@router.put("/{car_id}", response_model=CarRead, summary="Update a car (staff/admin)")
def update_car(
    car_id: int,
    payload: CarUpdate,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> CarRead:
    return car_service.update_car(db, car_id, payload)


@router.post(
    "/{car_id}/image",
    response_model=CarRead,
    summary="Upload or replace a vehicle photo (admin only)",
)
def upload_car_image(
    car_id: int,
    payload: CarImageUpload,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> CarRead:
    car = car_service.get_car(db, car_id)
    ext = Path(payload.filename).suffix.lower()
    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            422,
            f"Unsupported image format. Allowed: {', '.join(sorted(_ALLOWED_EXTENSIONS))}",
        )
    raw_b64 = payload.data_base64.split(",", 1)[-1].strip()
    try:
        image_bytes = base64.b64decode(raw_b64, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, "Invalid base64 image data") from None
    if not image_bytes or len(image_bytes) > _MAX_IMAGE_BYTES:
        raise HTTPException(422, "Image must be between 1 byte and 5 MB")

    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"car_{car_id}_{secrets.token_hex(6)}{ext}"
    (_UPLOAD_DIR / stored_name).write_bytes(image_bytes)
    return car_service.update_car(
        db,
        car.id,
        CarUpdate(image_url=f"/uploads/cars/{stored_name}"),
    )


@router.delete(
    "/{car_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a car (staff/admin)",
)
def delete_car(
    car_id: int,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> None:
    car_service.delete_car(db, car_id)
