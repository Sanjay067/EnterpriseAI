"""Users API — list organizations and their users for the UI identity switcher."""

import hashlib
from typing import Any
from uuid import UUID, uuid4
from fastapi import APIRouter
from sqlalchemy import select

from server.db.session import get_admin_session_factory
from server.db.models.auth import User, Organization, UserRole, Role
from server.db.models.enums import LifecycleStatus
from server.db.models.kb import KnowledgeBase
from server.policy.engine import PolicyEngine

router = APIRouter(prefix="/api", tags=["users"])


@router.get("/users")
async def list_users() -> list[dict[str, Any]]:
    """Return all active users with their org context for the identity switcher."""
    factory = get_admin_session_factory()
    async with factory() as session:
        # Auto-provision a persona user for any role that currently has 0 members
        # so the role persona is immediately selectable in the UI persona switcher.
        unassigned_roles = (
            await session.execute(
                select(Role)
                .outerjoin(UserRole, UserRole.role_id == Role.role_id)
                .where(UserRole.user_id.is_(None))
            )
        ).scalars().all()

        if unassigned_roles:
            for r in unassigned_roles:
                clean_name = "".join(c for c in r.name.lower() if c.isalnum()) or "role"
                email = f"{clean_name}@novavita.bio"
                u = (
                    await session.execute(
                        select(User).where(User.org_id == r.org_id, User.email == email)
                    )
                ).scalar_one_or_none()
                if not u:
                    u = User(
                        user_id=uuid4(),
                        org_id=r.org_id,
                        email=email,
                        password_hash=hashlib.sha256("password".encode("utf-8")).hexdigest(),
                        is_org_admin=r.is_system or "admin" in r.name.lower(),
                        status=LifecycleStatus.ACTIVE,
                    )
                    session.add(u)
                    await session.flush()
                session.add(UserRole(user_id=u.user_id, role_id=r.role_id, org_id=r.org_id))
            await session.commit()

        stmt = (
            select(
                User.user_id,
                User.email,
                User.is_org_admin,
                User.status,
                User.org_id,
                Organization.name.label("org_name"),
            )
            .join(Organization, Organization.org_id == User.org_id)
            .where(User.status == LifecycleStatus.ACTIVE)
            .order_by(Organization.name, User.is_org_admin.desc(), User.email)
        )
        rows = (await session.execute(stmt)).all()
        def sort_key(r):
            is_admin = 0 if r.is_org_admin else 1
            return (r.org_name, is_admin, r.email)

        sorted_rows = sorted(rows, key=sort_key)

        user_ids = [r.user_id for r in sorted_rows]
        role_map: dict = {}
        if user_ids:
            role_rows = (
                await session.execute(
                    select(UserRole.user_id, Role.name)
                    .join(Role, Role.role_id == UserRole.role_id)
                    .where(UserRole.user_id.in_(user_ids))
                    .order_by(Role.is_system.desc(), Role.name)
                )
            ).all()
            for uid, role_name in role_rows:
                if uid not in role_map:
                    role_map[uid] = role_name

        return [
            {
                "user_id": str(r.user_id),
                "email": r.email,
                "is_org_admin": r.is_org_admin,
                "org_id": str(r.org_id),
                "org_name": r.org_name,
                "role": role_map.get(r.user_id) or ("Admin" if r.is_org_admin else "User"),
            }
            for r in sorted_rows
        ]


@router.get("/orgs")
async def list_orgs() -> list[dict[str, Any]]:
    """Return all active organizations."""
    factory = get_admin_session_factory()
    async with factory() as session:
        stmt = (
            select(Organization)
            .where(Organization.status == LifecycleStatus.ACTIVE)
            .order_by(Organization.name)
        )
        return [
            {
                "org_id": str(o.org_id),
                "name": o.name,
                "status": o.status.value if hasattr(o.status, "value") else str(o.status),
            }
            for o in orgs
        ]


@router.get("/users/{user_id}/kbs")
async def get_user_authorized_kbs(user_id: UUID) -> list[dict[str, Any]]:
    """Return only the Knowledge Bases that this specific user is authorized to read."""
    factory = get_admin_session_factory()
    async with factory() as session:
        authorized_ids = await PolicyEngine.get_authorized_kbs(session, user_id, "read")
        if not authorized_ids:
            return []

        stmt = (
            select(KnowledgeBase)
            .where(
                KnowledgeBase.kb_id.in_(authorized_ids),
                KnowledgeBase.status == LifecycleStatus.ACTIVE,
            )
            .order_by(KnowledgeBase.name)
        )
        kbs = (await session.execute(stmt)).scalars().all()
        return [
            {
                "id": str(kb.kb_id),
                "name": kb.name,
                "description": kb.description or "",
                "org_id": str(kb.org_id),
                "status": kb.status.value if hasattr(kb.status, "value") else str(kb.status),
                "write_mode": getattr(kb, "write_mode", "approval"),
            }
            for kb in kbs
        ]
