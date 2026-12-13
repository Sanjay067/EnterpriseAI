"""Authentication and authorization models."""

import uuid
from datetime import datetime
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    BigInteger,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import relationship, Mapped, mapped_column

from server.db.models.base import Base
from server.db.models.enums import LifecycleStatus

lifecycle_enum = ENUM(
    LifecycleStatus,
    name="lifecycle_status",
    create_type=False,
    values_callable=lambda x: [e.value for e in x],
)


class Organization(Base):
    __tablename__ = "organizations"

    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[LifecycleStatus] = mapped_column(
        lifecycle_enum, nullable=False, default=LifecycleStatus.ACTIVE
    )
    org_auth_epoch: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    roles = relationship("Role", back_populates="organization", cascade="all, delete-orphan")
    kbs = relationship("KnowledgeBase", back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("user_id", "org_id", name="uq_users_user_id_org_id"),
        UniqueConstraint("org_id", "email", name="uq_users_org_id_email"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.org_id", ondelete="RESTRICT"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    is_org_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[LifecycleStatus] = mapped_column(
        lifecycle_enum, nullable=False, default=LifecycleStatus.ACTIVE
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    organization = relationship("Organization", back_populates="users")
    user_roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (
        UniqueConstraint("role_id", "org_id", name="uq_roles_role_id_org_id"),
        UniqueConstraint("org_id", "name", name="uq_roles_org_id_name"),
    )

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.org_id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    access_key: Mapped[str | None] = mapped_column(Text, nullable=True)

    organization = relationship("Organization", back_populates="roles")
    role_permissions = relationship("RolePermission", back_populates="role", cascade="all, delete-orphan")


class Permission(Base):
    __tablename__ = "permissions"

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["role_id", "org_id"],
            ["roles.role_id", "roles.org_id"],
            ondelete="CASCADE",
            name="fk_role_permissions_role_org",
        ),
    )

    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    permission_code: Mapped[str] = mapped_column(
        Text, ForeignKey("permissions.code", ondelete="CASCADE"), primary_key=True
    )
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    role = relationship("Role", back_populates="role_permissions")


class UserRole(Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "org_id"],
            ["users.user_id", "users.org_id"],
            ondelete="CASCADE",
            name="fk_user_roles_user_org",
        ),
        ForeignKeyConstraint(
            ["role_id", "org_id"],
            ["roles.role_id", "roles.org_id"],
            ondelete="CASCADE",
            name="fk_user_roles_role_org",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    user = relationship("User", back_populates="user_roles")
    role = relationship("Role", overlaps="user,user_roles")


class KBRoleGrant(Base):
    __tablename__ = "kb_role_grants"
    __table_args__ = (
        UniqueConstraint("kb_id", "role_id", "permission_code", name="uq_kb_role_grants"),
        ForeignKeyConstraint(
            ["kb_id", "org_id"],
            ["kbs.kb_id", "kbs.org_id"],
            ondelete="CASCADE",
            name="fk_kb_role_grants_kb_org",
        ),
        ForeignKeyConstraint(
            ["role_id", "org_id"],
            ["roles.role_id", "roles.org_id"],
            ondelete="CASCADE",
            name="fk_kb_role_grants_role_org",
        ),
        ForeignKeyConstraint(
            ["granted_by", "org_id"],
            ["users.user_id", "users.org_id"],
            name="fk_kb_role_grants_granted_by_org",
        ),
    )

    grant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    kb_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    permission_code: Mapped[str] = mapped_column(
        Text, ForeignKey("permissions.code", ondelete="CASCADE"), nullable=False
    )
    direct_push: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    granted_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
