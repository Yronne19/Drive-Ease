import base64
import binascii
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.database.connection import get_db
from app.dependencies import get_current_user, require_admin, require_staff
from app.models.user import User
from app.schemas.user import (
    AdminUserCreate,
    PasswordResetRequest,
    ProfilePictureUpload,
    UserRead,
    UserUpdate,
)
from app.service.user_service import user_service

router = APIRouter(prefix="/users", tags=["Customers"])
log = get_logger("users")

_PROFILE_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "profile-pictures"
_PROFILE_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
_MAX_PROFILE_IMAGE_BYTES = 5 * 1024 * 1024


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer or team account (staff/admin)",
)
async def create_user(
    payload: AdminUserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
) -> UserRead:
    if payload.role != "customer" and current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only administrators can create staff or admin accounts",
        )
    return await user_service.create_user(db, payload)


@router.get("", response_model=list[UserRead], summary="List users")
async def list_users(
    skip: int = Query(default=0, ge=0, description="How many rows to skip"),
    limit: int = Query(
        default=200, ge=1, le=500, description="Maximum rows to return"
    ),
    search: str | None = Query(default=None, max_length=100),
    role: str | None = Query(default=None, pattern="^(customer|staff|admin)$"),
    status_filter: str | None = Query(
        default=None, alias="status", pattern="^(active|inactive|suspended)$"
    ),
    db: AsyncSession = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> list[UserRead]:
    return await user_service.list_users(
        db, skip, limit, search=search, role=role, status_filter=status_filter
    )


@router.post(
    "/me/profile-picture",
    response_model=UserRead,
    summary="Upload the signed-in user's profile picture",
)
async def upload_profile_picture(
    payload: ProfilePictureUpload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    extension = Path(payload.filename).suffix.lower()
    if extension not in _PROFILE_IMAGE_EXTENSIONS:
        raise HTTPException(422, "Choose a PNG, JPG, or WEBP image.")

    raw_base64 = payload.data_base64.split(",", 1)[-1].strip()
    try:
        image_bytes = base64.b64decode(raw_base64, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, "The selected image could not be read.") from None
    if not image_bytes or len(image_bytes) > _MAX_PROFILE_IMAGE_BYTES:
        raise HTTPException(413, "Profile pictures must be 5 MB or smaller.")

    valid_image = (
        extension == ".png" and image_bytes.startswith(bytes.fromhex("89504e470d0a1a0a"))
    ) or (
        extension in {".jpg", ".jpeg"} and image_bytes.startswith(bytes.fromhex("ffd8ff"))
    ) or (
        extension == ".webp"
        and image_bytes[:4] == b"RIFF"
        and image_bytes[8:12] == b"WEBP"
    )
    if not valid_image:
        raise HTTPException(422, "The file content does not match its image type.")

    _PROFILE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"user_{current_user.id}_{secrets.token_hex(8)}{extension}"
    stored_path = _PROFILE_UPLOAD_DIR / stored_name
    stored_path.write_bytes(image_bytes)
    old_url = current_user.profile_picture_url
    current_user.profile_picture_url = f"/uploads/profile-pictures/{stored_name}"
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        stored_path.unlink(missing_ok=True)
        log.exception("Failed to save profile picture for user %s", current_user.id)
        raise HTTPException(500, "The profile picture could not be saved.") from None
    await db.refresh(current_user)

    if old_url and old_url.startswith("/uploads/profile-pictures/"):
        old_name = Path(old_url).name
        old_path = _PROFILE_UPLOAD_DIR / old_name
        if old_name and old_path.parent.resolve() == _PROFILE_UPLOAD_DIR.resolve():
            old_path.unlink(missing_ok=True)
    return current_user


@router.post(
    "/{user_id}/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Reset a customer password (staff/admin)",
)
async def reset_password(
    user_id: int,
    payload: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
) -> None:
    target = await user_service.get_user(db, user_id)
    if current_user.role != "admin" and target.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Staff can only reset customer passwords",
        )
    await user_service.reset_password(db, user_id, payload.new_password)


@router.get("/{user_id}", response_model=UserRead, summary="Get one user")
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    if current_user.role not in {"admin", "staff"} and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="You cannot access this customer")
    return await user_service.get_user(db, user_id)


@router.put("/{user_id}", response_model=UserRead, summary="Update a user")
async def update_user(
    user_id: int,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    if current_user.role not in {"admin", "staff"} and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="You cannot update this customer")
    target = await user_service.get_user(db, user_id)
    if current_user.role != "admin":
        if (
            payload.role is not None
            or payload.is_active is not None
            or payload.status is not None
        ):
            raise HTTPException(
                status_code=403,
                detail="Only administrators can change roles or account status",
            )
        if current_user.id != user_id and target.role != "customer":
            raise HTTPException(
                status_code=403, detail="Staff can only update customer accounts"
            )
    if current_user.id == user_id:
        if payload.is_active is False or (
            payload.status is not None and payload.status != "active"
        ):
            raise HTTPException(
                status_code=409,
                detail="You cannot deactivate or suspend your own account",
            )
        if payload.role is not None and payload.role != current_user.role:
            raise HTTPException(status_code=409, detail="You cannot change your own role")
    return await user_service.update_user(db, user_id, payload, actor=current_user)


@router.delete(
    "/{user_id}",
    summary="Delete a user account (admin only)",
)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> dict[str, str]:
    message = await user_service.delete_user(db, user_id, current_user)
    return {"message": message}
