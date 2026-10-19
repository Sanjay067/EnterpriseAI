"""Provenance service with source integrity and lifecycle validation."""

from dataclasses import dataclass
from uuid import UUID
from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from govrag.db.models.document import Block, Version
from govrag.db.models.enums import LifecycleStatus, SubKBType, VersionStatus
from govrag.db.models.provenance import Provenance
from govrag.db.models.records import StructuredRecord
from govrag.db.models.transactions import TransactionLog


class ProvenanceIntegrityError(Exception):
    """Raised when provenance source validation fails."""
    pass


@dataclass(frozen=True)
class ProvenanceSource:
    source_type: SubKBType
    source_kb_id: UUID
    source_id: UUID
    source_version_id: UUID | None = None


class ProvenanceService:
    """Validates source existence, KB ownership, and approval state before recording lineage."""

    SOURCE_TABLE_MAP = {
        SubKBType.DOCUMENT: (Block, "block_id"),
        SubKBType.STRUCTURED_RECORDS: (StructuredRecord, "record_id"),
        SubKBType.TRANSACTION_LOGS: (TransactionLog, "event_id"),
    }

    async def record_provenance(
        self,
        session: AsyncSession,
        derived_block_id: UUID,
        derived_version_id: UUID,
        sources: list[ProvenanceSource],
    ) -> None:
        """Validate sources and record provenance records atomically within session."""
        for src in sources:
            model_cls, pk_attr = self.SOURCE_TABLE_MAP[src.source_type]
            pk_col = getattr(model_cls, pk_attr)

            # 1. Verify source exists, belongs to source_kb_id, and is active
            stmt = (
                select(pk_col)
                .where(pk_col == src.source_id)
                .where(model_cls.kb_id == src.source_kb_id)
                .where(model_cls.status == LifecycleStatus.ACTIVE)
            )
            exists = (await session.execute(stmt)).scalar_one_or_none()
            if not exists:
                raise ProvenanceIntegrityError(
                    f"Source {src.source_id} not found in KB {src.source_kb_id} "
                    f"or is not active"
                )

            # 2. For document sub-KBs: verify source version belongs to block and is approved
            if src.source_type == SubKBType.DOCUMENT and src.source_version_id:
                stmt_v = (
                    select(Version.version_id)
                    .where(Version.version_id == src.source_version_id)
                    .where(Version.block_id == src.source_id)
                    .where(Version.status == VersionStatus.APPROVED)
                )
                version_valid = (await session.execute(stmt_v)).scalar_one_or_none()
                if not version_valid:
                    raise ProvenanceIntegrityError(
                        f"Version {src.source_version_id} does not belong to "
                        f"block {src.source_id} or is not approved"
                    )

            # 3. Insert validated provenance link
            stmt_insert = insert(Provenance).values(
                derived_block_id=derived_block_id,
                derived_version_id=derived_version_id,
                derived_block_id_fk=derived_block_id,
                source_type=src.source_type,
                source_kb_id=src.source_kb_id,
                source_id=src.source_id,
                source_version_id=src.source_version_id,
            )
            await session.execute(stmt_insert)
