"""
Async SQLAlchemy database session factory.
Used by every service via dependency injection.
"""
import os
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from shared.models import Base

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite+aiosqlite:///./raksetu.db"
)

# SQLite doesn't support pool_size/max_overflow
_is_sqlite = DATABASE_URL.startswith("sqlite")
engine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=not _is_sqlite,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    **({} if _is_sqlite else {"pool_size": 10, "max_overflow": 20}),
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncSession:
    """FastAPI dependency — yields an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Create all tables on startup (development only)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # create_all never alters an existing table, so add the column to older databases
        if conn.dialect.name == "postgresql":
            await conn.exec_driver_sql("ALTER TABLE persons ADD COLUMN IF NOT EXISTS password_hash VARCHAR(60)")


@asynccontextmanager
async def db_session():
    """Context manager for use outside FastAPI request lifecycle."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
