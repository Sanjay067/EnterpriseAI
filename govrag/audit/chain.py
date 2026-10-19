"""Tamper-evident audit chain writer with serialized head locking."""

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from govrag.db.models.audit import AuditChainHead, AuditEventModel


@dataclass
class AuditEvent:
    org_id: UUID
    action: str
    outcome: str  # 'ALLOW', 'DENY', 'WITHHELD', 'ERROR'
    actor_id: UUID | None = None
    request_id: UUID | None = None
    target_type: str | None = None
    target_id: str | None = None
    reason: str | None = None
    details: dict[str, Any] | None = None
    ts: datetime = datetime.now(timezone.utc)


async def write_audit_entry(
    session: AsyncSession,
    event: AuditEvent,
) -> AuditEventModel:
    """Must be called inside an active transaction.
    Serializes chain writes via row-level lock on audit_chain_head.
    """
    # 1. Acquire exclusive row lock on audit_chain_head (lock_id=1)
    stmt_lock = (
        select(AuditChainHead)
        .where(AuditChainHead.lock_id == 1)
        .with_for_update()
    )
    head_res = await session.execute(stmt_lock)
    head_row = head_res.scalar_one()

    new_seq = head_row.current_seq + 1
    prev_hash = head_row.current_hash

    # 2. Compute deterministic canonical SHA-256 hash
    canonical_dict = {
        "seq": new_seq,
        "prev_hash": prev_hash,
        "actor_id": str(event.actor_id) if event.actor_id else None,
        "action": event.action,
        "target_type": event.target_type,
        "target_id": event.target_id,
        "outcome": event.outcome,
        "ts": event.ts.isoformat(),
    }
    canonical_json = json.dumps(canonical_dict, sort_keys=True)
    event_hash = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    # 3. Insert event into audit_events
    stmt_insert = (
        insert(AuditEventModel)
        .values(
            seq=new_seq,
            prev_hash=prev_hash,
            event_hash=event_hash,
            ts=event.ts,
            request_id=event.request_id,
            actor_id=event.actor_id,
            org_id=event.org_id,
            action=event.action,
            target_type=event.target_type,
            target_id=event.target_id,
            outcome=event.outcome,
            reason=event.reason,
            details=event.details,
        )
        .returning(AuditEventModel)
    )
    result = await session.execute(stmt_insert)
    inserted_event = result.scalar_one()

    # 4. Update audit_chain_head to reflect new head in the same transaction
    head_row.current_seq = new_seq
    head_row.current_hash = event_hash

    return inserted_event
