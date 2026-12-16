import base64
import binascii
import datetime
from pathlib import Path
import secrets
import re
from urllib.parse import quote, unquote, urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.core.logging import get_logger
from app.dependencies import require_admin, require_staff
from app.models.car import Car
from app.models.user import User
from app.schemas.car import CarCreate, CarImageUpload, CarImageView, CarRead, CarUpdate
from app.service.car_service import car_service
from app.utils.availability import (
    active_units_by_car,
    car_available_units,
    effective_car_status,
    maintenance_units_by_car,
)

router = APIRouter(prefix="/cars", tags=["Cars"])
log = get_logger("cars")

_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "cars"
_STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage"
_ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
_MAX_IMAGE_BYTES = 5 * 1024 * 1024
_GALLERY_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
_VIEW_ORDER = (
    "front", "front_left", "front_right", "left_side", "right_side",
    "left", "right", "side", "rear", "back", "trunk", "interior",
    "dashboard", "engine",
)


def _car_image_gallery(image_url: str | None) -> list[CarImageView]:
    if not image_url:
        return []

    image_path = urlsplit(image_url).path
    storage_prefix = "/storage/"
    if not image_path.startswith(storage_prefix):
        return []

    relative_image = Path(unquote(image_path[len(storage_prefix):]))
    storage_root = _STORAGE_DIR.resolve()
    folder = (storage_root / relative_image.parent).resolve()
    try:
        folder.relative_to(storage_root)
    except ValueError:
        return []
    if not folder.is_dir():
        return []

    def label_and_order(path: Path) -> tuple[str, int]:
        stem = path.stem.casefold()
        folder_name = folder.name.casefold()
        if stem == folder_name or stem in {"main", "cover"}:
            return "Main", -1
        normalized_stem = stem.replace(" ", "_").replace("-", "_")
        view = next(
            (name for name in _VIEW_ORDER if normalized_stem.endswith(name)),
            None,
        )
        if view is None:
            return path.stem, len(_VIEW_ORDER)
        return view.replace("_", " ").title(), _VIEW_ORDER.index(view)

    images = [
        path
        for path in folder.iterdir()
        if path.is_file() and path.suffix.casefold() in _GALLERY_EXTENSIONS
    ]
    images.sort(key=lambda path: (label_and_order(path)[1], path.name.casefold()))

    gallery: list[CarImageView] = []
    for path in images:
        relative_path = path.relative_to(storage_root)
        url = "/storage/" + "/".join(quote(part) for part in relative_path.parts)
        label, _ = label_and_order(path)
        gallery.append(CarImageView(label=label, url=url))
    return gallery


def _car_read(car: Car, rented_units: int = 0, maintenance_units: int = 0) -> CarRead:
    response = CarRead.model_validate(car)
    response.rented_units = int(rented_units)
    response.available_units = car_available_units(car, rented_units, maintenance_units)
    response.status = effective_car_status(car, rented_units, maintenance_units)
    response.is_available = response.status == "available"
    response.image_gallery = _car_image_gallery(car.image_url)
    return response


async def _rented_map(db: AsyncSession) -> dict[int, int]:
    return await active_units_by_car(db)


async def _maintenance_map(db: AsyncSession) -> dict[int, int]:
    return await maintenance_units_by_car(db)


@router.post(
    "",
    response_model=CarRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new car to the fleet (staff/admin)",
)
async def create_car(
    payload: CarCreate,
    db: AsyncSession = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> CarRead:
    return _car_read(await car_service.create_car(db, payload))


@router.get("", response_model=list[CarRead], summary="List cars")
async def list_cars(
    skip: int = Query(default=0, ge=0, description="How many rows to skip"),
    limit: int = Query(
        default=100, ge=1, le=100, description="Maximum rows to return"
    ),
    available_only: bool = Query(default=False),
    available_from: datetime.date | None = Query(default=None),
    available_to: datetime.date | None = Query(default=None),
    search: str | None = Query(default=None, max_length=80),
    db: AsyncSession = Depends(get_db),
) -> list[CarRead]:
    if (available_from is None) != (available_to is None):
        raise HTTPException(422, "available_from and available_to must be provided together")
    if available_from and available_to and available_to < available_from:
        raise HTTPException(422, "available_to must be on or after available_from")
    cars = await car_service.list_cars(
        db, skip, limit, available_only, available_from, available_to, search
    )
    rented = await _rented_map(db)
    in_service = await _maintenance_map(db)
    return [
        _car_read(car, rented.get(car.id, 0), in_service.get(car.id, 0))
        for car in cars
    ]


@router.get("/{car_id}", response_model=CarRead, summary="Get one car")
async def get_car(car_id: int, db: AsyncSession = Depends(get_db)) -> CarRead:
    rented = await _rented_map(db)
    car = await car_service.get_car(db, car_id)
    in_service = await _maintenance_map(db)
    return _car_read(car, rented.get(car.id, 0), in_service.get(car.id, 0))


@router.put("/{car_id}", response_model=CarRead, summary="Update a car (staff/admin)")
async def update_car(
    car_id: int,
    payload: CarUpdate,
    db: AsyncSession = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> CarRead:
    car = await car_service.update_car(db, car_id, payload)
    rented = await _rented_map(db)
    in_service = await _maintenance_map(db)
    return _car_read(car, rented.get(car.id, 0), in_service.get(car.id, 0))


@router.post(
    "/{car_id}/images",
    response_model=CarRead,
    summary="Add a photo to a vehicle gallery (admin only)",
)
async def upload_car_gallery_image(
    car_id: int,
    payload: CarImageUpload,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> CarRead:
    car = await car_service.get_car(db, car_id)
    ext = Path(payload.filename).suffix.lower()
    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(422, "Unsupported image format. Use JPG, PNG or WebP.")
    raw_b64 = payload.data_base64.split(",", 1)[-1].strip()
    try:
        image_bytes = base64.b64decode(raw_b64, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, "Invalid base64 image data") from None
    if not image_bytes or len(image_bytes) > _MAX_IMAGE_BYTES:
        raise HTTPException(422, "Image must be between 1 byte and 5 MB")

    raw_category = payload.category or Path(payload.filename).stem
    category = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw_category.strip()).strip("_-").lower()
    if not category:
        category = "photo"
    category = category[:40]

    # Keep new uploads beside any existing seeded gallery. For cars without
    # a storage-backed main image, create a stable ID-based folder.
    storage_root = _STORAGE_DIR.resolve()
    car_folder = None
    current_path = urlsplit(car.image_url or "").path
    if current_path.startswith("/storage/"):
        current_relative = Path(unquote(current_path[len("/storage/"):]))
        candidate = (storage_root / current_relative.parent).resolve()
        try:
            candidate.relative_to(storage_root)
            if candidate.is_dir():
                car_folder = candidate
        except ValueError:
            car_folder = None
    if car_folder is None:
        car_folder = storage_root / f"CAR-{car.id}"
    car_folder.mkdir(parents=True, exist_ok=True)
    stored_name = f"{category}{ext}"
    destination = car_folder / stored_name
    destination.write_bytes(image_bytes)

    image_url = car.image_url
    if not image_url or not urlsplit(image_url).path.startswith("/storage/"):
        relative_folder = car_folder.relative_to(storage_root)
        image_url = "/storage/" + "/".join(quote(part) for part in (*relative_folder.parts, stored_name))
    elif category in {"main", "cover"}:
        relative_folder = car_folder.relative_to(storage_root)
        image_url = "/storage/" + "/".join(quote(part) for part in (*relative_folder.parts, stored_name))

    updated = await car_service.update_car(db, car.id, CarUpdate(image_url=image_url))
    rented = await _rented_map(db)
    in_service = await _maintenance_map(db)
    return _car_read(updated, rented.get(updated.id, 0), in_service.get(updated.id, 0))


@router.post(
    "/{car_id}/image",
    response_model=CarRead,
    summary="Upload or replace a vehicle photo (admin only)",
)
async def upload_car_image(
    car_id: int,
    payload: CarImageUpload,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> CarRead:
    car = await car_service.get_car(db, car_id)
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
    updated = await car_service.update_car(
        db,
        car.id,
        CarUpdate(image_url=f"/uploads/cars/{stored_name}"),
    )
    rented = await _rented_map(db)
    in_service = await _maintenance_map(db)
    return _car_read(updated, rented.get(updated.id, 0), in_service.get(updated.id, 0))


@router.delete(
    "/{car_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a car (staff/admin)",
)
async def delete_car(
    car_id: int,
    db: AsyncSession = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> None:
    await car_service.delete_car(db, car_id)
