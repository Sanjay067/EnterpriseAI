"""Pytest fixtures for GovRAG test suites."""

import os
import uuid
import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from govrag.core.config import get_settings
from govrag.db.session import trusted_session


@pytest.fixture(scope="session")
def settings():
    return get_settings()


@pytest_asyncio.fixture(scope="session")
async def admin_engine(settings):
    """Engine connected as superuser (govrag_admin)."""
    engine = create_async_engine(settings.database_url_admin, pool_size=5)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="session")
async def app_engine(settings):
    """Engine connected as restricted govrag_app (RLS enforced)."""
    engine = create_async_engine(settings.database_url_app, pool_size=5)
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
def make_trusted_session():
    """Factory fixture returning a context manager that injects app.user_id and app.org_id."""
    return trusted_session
