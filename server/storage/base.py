"""Abstract base class and schemas for heterogeneous storage plane adapters."""

from abc import ABC, abstractmethod
from typing import Any, Protocol
from uuid import UUID
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession


class IngestionResult(BaseModel):
    success: bool
    data_plane: str
    kb_id: UUID
    item_id: str | None = None
    count: int = 1
    status: str
    details: dict[str, Any] = {}
    message: str = ""


class StorageAdapter(ABC):
    """Abstract interface for storage plane engines."""

    @abstractmethod
    async def ingest(
        self,
        session: AsyncSession,
        kb_id: UUID,
        org_id: UUID,
        actor_id: UUID,
        payload: Any,
        **kwargs: Any,
    ) -> IngestionResult:
        """Ingest data into the target plane."""
        pass
