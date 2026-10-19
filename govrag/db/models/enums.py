"""Database enums for GovRAG models."""

import enum


class SubKBType(str, enum.Enum):
    DOCUMENT = "document"
    STRUCTURED_RECORDS = "structured_records"
    TRANSACTION_LOGS = "transaction_logs"


class LifecycleStatus(str, enum.Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class VersionStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVING = "approving"
    APPROVED = "approved"
    SUPERSEDED = "superseded"
    REJECTED = "rejected"
