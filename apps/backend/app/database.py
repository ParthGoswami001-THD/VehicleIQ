from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

settings = get_settings()

# PgBouncer transaction-mode compatibility:
#   - prepared_statement_cache_size=0 disables server-side prepared statements
#     (session-scoped, incompatible with transaction pooling)
#   - statement_cache_size=0 disables asyncpg's client-side cache for the same reason
_CONNECT_ARGS: dict = {}
if "pgbouncer" in settings.database_url or settings.is_production:
    _CONNECT_ARGS = {
        "prepared_statement_cache_size": 0,
        "statement_cache_size":          0,
    }

engine = create_async_engine(
    settings.database_url,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    pool_pre_ping=True,
    pool_recycle=1800,          # recycle every 30min (shorter than PgBouncer server_lifetime)
    pool_timeout=30,            # raise after 30s if no connection available
    connect_args=_CONNECT_ARGS,
    echo=settings.app_debug,
)

AsyncSessionFactory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
