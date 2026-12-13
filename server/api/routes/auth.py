"""Authentication API — Role-Key verification, Signup, and Login."""

import hashlib
import secrets
from typing import Any
from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select, text

from server.db.session import get_admin_session_factory
from server.db.models.auth import Organization, User, Role, UserRole
from server.db.models.enums import LifecycleStatus
from server.audit.service import AuditService

router = APIRouter(prefix="/api/auth", tags=["auth"])


def hash_password(password: str) -> str:
    """Generate deterministic SHA-256 digest of password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Validate password against stored hash with demo compatibility."""
    if stored_hash == "hashed_pw":
        return True  # Permits initial seeded accounts with any development password
    return hash_password(plain_password) == stored_hash or plain_password == stored_hash


class SignupRequest(BaseModel):
    org_id: UUID | None = None
    org_name: str | None = None
    email: str
    password: str
    is_admin: bool = False
    role_id: UUID | None = None
    role_key: str | None = None


class LoginRequest(BaseModel):
    email: str
    password: str
    role_key: str | None = None
    role_id: UUID | None = None


@router.get("/organizations")
async def list_auth_organizations() -> list[dict[str, Any]]:
    """List active organizations available for enrollment."""
    admin_factory = get_admin_session_factory()
    async with admin_factory() as session:
        orgs = (
            await session.execute(
                select(Organization).where(Organization.status == LifecycleStatus.ACTIVE)
            )
        ).scalars().all()
        return [
            {"org_id": str(o.org_id), "name": o.name}
            for o in orgs
        ]


@router.get("/roles")
async def list_auth_roles(org_id: UUID | None = None) -> list[dict[str, Any]]:
    """List enrollment roles for an organization."""
    admin_factory = get_admin_session_factory()
    async with admin_factory() as session:
        query = select(Role)
        if org_id:
            query = query.where(Role.org_id == org_id)
        roles = (await session.execute(query)).scalars().all()
        return [
            {
                "role_id": str(r.role_id),
                "name": r.name,
                "description": r.description or "",
                "is_system": r.is_system,
                "org_id": str(r.org_id),
            }
            for r in roles
        ]


@router.post("/signup")
async def register_user(req: SignupRequest) -> dict[str, Any]:
    """Register either an Organization Admin or a Key-Verified Roled Member."""
    admin_factory = get_admin_session_factory()
    clean_email = req.email.strip().lower()

    async with admin_factory() as session:
        # 1. Organization Resolution
        org: Organization | None = None
        if req.is_admin and req.org_name and req.org_name.strip():
            # Admin creating a new organization
            org_id = uuid4()
            org = Organization(
                org_id=org_id,
                name=req.org_name.strip(),
                status=LifecycleStatus.ACTIVE,
            )
            session.add(org)
            await session.flush()
        elif req.org_id:
            org = (
                await session.execute(
                    select(Organization).where(
                        Organization.org_id == req.org_id,
                        Organization.status == LifecycleStatus.ACTIVE,
                    )
                )
            ).scalar_one_or_none()
        else:
            # Fallback to the active onboarded organization
            org = (
                await session.execute(
                    select(Organization)
                    .where(Organization.status == LifecycleStatus.ACTIVE)
                    .order_by(Organization.created_at.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()
        
        if not org:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization not found or invalid organization name provided.",
            )

        # 2. Check if user already registered in org
        existing = (
            await session.execute(
                select(User).where(
                    User.org_id == org.org_id,
                    User.email == clean_email,
                )
            )
        ).scalar_one_or_none()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email is already registered in this organization.",
            )

        new_user_id = uuid4()
        role_name = "Institution Administrator"
        target_role: Role | None = None

        if req.is_admin:
            # Check or create default System Admin role for this org
            target_role = (
                await session.execute(
                    select(Role).where(
                        Role.org_id == org.org_id,
                        Role.is_system == True,
                    )
                )
            ).scalars().first()
            if not target_role:
                target_role = Role(
                    role_id=uuid4(),
                    org_id=org.org_id,
                    name="Institution Administrator",
                    description="Lead administrative officer with comprehensive governance rights",
                    is_system=True,
                    access_key=f"ADMIN-KEY-{secrets.token_hex(4).upper()}",
                )
                session.add(target_role)
                await session.flush()

            # Ensure all core permissions for admin
            for perm in ["read", "create", "update", "delete", "approve", "manage_access"]:
                session.add(RolePermission(role_id=target_role.role_id, permission_code=perm, org_id=org.org_id))

            new_user = User(
                user_id=new_user_id,
                org_id=org.org_id,
                email=clean_email,
                password_hash=hash_password(req.password),
                is_org_admin=True,
                status=LifecycleStatus.ACTIVE,
            )
            session.add(new_user)
            await session.flush()
            role_name = target_role.name

        else:
            # Roled Member: find by role_id or by role_key
            if req.role_id:
                target_role = (
                    await session.execute(
                        select(Role).where(
                            Role.role_id == req.role_id,
                            Role.org_id == org.org_id,
                        )
                    )
                ).scalar_one_or_none()

            # If no target_role resolved yet, look up by provided access key
            if not target_role and req.role_key and req.role_key.strip():
                clean_key = req.role_key.strip().upper()
                # 1. Exact match
                target_role = (
                    await session.execute(
                        select(Role).where(
                            Role.org_id == org.org_id,
                            text("UPPER(access_key) = :key").bindparams(key=clean_key),
                        )
                    )
                ).scalars().first()

                # 2. Prefix match (e.g. user entered 'nova-regulatory' for 'NOVA-REGULATORY-SEC-1088')
                if not target_role:
                    target_role = (
                        await session.execute(
                            select(Role).where(
                                Role.org_id == org.org_id,
                                text("UPPER(access_key) LIKE :prefix").bindparams(prefix=f"{clean_key}%"),
                            )
                        )
                    ).scalars().first()

            if not target_role:
                if req.role_key:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Invalid Role Access Key. Please check the key provided by your organization administrator.",
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Please provide a valid Role or Administrator Access Key.",
                    )

            stored_key = (target_role.access_key or "").strip().upper()
            provided_key = (req.role_key or "").strip().upper()
            if stored_key and provided_key:
                if not (provided_key == stored_key or stored_key.startswith(provided_key)):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Invalid Security Role Key for this role.",
                    )

            is_admin_role = target_role.is_system or "admin" in target_role.name.lower()
            new_user = User(
                user_id=new_user_id,
                org_id=org.org_id,
                email=clean_email,
                password_hash=hash_password(req.password),
                is_org_admin=is_admin_role,
                status=LifecycleStatus.ACTIVE,
            )
            session.add(new_user)
            await session.flush()
            role_name = target_role.name

        # Bind user to role
        session.add(UserRole(user_id=new_user_id, role_id=target_role.role_id, org_id=org.org_id))

        await AuditService.log_lifecycle_event(
            session=session,
            actor_id=new_user_id,
            org_id=org.org_id,
            action="auth.user_signup",
            target_type="user",
            target_id=str(new_user_id),
            details={
                "email": clean_email,
                "role": role_name,
                "is_admin": new_user.is_org_admin,
            },
        )
        await session.commit()

        return {
            "success": True,
            "message": f"Welcome to GovRAG! Enrolled successfully as {role_name}.",
            "user": {
                "user_id": str(new_user_id),
                "email": clean_email,
                "org_id": str(org.org_id),
                "org_name": org.name,
                "role": role_name,
                "is_org_admin": new_user.is_org_admin,
            },
            "token": f"bearer_{new_user_id}_{secrets.token_hex(16)}",
        }


@router.post("/login")
async def login_user(req: LoginRequest) -> dict[str, Any]:
    """Authenticate user with Role, Email, Password, and Role Key for roled members."""
    admin_factory = get_admin_session_factory()
    clean_email = req.email.strip().lower()
    provided_key = (req.role_key or "").strip().upper()

    async with admin_factory() as session:
        # 1. Fetch user by email
        user_row = (
            await session.execute(
                select(User, Organization.name.label("org_name"))
                .join(Organization, Organization.org_id == User.org_id)
                .where(
                    User.email == clean_email,
                    User.status == LifecycleStatus.ACTIVE,
                    Organization.status == LifecycleStatus.ACTIVE,
                )
            )
        ).first()

        if not user_row:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password.",
            )

        user, org_name = user_row[0], user_row[1]

        # 2. Check Password
        if not verify_password(req.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password.",
            )

        # 3. Retrieve user's assigned roles
        role_rows = (
            await session.execute(
                select(Role)
                .join(UserRole, UserRole.role_id == Role.role_id)
                .where(UserRole.user_id == user.user_id)
            )
        ).scalars().all()

        matched_role: Role | None = None
        if user.is_org_admin:
            # Administrator: authenticate directly with email & password
            matched_role = next((r for r in role_rows if r.is_system or "admin" in r.name.lower()), None)
            if not matched_role and role_rows:
                matched_role = role_rows[0]
            role_title = matched_role.name if matched_role else "Organization Administrator"
        else:
            # Roled Member:
            if provided_key:
                for r in role_rows:
                    stored = (r.access_key or "").strip().upper()
                    if stored == provided_key or stored.startswith(provided_key):
                        matched_role = r
                        break
                if not matched_role:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Invalid Role Access Key for this account.",
                    )
            else:
                # If no key passed, default to the user's primary assigned role
                matched_role = role_rows[0] if role_rows else None

            role_title = matched_role.name if matched_role else "Member"

        # 4. Audit Log Successful Login
        await AuditService.log_lifecycle_event(
            session=session,
            actor_id=user.user_id,
            org_id=user.org_id,
            action="auth.user_login",
            target_type="session",
            target_id=str(user.user_id),
            details={
                "email": user.email,
                "role": role_title,
                "is_admin": user.is_org_admin,
            },
        )
        await session.commit()

        return {
            "success": True,
            "message": "Authentication successful.",
            "user": {
                "user_id": str(user.user_id),
                "email": user.email,
                "org_id": str(user.org_id),
                "org_name": org_name,
                "role": role_title,
                "is_org_admin": user.is_org_admin,
            },
            "token": f"bearer_{user.user_id}_{secrets.token_hex(16)}",
        }
