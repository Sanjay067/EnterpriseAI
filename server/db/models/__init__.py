"""GovRAG ORM models registry."""

from server.db.models.base import Base
from server.db.models.enums import LifecycleStatus, SubKBType, VersionStatus
from server.db.models.auth import (
    Organization,
    User,
    Role,
    Permission,
    RolePermission,
    UserRole,
    KBRoleGrant,
)
from server.db.models.kb import KnowledgeBase, SubKB
from server.db.models.document import Block, Version, Chunk
from server.db.models.records import StructuredRecord
from server.db.models.transactions import TransactionLog
from server.db.models.provenance import Provenance
from server.db.models.audit import AuditChainHead, AuditEventModel, AuditCheckpoint

__all__ = [
    "Base",
    "LifecycleStatus",
    "SubKBType",
    "VersionStatus",
    "Organization",
    "User",
    "Role",
    "Permission",
    "RolePermission",
    "UserRole",
    "KBRoleGrant",
    "KnowledgeBase",
    "SubKB",
    "Block",
    "Version",
    "Chunk",
    "StructuredRecord",
    "TransactionLog",
    "Provenance",
    "AuditChainHead",
    "AuditEventModel",
    "AuditCheckpoint",
]
