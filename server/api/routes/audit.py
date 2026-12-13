"""Audit API endpoints for viewing and verifying the audit trail."""

from typing import Any
from uuid import UUID
from fastapi import APIRouter
from sqlalchemy import select
from server.db.session import get_admin_session_factory
from server.db.models.audit import AuditEventModel, AuditChainHead
from server.db.models.auth import User, Organization
from server.db.models.enums import LifecycleStatus
from server.audit.verifier import AuditVerifier

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/events")
async def list_audit_events(org_id: UUID | None = None, limit: int = 50) -> list[dict[str, Any]]:
    """List recent tamper-evident audit events in descending sequence order, optionally scoped by organization."""
    factory = get_admin_session_factory()
    async with factory() as session:
        if not org_id:
            org_id = (
                await session.execute(
                    select(Organization.org_id)
                    .where(Organization.status == LifecycleStatus.ACTIVE)
                    .order_by(Organization.created_at.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()

        stmt = (
            select(
                AuditEventModel,
                User.email.label("actor_email"),
            )
            .outerjoin(User, User.user_id == AuditEventModel.actor_id)
        )
        if org_id:
            stmt = stmt.where(AuditEventModel.org_id == org_id)
        stmt = stmt.order_by(AuditEventModel.seq.desc()).limit(limit)
        rows = (await session.execute(stmt)).all()
        return [
            {
                "seq": ev.seq,
                "ts": ev.ts.isoformat(),
                "actor_id": str(ev.actor_id) if ev.actor_id else None,
                "actor_email": actor_email or "system@enclave",
                "action": ev.action,
                "target_type": ev.target_type,
                "target_id": ev.target_id,
                "outcome": ev.outcome,
                "reason": ev.reason,
                "prev_hash": ev.prev_hash,
                "event_hash": ev.event_hash,
                "details": ev.details,
            }
            for ev, actor_email in rows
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


@router.get("/export")
async def export_audit_trail(org_id: UUID | None = None, format: str = "csv"):
    """Export complete tamper-evident audit ledger for regulatory inspection (FDA 21 CFR Part 11 / CDSCO)."""
    import csv
    import io
    import json
    from datetime import datetime, timezone
    from fastapi.responses import Response

    factory = get_admin_session_factory()
    async with factory() as session:
        stmt = (
            select(
                AuditEventModel,
                User.email.label("actor_email"),
            )
            .outerjoin(User, User.user_id == AuditEventModel.actor_id)
            .order_by(AuditEventModel.seq.asc())
        )
        if org_id:
            stmt = stmt.where(AuditEventModel.org_id == org_id)

        rows = (await session.execute(stmt)).all()
        now_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ")

        if format.lower() == "json":
            data = [
                {
                    "seq": ev.seq,
                    "ts": ev.ts.isoformat(),
                    "actor_id": str(ev.actor_id) if ev.actor_id else None,
                    "actor_email": actor_email or "system@enclave",
                    "action": ev.action,
                    "target_type": ev.target_type,
                    "target_id": ev.target_id,
                    "outcome": ev.outcome,
                    "reason": ev.reason,
                    "prev_hash": ev.prev_hash,
                    "event_hash": ev.event_hash,
                    "details": ev.details,
                }
                for ev, actor_email in rows
            ]
            content = json.dumps(data, indent=2)
            return Response(
                content=content,
                media_type="application/json",
                headers={
                    "Content-Disposition": f'attachment; filename="regulatory_audit_ledger_{now_str}.json"'
                },
            )
        else:
            # Default to standard regulatory CSV
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow([
                "Sequence",
                "Timestamp (UTC)",
                "Actor Email",
                "Action",
                "Target Type",
                "Target ID",
                "Outcome",
                "Previous Hash (SHA-256)",
                "Event Hash (SHA-256)",
                "Details / Signature Context",
            ])
            for ev, actor_email in rows:
                writer.writerow([
                    ev.seq,
                    ev.ts.isoformat(),
                    actor_email or "system@enclave",
                    ev.action,
                    ev.target_type,
                    ev.target_id,
                    ev.outcome,
                    ev.prev_hash,
                    ev.event_hash,
                    json.dumps(ev.details or {}),
                ])
            return Response(
                content=out.getvalue(),
                media_type="text/csv",
                headers={
                    "Content-Disposition": f'attachment; filename="regulatory_audit_ledger_{now_str}.csv"'
                },
            )

