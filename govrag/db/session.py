"""Database session management with RLS context injection.

Two engine factories:
  - get_admin_engine(): superuser, for migrations and schema operations.
  - get_app_engine(): govrag_app role, RLS enforced.

The trusted_session() context manager is the ONLY path for setting
app.user_id and app.org_id on a database connection. It uses parameterized
queries exclusively — never string formatting from untrusted input.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator
from uuid import UUID

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import text

from govrag.core.config import get_settings

# ---------------------------------------------------------------------------
# Engine singletons
# ---------------------------------------------------------------------------

_admin_engine: AsyncEngine | None = None
_app_engine: AsyncEngine | None = None


def get_admin_engine() -> AsyncEngine:
    """Superuser engine — used by Alembic and schema management only."""
    global _admin_engine
    if _admin_engine is None:
        settings = get_settings()
        _admin_engine = create_async_engine(
            settings.database_url_admin,
            pool_size=5,
            max_overflow=2,
            echo=(settings.app_env == "development"),
        )
    return _admin_engine


def get_app_engine() -> AsyncEngine:
    """Application engine — connects as govrag_app (RLS enforced)."""
    global _app_engine
    if _app_engine is None:
        settings = get_settings()
        _app_engine = create_async_engine(
            settings.database_url_app,
            pool_size=20,
            max_overflow=10,
            echo=(settings.app_env == "development"),
        )
    return _app_engine


# ---------------------------------------------------------------------------
# Session factories
# ---------------------------------------------------------------------------

def get_admin_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        get_admin_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )


def get_app_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        get_app_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )


# ---------------------------------------------------------------------------
# Trusted session context manager (RLS identity injection)
# ---------------------------------------------------------------------------

@asynccontextmanager
async def trusted_session(
    user_id: UUID,
    org_id: UUID,
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> AsyncGenerator[AsyncSession, None]:
    """Open a session as govrag_app with transaction-scoped RLS identity.

    This is the ONLY code path that sets app.user_id and app.org_id.
    Both values are injected via parameterized set_config() calls —
    never via string interpolation.

    The session is wrapped in a transaction. On exit:
      - Normal exit: commits.
      - Exception: rolls back.
      - set_config with is_local=true ensures context is cleared at txn end.
    """
    factory = session_factory or get_app_session_factory()
    async with factory() as session:
        async with session.begin():
            # Parameterized context injection — this is the trust boundary
            await session.execute(
                text("SELECT set_config('app.user_id', :uid, true)"),
                {"uid": str(user_id)},
            )
            await session.execute(
                text("SELECT set_config('app.org_id', :oid, true)"),
                {"oid": str(org_id)},
            )
            yield session
        # Transaction commits here on normal exit, rolls back on exception.
        # set_config(..., true) ensures GUC values are cleared at txn boundary.


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

async def dispose_engines() -> None:
    """Dispose all engine connection pools. Call on application shutdown."""
    global _admin_engine, _app_engine
    if _admin_engine:
        await _admin_engine.dispose()
        _admin_engine = None
    if _app_engine:
        await _app_engine.dispose()
        _app_engine = None
