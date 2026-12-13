"""GovRAG Policy Engine.

Enforces the formal authorization rule defined in Section 2 of the Master Plan:
  CanPerform(u, kb, op) <=>
    1. Admin branch:
       u.is_org_admin AND u.status == 'active' AND org(u).status == 'active'
       AND kb.org_id == org(u) AND kb.status == 'active'
    2. Standard branch:
       u.status == 'active' AND org(u).status == 'active'
       AND kb.status == 'active' AND kb.org_id == org(u)
       AND exists active role r in ActiveRoles(u):
           (r, op) in RoleCapabilities AND (kb, r, op) in KBGrants
    3. False otherwise
"""

import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.db.models.auth import (
    Organization,
    User,
    UserRole,
    RolePermission,
    KBRoleGrant,
)
from server.db.models.kb import KnowledgeBase
from server.db.models.enums import LifecycleStatus


class PolicyEngine:
    """Async policy evaluator directly querying authorization state."""

    @staticmethod
    async def can_perform(
        session: AsyncSession,
        user_id: uuid.UUID,
        kb_id: uuid.UUID,
        permission_code: str,
    ) -> bool:
        """Evaluate if user_id can perform permission_code on kb_id."""

        # 1. Fetch user and organization status
        stmt_user = (
            select(
                User.user_id,
                User.org_id,
                User.is_org_admin,
                User.status.label("user_status"),
                Organization.status.label("org_status"),
            )
            .join(Organization, Organization.org_id == User.org_id)
            .where(User.user_id == user_id)
        )
        user_row = (await session.execute(stmt_user)).one_or_none()
        if not user_row:
            return False

        if (
            user_row.user_status != LifecycleStatus.ACTIVE
            or user_row.org_status != LifecycleStatus.ACTIVE
        ):
            return False

        # 2. Fetch KB details
        stmt_kb = select(KnowledgeBase.kb_id, KnowledgeBase.org_id, KnowledgeBase.status).where(
            KnowledgeBase.kb_id == kb_id
        )
        kb_row = (await session.execute(stmt_kb)).one_or_none()
        if not kb_row:
            return False

        # Target KB must belong to the user's organization and be active
        if kb_row.org_id != user_row.org_id or kb_row.status != LifecycleStatus.ACTIVE:
            return False

        # 3. Check Admin branch
        if user_row.is_org_admin:
            return True

        # 4. Standard branch:
        # User has an active role that has permission_code in role_permissions
        # AND that role has an active grant on this KB for the same permission_code
        stmt_grant = (
            select(KBRoleGrant.grant_id)
            .join(
                UserRole,
                (UserRole.role_id == KBRoleGrant.role_id)
                & (UserRole.org_id == user_row.org_id)
                & (UserRole.user_id == user_id),
            )
            .join(
                RolePermission,
                (RolePermission.role_id == KBRoleGrant.role_id)
                & (RolePermission.org_id == user_row.org_id)
                & (RolePermission.permission_code == permission_code),
            )
            .where(
                (KBRoleGrant.kb_id == kb_id)
                & (KBRoleGrant.org_id == user_row.org_id)
                & (KBRoleGrant.permission_code == permission_code)
            )
        )
        grant_result = (await session.execute(stmt_grant)).scalars().first()
        return grant_result is not None

    @staticmethod
    async def get_authorized_kbs(
        session: AsyncSession,
        user_id: uuid.UUID,
        permission_code: str = "read",
    ) -> list[uuid.UUID]:
        """Pre-authorization gate: returns all active KB IDs the user is authorized to access."""

        stmt_user = (
            select(
                User.user_id,
                User.org_id,
                User.is_org_admin,
                User.status.label("user_status"),
                Organization.status.label("org_status"),
            )
            .join(Organization, Organization.org_id == User.org_id)
            .where(User.user_id == user_id)
        )
        user_row = (await session.execute(stmt_user)).one_or_none()
        if (
            not user_row
            or user_row.user_status != LifecycleStatus.ACTIVE
            or user_row.org_status != LifecycleStatus.ACTIVE
        ):
            return []

        # If admin, all active KBs in the org
        if user_row.is_org_admin:
            stmt_all_kbs = select(KnowledgeBase.kb_id).where(
                (KnowledgeBase.org_id == user_row.org_id)
                & (KnowledgeBase.status == LifecycleStatus.ACTIVE)
            )
            return list((await session.execute(stmt_all_kbs)).scalars().all())

        # Standard user: union of active grants matching user roles and role capabilities
        stmt_kbs = (
            select(KnowledgeBase.kb_id)
            .distinct()
            .join(
                KBRoleGrant,
                (KBRoleGrant.kb_id == KnowledgeBase.kb_id)
                & (KBRoleGrant.org_id == user_row.org_id)
                & (KBRoleGrant.permission_code == permission_code),
            )
            .join(
                UserRole,
                (UserRole.role_id == KBRoleGrant.role_id)
                & (UserRole.org_id == user_row.org_id)
                & (UserRole.user_id == user_id),
            )
            .join(
                RolePermission,
                (RolePermission.role_id == KBRoleGrant.role_id)
                & (RolePermission.org_id == user_row.org_id)
                & (RolePermission.permission_code == permission_code),
            )
            .where(
                (KnowledgeBase.org_id == user_row.org_id)
                & (KnowledgeBase.status == LifecycleStatus.ACTIVE)
            )
        )
        return list((await session.execute(stmt_kbs)).scalars().all())
