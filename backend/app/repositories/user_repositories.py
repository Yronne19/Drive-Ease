from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.payment import Payment
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


class UserRepository:
    async def get_all(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        search: str | None = None,
        role: str | None = None,
        status: str | None = None,
    ) -> list[User]:
        statement = select(User)
        if role:
            statement = statement.where(User.role == role)
        if status:
            statement = statement.where(User.status == status)
        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            statement = statement.where(
                or_(
                    func.lower(User.full_name).like(term),
                    func.lower(User.email).like(term),
                    func.lower(func.coalesce(User.username, "")).like(term),
                    func.lower(func.coalesce(User.phone, "")).like(term),
                )
            )
        statement = statement.order_by(User.id).offset(skip).limit(limit)
        return list((await db.scalars(statement)).all())

    async def get_by_id(self, db: AsyncSession, user_id: int) -> User | None:
        return await db.get(User, user_id)

    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        return await db.scalar(select(User).where(User.email == email))

    async def get_by_username(self, db: AsyncSession, username: str) -> User | None:
        return await db.scalar(select(User).where(User.username == username))

    async def count_active_admins(
        self, db: AsyncSession, exclude_user_id: int | None = None
    ) -> int:
        statement = select(func.count(User.id)).where(
            User.role == "admin", User.is_active.is_(True)
        )
        if exclude_user_id is not None:
            statement = statement.where(User.id != exclude_user_id)
        return int(await db.scalar(statement) or 0)

    async def has_booking_history(self, db: AsyncSession, user_id: int) -> bool:
        """Return True when keeping this account is needed for history."""
        reservations = await db.scalar(
            select(func.count(Reservation.id)).where(
                Reservation.customer_id == user_id
            )
        )
        if reservations:
            return True
        payments = await db.scalar(
            select(func.count(Payment.id)).where(
                Payment.recorded_by_id == user_id
            )
        )
        return bool(payments)

    async def create(self, db: AsyncSession, data: UserCreate) -> User:
        values = data.model_dump()
        values["password_hash"] = hash_password(values.pop("password"))
        user = User(**values)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def update(self, db: AsyncSession, user: User, data: UserUpdate) -> User:
        updates = data.model_dump(exclude_unset=True)
        for field in ("full_name", "email", "role", "status", "is_active"):
            if field in updates and updates[field] is None:
                updates.pop(field)
        for field, value in updates.items():
            setattr(user, field, value)
        await db.commit()
        await db.refresh(user)
        return user

    async def delete(self, db: AsyncSession, user: User) -> None:
        await db.delete(user)
        await db.commit()
