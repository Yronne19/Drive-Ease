from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies import get_current_user, require_staff
from app.models.user import User
from app.schemas.user import AdminUserCreate, UserRead, UserUpdate
from app.service.user_service import user_service

router = APIRouter(prefix="/users", tags=["Customers"])


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer or team account (staff/admin)",
)
def create_user(
    payload: AdminUserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
) -> UserRead:
    if payload.role != "customer" and current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only administrators can create staff or admin accounts",
        )
    return user_service.create_user(db, payload)


@router.get("", response_model=list[UserRead], summary="List users")
def list_users(
    skip: int = Query(default=0, ge=0, description="How many rows to skip"),
    limit: int = Query(
        default=100, ge=1, le=100, description="Maximum rows to return"
    ),
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> list[UserRead]:
    return user_service.list_users(db, skip, limit)


@router.get("/{user_id}", response_model=UserRead, summary="Get one user")
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    if current_user.role not in {"admin", "staff"} and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="You cannot access this customer")
    return user_service.get_user(db, user_id)


@router.put("/{user_id}", response_model=UserRead, summary="Update a user")
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    if current_user.role not in {"admin", "staff"} and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="You cannot update this customer")
    if (payload.role is not None or payload.is_active is not None) and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only administrators can change roles or account status")
    if current_user.id == user_id:
        if payload.is_active is False:
            raise HTTPException(status_code=409, detail="You cannot deactivate your own account")
        if payload.role is not None and payload.role != current_user.role:
            raise HTTPException(status_code=409, detail="You cannot change your own role")
    return user_service.update_user(db, user_id, payload)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a user",
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
) -> None:
    if current_user.id == user_id:
        raise HTTPException(status_code=409, detail="You cannot deactivate your own account")
    user_service.delete_user(db, user_id)
