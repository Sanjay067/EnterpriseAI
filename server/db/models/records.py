"""Structured records sub-KB models."""

import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import (
    DateTime,
    ForeignKeyConstraint,
    Index,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ENUM
from sqlalchemy.orm import Mapped, mapped_column

from server.db.models.base import Base
from server.db.models.enums import LifecycleStatus, SubKBType

lifecycle_enum = ENUM(
    LifecycleStatus,
    name="lifecycle_status",
    create_type=False,
    values_callable=lambda x: [e.value for e in x],
)

sub_kb_type_enum = ENUM(
    SubKBType,
    name="sub_kb_type",
    create_type=False,
    values_callable=lambda x: [e.value for e in x],
)


class StructuredRecord(Base):
    __tablename__ = "structured_records"
    __table_args__ = (
        ForeignKeyConstraint(
            ["sub_kb_id", "kb_id", "sub_type"],
            ["sub_kbs.sub_kb_id", "sub_kbs.kb_id", "sub_kbs.type"],
            ondelete="RESTRICT",
            name="fk_records_sub_kb",
        ),
        Index("idx_records_kb_entity", "kb_id", "entity_type", "status"),
        Index("idx_records_attributes", "attributes", postgresql_using="gin"),
    )

    record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sub_kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sub_type: Mapped[SubKBType] = mapped_column(
        sub_kb_type_enum, nullable=False, default=SubKBType.STRUCTURED_RECORDS
    )
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    identifier: Mapped[str] = mapped_column(Text, nullable=False)
    attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    status: Mapped[LifecycleStatus] = mapped_column(
        lifecycle_enum, nullable=False, default=LifecycleStatus.ACTIVE
    )
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
