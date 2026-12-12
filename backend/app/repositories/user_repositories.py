# select() builds the SQL SELECT statement in Python style.
from sqlalchemy import select
# Session is the type of the database conversation we receive from FastAPI.
from sqlalchemy.orm import Session

# The table class we work with.
from app.models.user import User
# The schemas coming from the client.
from app.schemas.user import UserCreate, UserUpdate
from app.core.security import hash_password


# The repository layer ONLY talks to the database.
# It has no idea about HTTP status codes or business rules; the service does.
class UserRepository:
    # Read many customers, with paging.
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> list[User]:
        # Start with "SELECT * FROM users".
        statement = select(User)
        # offset/limit implement paging: skip the first N, return at most M.
        statement = statement.offset(skip).limit(limit)
        # scalars() unwraps rows into User objects; list() makes a plain list.
        return list(db.scalars(statement).all())

    # Read one customer by its primary key, or None when it does not exist.
    def get_by_id(self, db: Session, user_id: int) -> User | None:
        # db.get() is the fastest way to fetch a row by primary key.
        return db.get(User, user_id)

    # Read one customer by email. Used to block duplicate emails.
    def get_by_email(self, db: Session, email: str) -> User | None:
        # scalar() returns a single User or None instead of a list.
        return db.scalar(select(User).where(User.email == email))

    # Insert a new customer row.
    def create(self, db: Session, data: UserCreate) -> User:
        # model_dump() turns the Pydantic schema into a dictionary, and **
        # unpacks it into keyword arguments for the User class.
        values = data.model_dump()
        values["password_hash"] = hash_password(values.pop("password"))
        user = User(**values)
        # add() puts the object in the session (not saved yet).
        db.add(user)
        # commit() writes the INSERT to the database.
        db.commit()
        # refresh() reloads the row to get the generated id and created_at.
        db.refresh(user)
        # Hand the saved object back to the service.
        return user

    # Apply a partial update to an existing customer.
    def update(self, db: Session, user: User, data: UserUpdate) -> User:
        # exclude_unset=True keeps only the fields the client actually sent,
        # so a missing field does not overwrite the old value.
        changes = data.model_dump(exclude_unset=True)
        # Loop over every field that changed and set it on the object.
        for field, value in changes.items():
            # setattr(user, "phone", "0917...") is the same as user.phone = ...
            setattr(user, field, value)
        # Save the changes with an UPDATE statement.
        db.commit()
        # Reload so the returned object matches the database exactly.
        db.refresh(user)
        # Return the updated customer.
        return user

    # Delete an existing customer.
    def delete(self, db: Session, user: User) -> None:
        # Mark the object for deletion.
        db.delete(user)
        # Actually run the DELETE statement.
        db.commit()
