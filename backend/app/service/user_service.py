import re

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repositories import UserRepository
from app.schemas.user import AdminUserCreate, UserCreate, UserUpdate

log = get_logger("users")
user_repository = UserRepository()


class UserService:
    async def list_users(
        self,
        db: AsyncSession,
        skip: int,
        limit: int,
        search: str | None = None,
        role: str | None = None,
        status_filter: str | None = None,
    ) -> list[User]:
        return await user_repository.get_all(
            db, skip, limit, search=search, role=role, status=status_filter
        )

    async def get_user(self, db: AsyncSession, user_id: int) -> User:
        user = await user_repository.get_by_id(db, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with id {user_id} was not found",
            )
        return user

    @staticmethod
    def _slug_username(value: str) -> str:
        cleaned = re.sub(r"[^a-z0-9._-]", "", (value or "").strip().lower())
        cleaned = cleaned.strip("._-") or "user"
        return cleaned[:50]

    async def _resolve_username(
        self,
        db: AsyncSession,
        provided: str | None,
        email: str,
        exclude_user_id: int | None = None,
    ) -> str:
        if provided and provided.strip():
            candidate = provided.strip().lower()
            other = await user_repository.get_by_username(db, candidate)
            if other is not None and other.id != exclude_user_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Username {candidate} is already taken",
                )
            return candidate
        base = self._slug_username(email.split("@", 1)[0] if email else "user")
        candidate = base
        index = 2
        while True:
            other = await user_repository.get_by_username(db, candidate)
            if other is None or other.id == exclude_user_id:
                return candidate
            suffix = str(index)
            candidate = f"{base[: max(1, 50 - len(suffix))]}{suffix}"
            index += 1

    async def create_user(self, db: AsyncSession, data: UserCreate | AdminUserCreate) -> User:
        data.email = data.email.strip().lower()
        data.full_name = " ".join(data.full_name.split())
        if data.phone is not None:
            data.phone = data.phone.strip() or None
        if data.address is not None:
            data.address = data.address.strip() or None
        if data.license_number is not None:
            data.license_number = data.license_number.strip() or None
        existing = await user_repository.get_by_email(db, data.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email {data.email} is already registered",
            )
        data.username = await self._resolve_username(db, data.username, data.email)
        user = await user_repository.create(db, data)
        log.info("User created id=%s email=%s role=%s", user.id, user.email, user.role)
        return user

    async def update_user(
        self,
        db: AsyncSession,
        user_id: int,
        data: UserUpdate,
        actor: User | None = None,
    ) -> User:
        user = await self.get_user(db, user_id)
        if data.full_name is not None:
            data.full_name = " ".join(data.full_name.split())
        if data.email is not None:
            data.email = data.email.strip().lower()
        if data.phone is not None:
            data.phone = data.phone.strip() or None
        if data.license_number is not None:
            data.license_number = data.license_number.strip() or None
        if "address" in data.model_fields_set:
            data.address = (data.address or "").strip() or None
        if data.username is not None:
            data.username = await self._resolve_username(
                db, data.username, data.email or user.email, exclude_user_id=user.id
            )
        if data.email is not None and data.email != user.email:
            other = await user_repository.get_by_email(db, data.email)
            if other is not None and other.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Email {data.email} belongs to another user",
                )

        new_status: str | None = None
        if data.status is not None:
            new_status = data.status
            data.is_active = new_status == "active"
        elif data.is_active is not None:
            new_status = "active" if data.is_active else "inactive"
            data.status = new_status

        if actor is not None:
            if actor.id == user.id:
                if new_status is not None and new_status != "active":
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="You cannot deactivate or suspend your own account",
                    )
                if data.role is not None and data.role != user.role:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="You cannot change your own role",
                    )
            if user.role == "admin" and user.is_active:
                demoting = data.role is not None and data.role != "admin"
                disabling = new_status is not None and new_status != "active"
                if demoting or disabling:
                    other_admins = await user_repository.count_active_admins(
                        db, exclude_user_id=user.id
                    )
                    if other_admins < 1:
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail="At least one active administrator account is required",
                        )

        updated = await user_repository.update(db, user, data)
        log.info("User updated id=%s", user_id)
        return updated

    async def reset_password(self, db: AsyncSession, user_id: int, new_password: str) -> None:
        user = await self.get_user(db, user_id)
        user.password_hash = hash_password(new_password)
        await db.commit()
        log.info("Password reset for user id=%s", user_id)

    async def delete_user(self, db: AsyncSession, user_id: int, actor: User) -> str:
        user = await self.get_user(db, user_id)
        if user.id == actor.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You cannot delete your own account",
            )
        if user.role == "admin" and user.is_active:
            other_admins = await user_repository.count_active_admins(
                db, exclude_user_id=user.id
            )
            if other_admins < 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="At least one active administrator account is required",
                )
        if await user_repository.has_booking_history(db, user.id):
            user.is_active = False
            user.status = "inactive"
            await db.commit()
            log.info("User deactivated to keep history id=%s", user_id)
            return "Account deactivated. Booking and payment history were kept."
        await user_repository.delete(db, user)
        log.info("User deleted id=%s", user_id)
        return "Account deleted permanently."


user_service = UserService()
