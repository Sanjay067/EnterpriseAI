"""Role-Based Access Control (RBAC) constants and structures."""

from enum import Enum


class PermissionCode(str, Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    APPROVE = "approve"
    MANAGE_ACCESS = "manage_access"
