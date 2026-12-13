"""Authorization Oracle.

Reference implementation of the authorization rule used for differential testing,
invariants, and ground-truth verification.
"""

from dataclasses import dataclass
from typing import Set, Tuple
from uuid import UUID


@dataclass(frozen=True)
class UserContext:
    user_id: UUID
    org_id: UUID
    is_org_admin: bool
    status: str
    org_status: str


@dataclass(frozen=True)
class KBContext:
    kb_id: UUID
    org_id: UUID
    status: str


class AuthorizationOracle:
    """Independent mathematical reference implementation of CanPerform."""

    @staticmethod
    def can_perform(
        user: UserContext,
        kb: KBContext,
        op: str,
        user_roles: Set[UUID],
        role_capabilities: Set[Tuple[UUID, str]],  # (role_id, op)
        kb_grants: Set[Tuple[UUID, UUID, str]],     # (kb_id, role_id, op)
    ) -> bool:
        # Check active states
        if user.status != "active" or user.org_status != "active":
            return False
        if kb.status != "active" or kb.org_id != user.org_id:
            return False

        # Admin branch
        if user.is_org_admin:
            return True

        # Standard branch
        for role_id in user_roles:
            has_capability = (role_id, op) in role_capabilities
            has_grant = (kb.kb_id, role_id, op) in kb_grants
            if has_capability and has_grant:
                return True

        return False
