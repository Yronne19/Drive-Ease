from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repositories import UserRepository
from app.schemas.user import UserCreate, UserUpdate

log = get_logger("users")
user_repository = UserRepository()


class UserService:
    async def list_users(self, db: AsyncSession, skip: int, limit: int) -> list[User]:
        return await user_repository.get_all(db, skip, limit)

    async def get_user(self, db: AsyncSession, user_id: int) -> User:
        user = await user_repository.get_by_id(db, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with id {user_id} was not found",
            )
        return user

    async def create_user(self, db: AsyncSession, data: UserCreate) -> User:
        data.email = data.email.strip().lower()
        data.full_name = " ".join(data.full_name.split())
        if data.phone is not None:
            data.phone = data.phone.strip() or None
        existing = await user_repository.get_by_email(db, data.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email {data.email} is already registered",
            )
        user = await user_repository.create(db, data)
        log.info("User created id=%s email=%s", user.id, user.email)
        return user

    async def update_user(self, db: AsyncSession, user_id: int, data: UserUpdate) -> User:
        user = await self.get_user(db, user_id)
        if data.email is not None:
            data.email = data.email.strip().lower()
        if data.full_name is not None:
            data.full_name = " ".join(data.full_name.split())
        if data.phone is not None:
            data.phone = data.phone.strip() or None
        if data.license_number is not None:
            data.license_number = data.license_number.strip() or None
        if data.email is not None and data.email != user.email:
            other = await user_repository.get_by_email(db, data.email)
            if other is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Email {data.email} belongs to another customer",
                )
        updated = await user_repository.update(db, user, data)
        log.info("User updated id=%s", user_id)
        return updated

    async def reset_password(self, db: AsyncSession, user_id: int, new_password: str) -> None:
        user = await self.get_user(db, user_id)
        user.password_hash = hash_password(new_password)
        await db.commit()
        log.info("Password reset for user id=%s", user_id)

    async def delete_user(self, db: AsyncSession, user_id: int) -> None:
        user = await self.get_user(db, user_id)
        user.is_active = False
        await db.commit()
        log.info("User deactivated id=%s", user_id)


user_service = UserService()
