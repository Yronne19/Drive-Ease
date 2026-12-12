# APIRouter groups related endpoints; Depends injects the database session;
# Query describes query-string parameters; status gives readable status codes.
from fastapi import APIRouter, Depends, Query, status
# Session is only used for the type hints of the "db" parameter.
from sqlalchemy.orm import Session

# get_db is the dependency that opens and closes a session per request.
from app.database.connection import get_db
from app.dependencies import get_current_user, require_staff
from app.models.user import User
# The schemas define what goes in and what comes out.
from app.schemas.user import UserCreate, UserRead, UserUpdate
# The service contains the actual rules.
from app.service.user_service import user_service

# prefix="/users" means every path below starts with /users.
# tags=["Customers"] groups them together in the /docs page, because in this
# system every user of the API is a customer of the car rental.
router = APIRouter(prefix="/users", tags=["Customers"])


# CREATE: POST /users
@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer",
)
def create_user(
    # payload is the JSON body, already validated by UserCreate.
    payload: UserCreate,
    # Depends(get_db) opens a session before the function runs and closes it
    # after the response, then passes it in as "db".
    db: Session = Depends(get_db),
) -> UserRead:
    # Hand the work to the service and return whatever it gives back.
    return user_service.create_user(db, payload)


# READ (many): GET /users
@router.get("", response_model=list[UserRead], summary="List customers")
def list_users(
    # Query(0, ge=0) = optional ?skip=..., default 0, must be 0 or more.
    skip: int = Query(default=0, ge=0, description="How many rows to skip"),
    # limit caps the page size so nobody can request 1,000,000 rows at once.
    limit: int = Query(
        default=100, ge=1, le=100, description="Maximum rows to return"
    ),
    # The database session injected by FastAPI.
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> list[UserRead]:
    # Return the page of customers.
    return user_service.list_users(db, skip, limit)


# READ (one): GET /users/{user_id}
# user_id is read from the URL and converted to int; a non-number gives a 422.
@router.get("/{user_id}", response_model=UserRead, summary="Get one customer")
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    # The service raises 404 when the id does not exist.
    if current_user.role not in {"admin", "staff"} and current_user.id != user_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=403, detail="You cannot access this customer")
    return user_service.get_user(db, user_id)


# UPDATE: PUT /users/{user_id}
@router.put("/{user_id}", response_model=UserRead, summary="Update a customer")
def update_user(
    # Which customer to change.
    user_id: int,
    # Only the fields to change; the rest stay as they are.
    payload: UserUpdate,
    # Fresh database session for this request.
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRead:
    # The service merges the changes and checks email uniqueness.
    if current_user.role not in {"admin", "staff"} and current_user.id != user_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=403, detail="You cannot update this customer")
    return user_service.update_user(db, user_id, payload)


# DELETE: DELETE /users/{user_id}
# 204 No Content means "done, and there is no body to return".
@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a customer",
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff),
) -> None:
    # Permanently delete the row; a missing id raises 404.
    user_service.delete_user(db, user_id)
