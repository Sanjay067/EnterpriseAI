"""Database session management with RLS context injection.

Cloud (Supabase): single postgres superuser connection; RLS + SET LOCAL GUCs
  enforce the trust boundary at the transaction level.

Local dev: two-role architecture (govrag_admin + govrag_app) with RLS.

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
from sqlalchemy import text, event

from server.core.config import get_settings

# ---------------------------------------------------------------------------
# Engine singletons
# ---------------------------------------------------------------------------

_admin_engine: AsyncEngine | None = None
_app_engine: AsyncEngine | None = None


def _make_engine(url: str, pool_size: int = 5, max_overflow: int = 2) -> AsyncEngine:
    settings = get_settings()
    # Supabase/pgbouncer: disable server-side prepared statements
    connect_args: dict = {}
    if settings.is_cloud:
        connect_args = {
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
        }
    return create_async_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=True,          # detect stale connections
        pool_recycle=300,            # recycle every 5 min (Supabase idle timeout)
        echo=(settings.app_env == "development"),
        connect_args=connect_args,
    )


def get_admin_engine() -> AsyncEngine:
    """Superuser engine — used by Alembic, schema ops, and seeding."""
    global _admin_engine
    if _admin_engine is None:
        settings = get_settings()
        _admin_engine = _make_engine(
            settings.database_url_admin,
            pool_size=5,
            max_overflow=2,
        )
    return _admin_engine


def get_app_engine() -> AsyncEngine:
    """Application engine — RLS enforced via SET LOCAL session variables."""
    global _app_engine
    if _app_engine is None:
        settings = get_settings()
        # On cloud we reuse the same URL; isolation is via RLS + GUCs
        _app_engine = _make_engine(
            settings.database_url_app,
            pool_size=20,
            max_overflow=10,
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
    """Open a session with transaction-scoped RLS identity injection.

    This is the ONLY code path that sets app.user_id and app.org_id.
    Both values are injected via parameterized set_config() calls —
    never via string interpolation.

    Using is_local=true in set_config() ensures GUC values are automatically
    cleared when the transaction ends, preventing identity bleed across requests.
    """
    factory = session_factory or get_app_session_factory()
    async with factory() as session:
        async with session.begin():
            await session.execute(
                text("SELECT set_config('app.user_id', :uid, true)"),
                {"uid": str(user_id)},
            )
            await session.execute(
                text("SELECT set_config('app.org_id', :oid, true)"),
                {"oid": str(org_id)},
            )
            yield session
        # Transaction commits here; GUC values cleared by is_local=true.


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

async def check_db_health() -> dict:
    """Quick connectivity check — used by /health endpoint."""
    try:
        factory = get_admin_session_factory()
        async with factory() as session:
            result = await session.execute(text("SELECT version()"))
            version = result.scalar_one()
        return {"status": "healthy", "postgres_version": version}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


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
