"""Pytest fixtures for GovRAG test suites."""

import pytest
import pytest_asyncio
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from govrag.core.config import get_settings
from govrag.db.session import trusted_session


@pytest.fixture(scope="session")
def settings():
    return get_settings()


@pytest_asyncio.fixture
async def admin_engine(settings):
    """Engine connected as superuser (govrag_admin) with NullPool for clean asyncio cleanup."""
    engine = create_async_engine(settings.database_url_admin, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def app_engine(settings):
    """Engine connected as restricted govrag_app (RLS enforced) with NullPool."""
    engine = create_async_engine(settings.database_url_app, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def admin_session(admin_engine):
    """Session for setup and administrative actions."""
    async_session = async_sessionmaker(admin_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture
async def app_session(app_engine):
    """Session executing as govrag_app without injected identity (default deny)."""
    async_session = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session


@pytest.fixture
def make_trusted_session(app_engine):
    """Factory fixture returning a context manager that injects app.user_id and app.org_id."""
    factory = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)
    def _trusted(user_id, org_id):
        return trusted_session(user_id, org_id, session_factory=factory)
    return _trusted
