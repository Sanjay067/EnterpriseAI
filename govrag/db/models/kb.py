"""Knowledge Base and Sub-KB models."""

import uuid
from datetime import datetime
from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Text,
    UniqueConstraint,
    BigInteger,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import relationship, Mapped, mapped_column

from govrag.db.models.base import Base
from govrag.db.models.enums import LifecycleStatus, SubKBType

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


class KnowledgeBase(Base):
    __tablename__ = "kbs"
    __table_args__ = (
        UniqueConstraint("kb_id", "org_id", name="uq_kbs_kb_id_org_id"),
        ForeignKeyConstraint(
            ["created_by", "org_id"],
            ["users.user_id", "users.org_id"],
            name="fk_kbs_created_by_org",
        ),
    )

    kb_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.org_id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[LifecycleStatus] = mapped_column(
        lifecycle_enum, nullable=False, default=LifecycleStatus.ACTIVE
    )
    auth_epoch: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    organization = relationship("Organization", back_populates="kbs")
    sub_kbs = relationship("SubKB", back_populates="kb", cascade="all, delete-orphan")


class SubKB(Base):
    __tablename__ = "sub_kbs"
    __table_args__ = (
        UniqueConstraint("sub_kb_id", "kb_id", name="uq_sub_kbs_sub_kb_id_kb_id"),
        UniqueConstraint("sub_kb_id", "kb_id", "type", name="uq_sub_kbs_sub_kb_id_kb_id_type"),
        UniqueConstraint("kb_id", "type", name="uq_sub_kbs_kb_id_type"),
        ForeignKeyConstraint(
            ["kb_id", "org_id"],
            ["kbs.kb_id", "kbs.org_id"],
            ondelete="RESTRICT",
            name="fk_sub_kbs_kb_org",
        ),
    )

    sub_kb_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    type: Mapped[SubKBType] = mapped_column(sub_kb_type_enum, nullable=False)
    status: Mapped[LifecycleStatus] = mapped_column(
        lifecycle_enum, nullable=False, default=LifecycleStatus.ACTIVE
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    kb = relationship("KnowledgeBase", back_populates="sub_kbs")
