"""System status, health, and first-run enterprise bootstrap routes."""

import hashlib
import secrets
import uuid
from typing import Any
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from server.audit.service import AuditService
from server.db.models.auth import Organization, Role, RolePermission, User, UserRole
from server.db.models.enums import LifecycleStatus
from server.db.session import get_admin_session_factory

system_router = APIRouter(prefix="/api/system", tags=["System"])


class BootstrapRequest(BaseModel):
    org_name: str = Field(..., min_length=2, max_length=255)
    admin_email: str = Field(..., min_length=5, max_length=255)
    admin_password: str = Field(..., min_length=6, max_length=128)


def _generate_access_key(org_name: str, role_title: str) -> str:
    """Generate human-readable cryptographic access key."""
    prefix = "".join(filter(str.isalnum, org_name[:4])).upper() or "ENT"
    role_code = "".join(filter(str.isalnum, role_title[:5])).upper() or "ROLE"
    rand_suffix = secrets.token_hex(2).upper()
    return f"{prefix}-{role_code}-SEC-{rand_suffix}"


@system_router.get("/status")
async def get_system_status() -> dict[str, Any]:
    """Check if the enterprise system has been bootstrapped with an initial organization."""
    factory = get_admin_session_factory()
    async with factory() as session:
        org_count = (
            await session.execute(
                select(func.count(Organization.org_id)).where(
                    Organization.status != LifecycleStatus.DELETED
                )
            )
        ).scalar_one()

        return {
            "initialized": org_count > 0,
            "org_count": org_count,
        }


@system_router.post("/bootstrap")
async def bootstrap_system(req: BootstrapRequest) -> dict[str, Any]:
    """Execute Day-0 first-run initialization for an organization, root admin, and initial roles."""
    factory = get_admin_session_factory()
    async with factory() as session:
        # 1. Enforce single first-run setup: cannot bootstrap if active organization exists
        org_count = (
            await session.execute(
                select(func.count(Organization.org_id)).where(
                    Organization.status != LifecycleStatus.DELETED
                )
            )
        ).scalar_one()

        if org_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="System already initialized. To add new users, contact your administrator or use the signup portal.",
            )

        # 2. Provision Root Organization
        org_id = uuid.uuid4()
        org = Organization(
            org_id=org_id,
            name=req.org_name.strip(),
            status=LifecycleStatus.ACTIVE,
        )
        session.add(org)
        await session.flush()

        # 3. Provision Root Administrator
        admin_id = uuid.uuid4()
        pw_hash = hashlib.sha256(req.admin_password.encode()).hexdigest()
        admin_user = User(
            user_id=admin_id,
            org_id=org_id,
            email=req.admin_email.strip().lower(),
            password_hash=pw_hash,
            is_org_admin=True,
            status=LifecycleStatus.ACTIVE,
        )
        session.add(admin_user)
        await session.flush()

        # 4. Provision Standard Enterprise Roles with Cryptographic Keys
        admin_key = _generate_access_key(req.org_name, "ADMIN")
        compliance_key = _generate_access_key(req.org_name, "COMPL")
        auditor_key = _generate_access_key(req.org_name, "AUDIT")

        role_admin = Role(
            role_id=uuid.uuid4(),
            org_id=org_id,
            name="System Administrator",
            description="Chief Governance & System Administrator. Direct memory push, role provisioning, and key management.",
            is_system=True,
            access_key=admin_key,
        )
        role_compliance = Role(
            role_id=uuid.uuid4(),
            org_id=org_id,
            name="Compliance Officer",
            description="Regulatory review & 4-Eyes approval officer. Authors amendments, verifies diffs, and authorizes releases.",
            is_system=True,
            access_key=compliance_key,
        )
        role_auditor = Role(
            role_id=uuid.uuid4(),
            org_id=org_id,
            name="Auditor",
            description="Independent inspection & audit role. Read-only queries and tamper-evident audit ledger exports.",
            is_system=True,
            access_key=auditor_key,
        )

        session.add_all([role_admin, role_compliance, role_auditor])
        await session.flush()

        # 5. Assign Capabilities / Permissions
        # Admin: all capabilities
        admin_perms = ["read", "create", "update", "delete", "approve", "manage_access"]
        for p in admin_perms:
            session.add(
                RolePermission(
                    role_id=role_admin.role_id,
                    org_id=org_id,
                    permission_code=p,
                )
            )

        # Compliance: read, create, update, approve
        for p in ["read", "create", "update", "approve"]:
            session.add(
                RolePermission(
                    role_id=role_compliance.role_id,
                    org_id=org_id,
                    permission_code=p,
                )
            )

        # Auditor: read
        for p in ["read"]:
            session.add(
                RolePermission(
                    role_id=role_auditor.role_id,
                    org_id=org_id,
                    permission_code=p,
                )
            )

        # 6. Assign Root Admin to System Administrator Role
        session.add(
            UserRole(
                user_id=admin_id,
                role_id=role_admin.role_id,
                org_id=org_id,
            )
        )

        # 7. Write Genesis Audit Event
        audit_service = AuditService()
        await audit_service.log_lifecycle_event(
            session=session,
            actor_id=admin_id,
            org_id=org_id,
            action="system.bootstrap",
            target_type="organization",
            target_id=str(org_id),
            details={
                "org_name": req.org_name,
                "admin_email": admin_user.email,
                "roles_provisioned": ["System Administrator", "Compliance Officer", "Auditor"],
            },
        )

        await session.commit()

        # Generate session token
        session_token = secrets.token_urlsafe(32)

        return {
            "success": True,
            "message": f"Enterprise organization '{req.org_name}' successfully bootstrapped.",
            "org_id": str(org_id),
            "org_name": req.org_name,
            "admin_role_key": admin_key,
            "compliance_role_key": compliance_key,
            "auditor_role_key": auditor_key,
            "token": session_token,
            "user": {
                "user_id": str(admin_id),
                "email": admin_user.email,
                "org_id": str(org_id),
                "org_name": req.org_name,
                "role": "System Administrator",
                "is_org_admin": True,
            },
        }
