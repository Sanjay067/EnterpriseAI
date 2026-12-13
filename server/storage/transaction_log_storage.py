"""Transaction logs storage adapter for append-only transaction and audit records."""

import csv
from datetime import datetime, timezone
import io
import json
from typing import Any
from uuid import UUID, uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.audit.service import AuditService
from server.db.models.enums import LifecycleStatus, SubKBType
from server.db.models.kb import SubKB
from server.db.models.transactions import TransactionLog
from server.storage.base import IngestionResult, StorageAdapter


class TransactionLogStorageAdapter(StorageAdapter):
    """Adapter for immutable event logs, electronic signatures, and transaction trails."""

    @staticmethod
    def parse_payload(payload: Any, filename: str = "") -> list[dict[str, Any]]:
        """Parse raw CSV or JSON transaction records."""
        events: list[dict[str, Any]] = []

        if isinstance(payload, bytes):
            text_data = payload.decode("utf-8", errors="replace").strip()
            if filename.lower().endswith(".json") or (text_data.startswith("{") or text_data.startswith("[")):
                parsed = json.loads(text_data)
                events = parsed if isinstance(parsed, list) else [parsed]
            else:
                reader = csv.DictReader(io.StringIO(text_data))
                for row in reader:
                    events.append(dict(row))
        elif isinstance(payload, str):
            text_data = payload.strip()
            if text_data.startswith("{") or text_data.startswith("["):
                parsed = json.loads(text_data)
                events = parsed if isinstance(parsed, list) else [parsed]
            else:
                reader = csv.DictReader(io.StringIO(text_data))
                for row in reader:
                    events.append(dict(row))
        elif isinstance(payload, list):
            events = payload
        elif isinstance(payload, dict):
            events = [payload]

        return events

    async def ingest(
        self,
        session: AsyncSession,
        kb_id: UUID,
        org_id: UUID,
        actor_id: UUID,
        payload: Any,
        **kwargs: Any,
    ) -> IngestionResult:
        """Ingest append-only transaction logs."""
        filename = kwargs.get("filename", "transactions.json")
        raw_events = self.parse_payload(payload, filename)
        if not raw_events:
            raise ValueError("No valid transaction log events found in payload.")

        # Find transaction_logs sub_kb for this KB
        sub_kb = (
            await session.execute(
                select(SubKB).where(SubKB.kb_id == kb_id, SubKB.type == SubKBType.TRANSACTION_LOGS)
            )
        ).scalar_one_or_none()

        if not sub_kb:
            raise ValueError(f"Transaction logs sub-store not provisioned for KB {kb_id}")

        created_logs: list[TransactionLog] = []
        now_utc = datetime.now(timezone.utc)

        for ev in raw_events:
            event_type = ev.pop("event_type", None) or ev.pop("action", None) or kwargs.get("event_type") or "TRANSACTION"
            actor = ev.pop("actor", None) or ev.pop("actor_identifier", None) or ev.pop("user", None) or "SYSTEM"
            target = ev.pop("target", None) or ev.pop("target_identifier", None) or ev.pop("item", None) or f"TX-{uuid4().hex[:6].upper()}"

            occurred_raw = ev.pop("occurred_at", None) or ev.pop("timestamp", None)
            if occurred_raw:
                try:
                    occurred_at = datetime.fromisoformat(str(occurred_raw).replace("Z", "+00:00"))
                except Exception:
                    occurred_at = now_utc
            else:
                occurred_at = now_utc

            log_entry = TransactionLog(
                event_id=uuid4(),
                sub_kb_id=sub_kb.sub_kb_id,
                kb_id=kb_id,
                sub_type=SubKBType.TRANSACTION_LOGS,
                event_type=str(event_type),
                actor_identifier=str(actor),
                target_identifier=str(target),
                event_payload=ev,
                status=LifecycleStatus.ACTIVE,
                occurred_at=occurred_at,
            )
            session.add(log_entry)
            created_logs.append(log_entry)

        # Audit event
        await AuditService.log_lifecycle_event(
            session=session,
            actor_id=actor_id,
            org_id=org_id,
            action="transactions.ingest",
            target_type="transaction_logs",
            target_id=str(kb_id),
            details={
                "count": len(created_logs),
                "event_types": list(set(l.event_type for l in created_logs)),
            },
        )

        return IngestionResult(
            success=True,
            data_plane="transaction_logs",
            kb_id=kb_id,
            count=len(created_logs),
            status="active",
            details={
                "count": len(created_logs),
                "sub_kb_id": str(sub_kb.sub_kb_id),
                "event_types": list(set(l.event_type for l in created_logs)),
            },
            message=f"Successfully recorded {len(created_logs)} transaction log events.",
        )
