"""Admin API endpoints for managing KBs, roles, grants, and users."""

from uuid import UUID
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from govrag.db.session import get_admin_session_factory, get_app_session_factory
from govrag.db.models.kb import KnowledgeBase, SubKB
from govrag.db.models.auth import User, Role, KBRoleGrant, Organization
from govrag.db.models.document import Block
from govrag.db.models.records import StructuredRecord
from govrag.db.models.transactions import TransactionLog
from govrag.db.models.enums import LifecycleStatus

router = APIRouter(prefix="/api/admin", tags=["admin"])


class KBProvisionRequest(BaseModel):
    org_id: UUID
    name: str
    description: str | None = None
    created_by: UUID


class KBGrantRequest(BaseModel):
    kb_id: UUID
    role_id: UUID
    org_id: UUID
    permission_code: str = "read"
    granted_by: UUID


@router.get("/kbs")
async def list_kbs() -> list[dict[str, Any]]:
    """List all knowledge bases with live sub-KB counts and auth epoch."""
    factory = get_admin_session_factory()
    async with factory() as session:
        stmt = (
            select(KnowledgeBase)
            .where(KnowledgeBase.status != LifecycleStatus.DELETED)
            .order_by(KnowledgeBase.created_at.asc())
        )
        kbs = (await session.execute(stmt)).scalars().all()

        results = []
        for kb in kbs:
            # Query count of document blocks, records, and transaction logs
            docs_count = (
                await session.execute(
                    select(text("count(*)")).select_from(Block).where(Block.kb_id == kb.kb_id)
                )
            ).scalar_one()

            records_count = (
                await session.execute(
                    select(text("count(*)")).select_from(StructuredRecord).where(StructuredRecord.kb_id == kb.kb_id)
                )
            ).scalar_one()

            logs_count = (
                await session.execute(
                    select(text("count(*)")).select_from(TransactionLog).where(TransactionLog.kb_id == kb.kb_id)
                )
            ).scalar_one()

            results.append({
                "id": str(kb.kb_id),
                "name": kb.name,
                "description": kb.description,
                "status": kb.status.value,
                "authEpoch": kb.auth_epoch,
                "org_id": str(kb.org_id),
                "created_at": kb.created_at.isoformat(),
                "subKBs": [
                    {"type": "document", "count": docs_count},
                    {"type": "structured_records", "count": records_count},
                    {"type": "transaction_logs", "count": logs_count},
                ],
            })
        return results


@router.post("/kbs")
async def create_kb(req: KBProvisionRequest) -> dict[str, Any]:
    """Atomically provision a new logical KB with exactly 3 typed sub-KBs."""
    factory = get_admin_session_factory()
    async with factory() as session:
        res = await session.execute(
            text("SELECT provision_kb(:org_id, :name, :description, :created_by)"),
            {
                "org_id": req.org_id,
                "name": req.name,
                "description": req.description,
                "created_by": req.created_by,
            },
        )
        kb_id = res.scalar_one()
        await session.commit()
        return {"kb_id": str(kb_id), "status": "provisioned"}


@router.delete("/kbs/{kb_id}")
async def delete_knowledge_base(kb_id: UUID) -> dict[str, str]:
    """Atomically soft-delete a KB and cascade to its sub-KBs and content."""
    factory = get_admin_session_factory()
    async with factory() as session:
        await session.execute(text("SELECT delete_kb(:kb_id)"), {"kb_id": kb_id})
        await session.commit()
        return {"status": "deleted", "kb_id": str(kb_id)}
