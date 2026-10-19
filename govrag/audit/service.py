"""Audit service providing audit log functions for operations and authorization decisions."""

from typing import Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from govrag.audit.chain import AuditEvent, write_audit_entry


class AuditService:
    """High-level audit logger for authorization, retrieval, release, and admin actions."""

    @staticmethod
    async def log_pre_auth_decision(
        session: AsyncSession,
        actor_id: UUID,
        org_id: UUID,
        request_id: UUID,
        authorized_kbs: list[UUID],
        denied_kbs: list[UUID],
    ) -> None:
        event = AuditEvent(
            org_id=org_id,
            actor_id=actor_id,
            request_id=request_id,
            action="pre_auth.evaluate",
            target_type="kbs",
            target_id=f"count:{len(authorized_kbs)}",
            outcome="ALLOW" if authorized_kbs else "DENY",
            details={
                "authorized_kbs": [str(k) for k in authorized_kbs],
                "denied_kbs": [str(k) for k in denied_kbs],
            },
        )
        await write_audit_entry(session, event)

    @staticmethod
    async def log_release_decision(
        session: AsyncSession,
        actor_id: UUID,
        org_id: UUID,
        request_id: UUID,
        outcome: str,  # 'ALLOW' or 'WITHHELD'
        reason: str | None,
        evidence_counts: dict[str, int],
        cited_kbs: list[UUID],
    ) -> None:
        event = AuditEvent(
            org_id=org_id,
            actor_id=actor_id,
            request_id=request_id,
            action="response.release_decision",
            target_type="query_response",
            target_id=str(request_id),
            outcome=outcome,
            reason=reason,
            details={
                "evidence_counts": evidence_counts,
                "cited_kbs": [str(k) for k in cited_kbs],
            },
        )
        await write_audit_entry(session, event)

    @staticmethod
    async def log_lifecycle_event(
        session: AsyncSession,
        actor_id: UUID,
        org_id: UUID,
        action: str,  # e.g., 'kb.provision', 'kb.delete', 'grant.revoke'
        target_type: str,
        target_id: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        event = AuditEvent(
            org_id=org_id,
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            outcome="ALLOW",
            details=details,
        )
        await write_audit_entry(session, event)
