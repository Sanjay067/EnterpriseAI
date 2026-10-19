"""Document Sub-KB models: blocks, versions, and chunks."""

import uuid
from datetime import datetime
from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import relationship, Mapped, mapped_column

from govrag.db.models.base import Base
from govrag.db.models.enums import LifecycleStatus, SubKBType, VersionStatus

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

version_status_enum = ENUM(
    VersionStatus,
    name="version_status",
    create_type=False,
    values_callable=lambda x: [e.value for e in x],
)


class Block(Base):
    __tablename__ = "blocks"
    __table_args__ = (
        UniqueConstraint("block_id", "kb_id", name="uq_blocks_block_id_kb_id"),
        ForeignKeyConstraint(
            ["sub_kb_id", "kb_id", "sub_type"],
            ["sub_kbs.sub_kb_id", "sub_kbs.kb_id", "sub_kbs.type"],
            ondelete="RESTRICT",
            name="fk_blocks_sub_kb",
        ),
        ForeignKeyConstraint(
            ["current_version_id", "block_id"],
            ["versions.version_id", "versions.block_id"],
            name="fk_blocks_current_version",
            deferrable=True,
            initially="DEFERRED",
        ),
    )

    block_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sub_kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sub_type: Mapped[SubKBType] = mapped_column(
        sub_kb_type_enum, nullable=False, default=SubKBType.DOCUMENT
    )
    type: Mapped[str] = mapped_column(Text, nullable=False)  # 'policy', 'syllabus', 'exam_paper', 'derived_memory'
    status: Mapped[LifecycleStatus] = mapped_column(
        lifecycle_enum, nullable=False, default=LifecycleStatus.ACTIVE
    )
    current_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    versions = relationship(
        "Version",
        foreign_keys="[Version.block_id]",
        back_populates="block",
        cascade="all, delete-orphan",
    )


class Version(Base):
    __tablename__ = "versions"
    __table_args__ = (
        UniqueConstraint("block_id", "version_no", name="uq_versions_block_version_no"),
        UniqueConstraint("version_id", "block_id", name="uq_versions_version_id_block_id"),
    )

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    block_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("blocks.block_id", ondelete="RESTRICT"),
        nullable=False,
    )
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    base_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("versions.version_id"), nullable=True
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(Text, nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    status: Mapped[VersionStatus] = mapped_column(
        version_status_enum, nullable=False, default=VersionStatus.PENDING
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    direct_push: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    block = relationship("Block", foreign_keys=[block_id], back_populates="versions")
    chunks = relationship("Chunk", back_populates="version", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("version_id", "chunk_no", name="uq_chunks_version_chunk_no"),
        ForeignKeyConstraint(
            ["version_id", "block_id"],
            ["versions.version_id", "versions.block_id"],
            ondelete="RESTRICT",
            name="fk_chunks_version_block",
        ),
        ForeignKeyConstraint(
            ["sub_kb_id", "kb_id"],
            ["sub_kbs.sub_kb_id", "sub_kbs.kb_id"],
            ondelete="RESTRICT",
            name="fk_chunks_sub_kb",
        ),
    )

    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    block_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sub_kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    chunk_no: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding = mapped_column(Vector(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    version = relationship("Version", back_populates="chunks")
