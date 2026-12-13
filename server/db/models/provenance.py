"""Provenance models tracking source lineage of derived knowledge items."""

import uuid
from datetime import datetime
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import Mapped, mapped_column

from server.db.models.base import Base
from server.db.models.enums import SubKBType

sub_kb_type_enum = ENUM(
    SubKBType,
    name="sub_kb_type",
    create_type=False,
    values_callable=lambda x: [e.value for e in x],
)


class Provenance(Base):
    __tablename__ = "provenance"
    __table_args__ = (
        UniqueConstraint(
            "derived_version_id",
            "source_id",
            "source_type",
            name="uq_provenance_derived_source",
        ),
        ForeignKeyConstraint(
            ["derived_version_id", "derived_block_id_fk"],
            ["versions.version_id", "versions.block_id"],
            ondelete="CASCADE",
            name="fk_provenance_derived_version_block",
        ),
        CheckConstraint("derived_block_id = derived_block_id_fk", name="chk_provenance_derived_block"),
    )

    provenance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    derived_block_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("blocks.block_id", ondelete="CASCADE"),
        nullable=False,
    )
    derived_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    derived_block_id_fk: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    source_type: Mapped[SubKBType] = mapped_column(sub_kb_type_enum, nullable=False)
    source_kb_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("kbs.kb_id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    source_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
