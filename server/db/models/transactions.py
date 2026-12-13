"""Transaction logs sub-KB models."""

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


class TransactionLog(Base):
    __tablename__ = "transaction_logs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["sub_kb_id", "kb_id", "sub_type"],
            ["sub_kbs.sub_kb_id", "sub_kbs.kb_id", "sub_kbs.type"],
            ondelete="RESTRICT",
            name="fk_txlogs_sub_kb",
        ),
        Index("idx_logs_occurred", "kb_id", "occurred_at"),
        Index("idx_logs_event_type", "kb_id", "event_type", "status"),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sub_kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sub_type: Mapped[SubKBType] = mapped_column(
        sub_kb_type_enum, nullable=False, default=SubKBType.TRANSACTION_LOGS
    )
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_identifier: Mapped[str] = mapped_column(Text, nullable=False)
    target_identifier: Mapped[str] = mapped_column(Text, nullable=False)
    event_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    status: Mapped[LifecycleStatus] = mapped_column(
        lifecycle_enum, nullable=False, default=LifecycleStatus.ACTIVE
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
