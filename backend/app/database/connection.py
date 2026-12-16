"""Async database connection (SQLAlchemy 2.0 async + aiomysql)."""

import re
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings


def _to_async_url(url: str) -> str:
    """Convert the sync DATABASE_URL in .env to its async driver form."""
    if url.startswith("mysql+pymysql://"):
        return "mysql+aiomysql://" + url[len("mysql+pymysql://"):]
    if url.startswith("mysql://"):
        return "mysql+aiomysql://" + url[len("mysql://"):]
    if url.startswith("sqlite://") and "+aiosqlite" not in url:
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    return url


ASYNC_DATABASE_URL = _to_async_url(settings.DATABASE_URL)

# One engine for the whole process. Connections are pooled and reused.
engine = create_async_engine(
    ASYNC_DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=1800,
)

# async_sessionmaker is a factory: calling SessionLocal() gives a new AsyncSession.
SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def ensure_database() -> None:
    """Create the MySQL/MariaDB database if it does not exist yet.

    Without this, starting the API on a fresh Laragon install fails with
    "Unknown database 'drive_ease'". Needs a working login (user/password in
    DATABASE_URL). Does nothing for SQLite.
    """
    url = make_url(ASYNC_DATABASE_URL)
    if not url.drivername.startswith("mysql") or not url.database:
        return
    name = url.database
    if not re.fullmatch(r"[A-Za-z0-9_$]+", name):
        raise ValueError(f"Unsafe database name in DATABASE_URL: {name!r}")
    # NOTE: URL.set(database=None) keeps the old name, so use _replace.
    server_engine = create_async_engine(
        url._replace(database=None), isolation_level="AUTOCOMMIT"
    )
    try:
        async with server_engine.connect() as conn:
            await conn.execute(text(
                f"CREATE DATABASE IF NOT EXISTS `{name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            ))
    finally:
        await server_engine.dispose()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: one async session per request."""
    async with SessionLocal() as db:
        try:
            yield db
        except Exception:
            await db.rollback()
            raise
