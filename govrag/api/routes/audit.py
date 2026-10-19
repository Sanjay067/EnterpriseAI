"""Audit API endpoints for viewing and verifying the audit trail."""

from typing import Any
from fastapi import APIRouter
from sqlalchemy import select
from govrag.db.session import get_admin_session_factory
from govrag.db.models.audit import AuditEventModel, AuditChainHead
from govrag.audit.verifier import AuditVerifier

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/events")
async def list_audit_events(limit: int = 50) -> list[dict[str, Any]]:
    """List recent tamper-evident audit events in descending sequence order."""
    factory = get_admin_session_factory()
    async with factory() as session:
        stmt = (
            select(AuditEventModel)
            .order_by(AuditEventModel.seq.desc())
            .limit(limit)
        )
        events = (await session.execute(stmt)).scalars().all()
        return [
            {
                "seq": ev.seq,
                "ts": ev.ts.isoformat(),
                "actor_id": str(ev.actor_id) if ev.actor_id else None,
                "action": ev.action,
                "target_type": ev.target_type,
                "target_id": ev.target_id,
                "outcome": ev.outcome,
                "reason": ev.reason,
                "prev_hash": ev.prev_hash,
                "event_hash": ev.event_hash,
                "details": ev.details,
            }
            for ev in events
        ]


@router.get("/verify")
async def verify_chain() -> dict[str, Any]:
    """Verify cryptographic hash integrity and sequence continuity across all audit events."""
    factory = get_admin_session_factory()
    async with factory() as session:
        try:
            head = (await session.execute(select(AuditChainHead).where(AuditChainHead.lock_id == 1))).scalar_one()
            if head.current_seq == 0:
                return {"valid": True, "total_events": 0, "current_head": head.current_hash}

            await AuditVerifier.verify_chain(session, start_seq=1, end_seq=head.current_seq)
            return {
                "valid": True,
                "total_events": head.current_seq,
                "head_hash": head.current_hash,
                "status": "CHAIN_INTEGRITY_VERIFIED",
            }
        except Exception as ex:
            return {
                "valid": False,
                "error": str(ex),
                "status": "TAMPERING_DETECTED",
            }
