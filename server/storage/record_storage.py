"""Structured records storage adapter (CSV, JSON) into relational JSONB with GIN indexing."""

import csv
import io
import json
from typing import Any
from uuid import UUID, uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.audit.service import AuditService
from server.db.models.enums import LifecycleStatus, SubKBType
from server.db.models.kb import SubKB
from server.db.models.records import StructuredRecord
from server.storage.base import IngestionResult, StorageAdapter


class RecordStorageAdapter(StorageAdapter):
    """Adapter for structured enterprise records (batch logs, equipment specs, formulation recipes)."""

    @staticmethod
    def parse_payload(payload: Any, filename: str = "") -> list[dict[str, Any]]:
        """Parse raw CSV/JSON payload into normalized record dictionaries."""
        records: list[dict[str, Any]] = []

        if isinstance(payload, bytes):
            text_data = payload.decode("utf-8", errors="replace").strip()
            if filename.lower().endswith(".json") or (text_data.startswith("{") or text_data.startswith("[")):
                parsed = json.loads(text_data)
                if isinstance(parsed, list):
                    records = parsed
                elif isinstance(parsed, dict):
                    records = [parsed]
            else:
                # Treat as CSV
                reader = csv.DictReader(io.StringIO(text_data))
                for row in reader:
                    records.append(dict(row))
        elif isinstance(payload, str):
            text_data = payload.strip()
            if text_data.startswith("{") or text_data.startswith("["):
                parsed = json.loads(text_data)
                if isinstance(parsed, list):
                    records = parsed
                elif isinstance(parsed, dict):
                    records = [parsed]
            else:
                reader = csv.DictReader(io.StringIO(text_data))
                for row in reader:
                    records.append(dict(row))
        elif isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict):
            records = [payload]

        return records

    async def ingest(
        self,
        session: AsyncSession,
        kb_id: UUID,
        org_id: UUID,
        actor_id: UUID,
        payload: Any,
        **kwargs: Any,
    ) -> IngestionResult:
        """Ingest structured records into the JSONB-GIN indexed structured records sub-store."""
        filename = kwargs.get("filename", "records.csv")
        default_entity_type = kwargs.get("entity_type", "batch_record")

        raw_records = self.parse_payload(payload, filename)
        if not raw_records:
            raise ValueError("No valid structured records found in payload.")

        # Find structured records sub_kb for this KB
        sub_kb = (
            await session.execute(
                select(SubKB).where(SubKB.kb_id == kb_id, SubKB.type == SubKBType.STRUCTURED_RECORDS)
            )
        ).scalar_one_or_none()

        if not sub_kb:
            raise ValueError(f"Structured records sub-store not provisioned for KB {kb_id}")

        created_records: list[StructuredRecord] = []
        for row in raw_records:
            # Extract or derive identifier and entity type
            entity_type = row.pop("entity_type", None) or kwargs.get("entity_type") or default_entity_type
            identifier = (
                row.pop("identifier", None)
                or row.pop("id", None)
                or row.pop("batch_number", None)
                or row.pop("equipment_id", None)
                or f"REC-{uuid4().hex[:8].upper()}"
            )

            record = StructuredRecord(
                record_id=uuid4(),
                sub_kb_id=sub_kb.sub_kb_id,
                kb_id=kb_id,
                sub_type=SubKBType.STRUCTURED_RECORDS,
                entity_type=str(entity_type),
                identifier=str(identifier),
                attributes=row,
                status=LifecycleStatus.ACTIVE,
                created_by=actor_id,
            )
            session.add(record)
            created_records.append(record)

        # Audit event
        await AuditService.log_lifecycle_event(
            session=session,
            actor_id=actor_id,
            org_id=org_id,
            action="records.ingest",
            target_type="structured_records",
            target_id=str(kb_id),
            details={
                "count": len(created_records),
                "entity_type": default_entity_type,
                "identifiers": [r.identifier for r in created_records[:5]],
            },
        )

        return IngestionResult(
            success=True,
            data_plane="structured_records",
            kb_id=kb_id,
            count=len(created_records),
            status="active",
            details={
                "count": len(created_records),
                "sub_kb_id": str(sub_kb.sub_kb_id),
                "sample_identifiers": [r.identifier for r in created_records[:5]],
            },
            message=f"Successfully ingested {len(created_records)} structured records.",
        )
