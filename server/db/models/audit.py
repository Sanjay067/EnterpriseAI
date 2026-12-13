"""Audit trail and tamper-evident cryptographic hash chain models."""

import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Integer,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from server.db.models.base import Base


class AuditChainHead(Base):
    __tablename__ = "audit_chain_head"
    __table_args__ = (
        CheckConstraint("lock_id = 1", name="chk_audit_chain_head_singleton"),
    )

    lock_id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    current_seq: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    current_hash: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="0000000000000000000000000000000000000000000000000000000000000000",
    )


class AuditEventModel(Base):
    __tablename__ = "audit_events"

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    seq: Mapped[int] = mapped_column(BigInteger, nullable=False, unique=True)
    ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    target_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)  # 'ALLOW', 'DENY', 'WITHHELD', 'ERROR'
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    prev_hash: Mapped[str] = mapped_column(Text, nullable=False)
    event_hash: Mapped[str] = mapped_column(Text, nullable=False)


class AuditCheckpoint(Base):
    __tablename__ = "audit_checkpoints"

    seq: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    event_hash: Mapped[str] = mapped_column(Text, nullable=False)
    signed_by: Mapped[str] = mapped_column(Text, nullable=False)
    signature: Mapped[str] = mapped_column(Text, nullable=False)
    written_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
