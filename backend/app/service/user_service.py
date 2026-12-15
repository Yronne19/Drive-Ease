# HTTPException lets us stop a request and send a proper error status.
# "status" holds readable names such as 404_NOT_FOUND.
from app.core.security import hash_password
from fastapi import HTTPException, status
# Session is the database conversation type for the hints below.
from sqlalchemy.orm import Session

# The model, repository and schemas this service works with.
from app.models.user import User
from app.repositories.user_repositories import UserRepository
from app.schemas.user import UserCreate, UserUpdate

# One repository object is enough for the whole application.
user_repository = UserRepository()


# The service layer holds the BUSINESS RULES:
# "an email can only be used once", "return 404 when the customer is missing".
class UserService:
    # Simple pass-through: no rule to check when listing customers.
    def list_users(self, db: Session, skip: int, limit: int) -> list[User]:
        # Ask the repository for the rows.
        return user_repository.get_all(db, skip, limit)

    # Find one customer and fail with 404 when it does not exist.
    def get_user(self, db: Session, user_id: int) -> User:
        # Ask the repository for the row.
        user = user_repository.get_by_id(db, user_id)
        # If nothing was found, stop the request with a 404 error.
        if user is None:
            # detail is the message the client sees in the JSON response.
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with id {user_id} was not found",
            )
        # Otherwise hand the customer back.
        return user

    # Create a customer, but refuse an email that is already used.
    def create_user(self, db: Session, data: UserCreate) -> User:
        data.email = data.email.strip().lower()
        data.full_name = " ".join(data.full_name.split())
        if data.phone is not None:
            data.phone = data.phone.strip() or None
        # Look for a customer with the same email.
        existing = user_repository.get_by_email(db, data.email)
        # One person = one email, so a duplicate is an error.
        if existing is not None:
            # 409 Conflict = "the request is valid but clashes with current data".
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email {data.email} is already registered",
            )
        # No clash, so let the repository insert the row.
        return user_repository.create(db, data)

    # Update a customer, checking the new email when it changes.
    def update_user(self, db: Session, user_id: int, data: UserUpdate) -> User:
        # get_user raises 404 for an unknown id before anything else happens.
        user = self.get_user(db, user_id)
        if data.email is not None:
            data.email = data.email.strip().lower()
        if data.full_name is not None:
            data.full_name = " ".join(data.full_name.split())
        if data.phone is not None:
            data.phone = data.phone.strip() or None
        if data.license_number is not None:
            data.license_number = data.license_number.strip() or None
        # Only re-check uniqueness if the client sends a DIFFERENT email.
        if data.email is not None and data.email != user.email:
            # Is the new email already taken by another customer?
            other = user_repository.get_by_email(db, data.email)
            # If yes, reject the update with the same 409 error.
            if other is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Email {data.email} belongs to another customer"
                    ),
                )
        # All rules passed, so apply the changes.
        return user_repository.update(db, user, data)

    def reset_password(self, db: Session, user_id: int, new_password: str) -> None:
        """Set a new password for an account (staff/admin support flow)."""
        user = self.get_user(db, user_id)
        user.password_hash = hash_password(new_password)
        db.commit()

    # Delete a customer after making sure it exists.
    def delete_user(self, db: Session, user_id: int) -> None:
        # get_user raises 404 for an unknown id, so a wrong id is not silent.
        user = self.get_user(db, user_id)
        # Deactivate instead of deleting: reservations must keep their owner.
        user.is_active = False
        db.commit()


# One service object that the routes import and call.
user_service = UserService()
