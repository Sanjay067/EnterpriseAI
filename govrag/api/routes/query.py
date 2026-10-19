"""Query API implementing pre-authorization gate and scoped retrieval."""

from uuid import UUID, uuid4
from typing import Any
from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from govrag.policy.engine import PolicyEngine
from govrag.db.session import trusted_session, get_admin_session_factory
from govrag.db.models.document import Chunk
from govrag.db.models.records import StructuredRecord
from govrag.db.models.transactions import TransactionLog
from govrag.audit.service import AuditService

router = APIRouter(prefix="/api", tags=["query"])


class QueryRequest(BaseModel):
    user_id: UUID
    org_id: UUID
    query: str


@router.post("/query")
async def execute_query(req: QueryRequest) -> dict[str, Any]:
    """Execute pre-authorized multi-agent retrieval with RLS enforcement."""
    request_id = uuid4()
    admin_factory = get_admin_session_factory()

    # 1. Pre-Authorization Gate: resolve active authorized KBs
    async with admin_factory() as session:
        authorized_kbs = await PolicyEngine.get_authorized_kbs(session, req.user_id, "read")
        if not authorized_kbs:
            await AuditService.log_pre_auth_decision(
                session=session,
                actor_id=req.user_id,
                org_id=req.org_id,
                request_id=request_id,
                authorized_kbs=[],
                denied_kbs=[],
            )
            await session.commit()
            return {
                "request_id": str(request_id),
                "outcome": "DENIED",
                "answer": "Access denied: You have no authorized knowledge bases for this request.",
                "evidence": [],
                "cited_kbs": [],
            }

    # 2. Transaction 1: Scoped Retrieval as govrag_app with RLS identity injected
    evidence_items = []
    async with trusted_session(req.user_id, req.org_id) as app_session:
        # Retrieve chunks (documents agent)
        stmt_chunks = (
            select(Chunk)
            .where(Chunk.kb_id.in_(authorized_kbs))
            .limit(10)
        )
        chunks = (await app_session.execute(stmt_chunks)).scalars().all()
        for c in chunks:
            evidence_items.append({
                "type": "document",
                "id": str(c.chunk_id),
                "kb_id": str(c.kb_id),
                "content": c.text,
            })

        # Retrieve structured records (records agent)
        stmt_records = (
            select(StructuredRecord)
            .where(StructuredRecord.kb_id.in_(authorized_kbs))
            .limit(10)
        )
        records = (await app_session.execute(stmt_records)).scalars().all()
        for r in records:
            evidence_items.append({
                "type": "structured_records",
                "id": str(r.record_id),
                "kb_id": str(r.kb_id),
                "content": f"{r.entity_type} [{r.identifier}]: {r.attributes}",
            })

        # Retrieve transaction logs (transactions agent)
        stmt_logs = (
            select(TransactionLog)
            .where(TransactionLog.kb_id.in_(authorized_kbs))
            .limit(10)
        )
        logs = (await app_session.execute(stmt_logs)).scalars().all()
        for l in logs:
            evidence_items.append({
                "type": "transaction_logs",
                "id": str(l.event_id),
                "kb_id": str(l.kb_id),
                "content": f"Event {l.event_type} on {l.target_identifier} by {l.actor_identifier}",
            })

    # 3. Log release decision and return response
    async with admin_factory() as session:
        await AuditService.log_release_decision(
            session=session,
            actor_id=req.user_id,
            org_id=req.org_id,
            request_id=request_id,
            outcome="ALLOW",
            reason="Pre-authorized and verified under active read grants",
            evidence_counts={
                "documents": len(chunks),
                "records": len(records),
                "logs": len(logs),
            },
            cited_kbs=authorized_kbs,
        )
        await session.commit()

    return {
        "request_id": str(request_id),
        "outcome": "RELEASED",
        "authorized_kbs": [str(k) for k in authorized_kbs],
        "evidence_counts": {
            "documents": len(chunks),
            "records": len(records),
            "logs": len(logs),
        },
        "evidence": evidence_items,
    }
