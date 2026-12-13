import hashlib
import secrets
import uuid
from uuid import UUID, uuid4
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import AsyncSession

from server.db.session import get_admin_session_factory, get_app_session_factory
from server.db.models.kb import KnowledgeBase, SubKB
from server.db.models.auth import User, Role, KBRoleGrant, Organization, RolePermission, UserRole
from server.db.models.document import Block, Version, Chunk
from server.db.models.records import StructuredRecord
from server.db.models.transactions import TransactionLog
from server.db.models.enums import LifecycleStatus, VersionStatus, SubKBType
from server.audit.service import AuditService
from server.llm import get_embedding_service
from server.storage import ChunkingService, get_storage_adapter

router = APIRouter(prefix="/api/admin", tags=["admin"])



class KBProvisionRequest(BaseModel):
    org_id: UUID
    name: str
    description: str | None = None
    created_by: UUID
    write_mode: str = "approval"  # "approval" | "direct"


class KBGrantRequest(BaseModel):
    kb_id: UUID
    role_id: UUID
    org_id: UUID
    permission_code: str = "read"
    granted_by: UUID


@router.get("/kbs")
async def list_kbs(org_id: UUID | None = None) -> list[dict[str, Any]]:
    """List knowledge bases with live sub-KB counts and auth epoch, optionally scoped by organization."""
    factory = get_admin_session_factory()
    async with factory() as session:
        if not org_id:
            org_id = (
                await session.execute(
                    select(Organization.org_id)
                    .where(Organization.status == LifecycleStatus.ACTIVE)
                    .order_by(Organization.created_at.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()

        stmt = select(KnowledgeBase).where(KnowledgeBase.status != LifecycleStatus.DELETED)
        if org_id:
            stmt = stmt.where(KnowledgeBase.org_id == org_id)
        stmt = stmt.order_by(KnowledgeBase.created_at.asc())
        kbs = (await session.execute(stmt)).scalars().all()

        results = []
        for kb in kbs:
            # Query count of document blocks, records, and transaction logs
            docs_count = (
                await session.execute(
                    select(text("count(*)")).select_from(Block).where(Block.kb_id == kb.kb_id)
                )
            ).scalar_one()

            records_count = (
                await session.execute(
                    select(text("count(*)")).select_from(StructuredRecord).where(StructuredRecord.kb_id == kb.kb_id)
                )
            ).scalar_one()

            logs_count = (
                await session.execute(
                    select(text("count(*)")).select_from(TransactionLog).where(TransactionLog.kb_id == kb.kb_id)
                )
            ).scalar_one()

            results.append({
                "id": str(kb.kb_id),
                "name": kb.name,
                "description": kb.description,
                "status": kb.status.value,
                "authEpoch": kb.auth_epoch,
                "org_id": str(kb.org_id),
                "created_at": kb.created_at.isoformat(),
                "subKBs": [
                    {"type": "document", "count": docs_count},
                    {"type": "structured_records", "count": records_count},
                    {"type": "transaction_logs", "count": logs_count},
                ],
            })
        return results


@router.post("/kbs")
async def create_kb(req: KBProvisionRequest) -> dict[str, Any]:
    """Atomically provision a new logical KB with exactly 3 typed sub-KBs and set governance write mode."""
    factory = get_admin_session_factory()
    async with factory() as session:
        res = await session.execute(
            text("SELECT provision_kb(:org_id, :name, :description, :created_by)"),
            {
                "org_id": req.org_id,
                "name": req.name,
                "description": req.description,
                "created_by": req.created_by,
            },
        )
        kb_id = res.scalar_one()

        # Look up creator's role(s) to grant permission on this newly provisioned repository
        user_roles_stmt = select(UserRole.role_id).where(UserRole.user_id == req.created_by)
        role_ids = (await session.execute(user_roles_stmt)).scalars().all()

        # If user has no specific user_role, grant to the org roles
        if not role_ids:
            roles_stmt = select(Role.role_id).where(Role.org_id == req.org_id).limit(2)
            role_ids = (await session.execute(roles_stmt)).scalars().all()

        is_direct = req.write_mode.lower() == "direct"
        for rid in role_ids:
            grant = KBRoleGrant(
                kb_id=kb_id,
                role_id=rid,
                org_id=req.org_id,
                permission_code="read",
                direct_push=is_direct,
                granted_by=req.created_by,
            )
            session.add(grant)

        # Log atomic provisioning to audit chain
        await AuditService.log_lifecycle_event(
            session=session,
            actor_id=req.created_by,
            org_id=req.org_id,
            action="kb.provision",
            target_type="kb",
            target_id=str(kb_id),
            details={
                "name": req.name,
                "write_mode": req.write_mode,
                "direct_push": is_direct,
            },
        )
        await session.commit()
        return {"kb_id": str(kb_id), "status": "provisioned", "write_mode": req.write_mode}


@router.delete("/kbs/{kb_id}")
async def delete_knowledge_base(kb_id: UUID) -> dict[str, str]:
    """Atomically soft-delete a KB and cascade to its sub-KBs and content."""
    factory = get_admin_session_factory()
    async with factory() as session:
        await session.execute(text("SELECT delete_kb(:kb_id)"), {"kb_id": kb_id})
        await session.commit()
        return {"status": "deleted", "kb_id": str(kb_id)}


class ApprovalDecisionRequest(BaseModel):
    decision: str  # 'approve' | 'reject'
    reviewer_id: UUID
    meaning: str | None = "I have reviewed and approved this version for operational release."
    comments: str | None = None
    reviewer_password: str | None = None


@router.get("/roles/matrix")
async def get_roles_matrix(org_id: UUID | None = None) -> list[dict[str, Any]]:
    """Return roles with their permission capabilities, allowed KBs, and user counts, optionally scoped by organization."""
    factory = get_admin_session_factory()
    async with factory() as session:
        if not org_id:
            org_id = (
                await session.execute(
                    select(Organization.org_id)
                    .where(Organization.status == LifecycleStatus.ACTIVE)
                    .order_by(Organization.created_at.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()

        roles_stmt = select(Role)
        if org_id:
            roles_stmt = roles_stmt.where(Role.org_id == org_id)
        roles_stmt = roles_stmt.order_by(Role.name)
        roles = (await session.execute(roles_stmt)).scalars().all()

        results = []
        for r in roles:
            # Query role capabilities
            perms_stmt = select(RolePermission.permission_code).where(RolePermission.role_id == r.role_id)
            perms = set((await session.execute(perms_stmt)).scalars().all())

            # Query granted KBs
            grants_stmt = (
                select(KnowledgeBase.name, KBRoleGrant.direct_push, KBRoleGrant.permission_code)
                .join(KBRoleGrant, KBRoleGrant.kb_id == KnowledgeBase.kb_id)
                .where(KBRoleGrant.role_id == r.role_id)
            )
            grants_rows = (await session.execute(grants_stmt)).all()
            allowed_kbs = sorted(list(set(g[0] for g in grants_rows)))
            has_direct_push = any(g[1] for g in grants_rows)

            # Query count of users with this role
            users_count = (
                await session.execute(
                    select(text("count(*)")).select_from(UserRole).where(UserRole.role_id == r.role_id)
                )
            ).scalar_one()

            results.append({
                "role_id": str(r.role_id),
                "name": r.name,
                "description": r.description or "Standard organizational role",
                "is_system": r.is_system,
                "access_key": r.access_key or "",
                "read_only": "read" in perms,
                "direct_push": has_direct_push,
                "approval_write": "create" in perms or "update" in perms or len(allowed_kbs) > 0,
                "view_audit": "read" in perms and (r.is_system or "Faculty" in r.name or "Admin" in r.name or "audit" in perms),
                "allowed_kbs": allowed_kbs if allowed_kbs else ["All KBs" if r.is_system else "None"],
                "users_count": users_count,
            })
        return results


@router.get("/approvals")
async def list_pending_approvals(org_id: UUID | None = None) -> list[dict[str, Any]]:
    """List pending document versions awaiting approval, optionally scoped by organization."""
    factory = get_admin_session_factory()
    async with factory() as session:
        if not org_id:
            org_id = (
                await session.execute(
                    select(Organization.org_id)
                    .where(Organization.status == LifecycleStatus.ACTIVE)
                    .order_by(Organization.created_at.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()

        stmt = (
            select(
                Version.version_id,
                Version.block_id,
                Version.version_no,
                Version.base_version_id,
                Version.title,
                Version.content,
                Version.content_hash,
                Version.author_id,
                Version.created_at,
                Block.kb_id,
                KnowledgeBase.name.label("kb_name"),
                User.email.label("author_email"),
            )
            .join(Block, Block.block_id == Version.block_id)
            .join(KnowledgeBase, KnowledgeBase.kb_id == Block.kb_id)
            .join(User, User.user_id == Version.author_id)
            .where(Version.status == VersionStatus.PENDING)
        )
        if org_id:
            stmt = stmt.where(KnowledgeBase.org_id == org_id)
        stmt = stmt.order_by(Version.created_at.desc())
        rows = (await session.execute(stmt)).all()
        return [
            {
                "version_id": str(r.version_id),
                "block_id": str(r.block_id),
                "version_no": r.version_no,
                "base_version_id": str(r.base_version_id) if r.base_version_id else None,
                "title": r.title,
                "content": r.content,
                "content_snippet": r.content[:200] + ("..." if len(r.content) > 200 else ""),
                "content_hash": r.content_hash,
                "author_id": str(r.author_id),
                "author_email": r.author_email,
                "kb_id": str(r.kb_id),
                "kb_name": r.kb_name,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]


@router.get("/approvals/{version_id}/diff")
async def get_approval_diff(version_id: UUID) -> dict[str, Any]:
    """Retrieve full submission and base version for diff comparison."""
    factory = get_admin_session_factory()
    async with factory() as session:
        version = (await session.execute(select(Version).where(Version.version_id == version_id))).scalar_one_or_none()
        if not version:
            raise HTTPException(status_code=404, detail="Version not found")

        block = (await session.execute(select(Block).where(Block.block_id == version.block_id))).scalar_one()
        kb = (await session.execute(select(KnowledgeBase).where(KnowledgeBase.kb_id == block.kb_id))).scalar_one()
        author = (await session.execute(select(User).where(User.user_id == version.author_id))).scalar_one()

        base_version = None
        if version.base_version_id:
            bv = (await session.execute(select(Version).where(Version.version_id == version.base_version_id))).scalar_one_or_none()
            if bv:
                base_version = {
                    "version_id": str(bv.version_id),
                    "version_no": bv.version_no,
                    "title": bv.title,
                    "content": bv.content,
                    "content_hash": bv.content_hash,
                    "created_at": bv.created_at.isoformat(),
                }

        return {
            "version": {
                "version_id": str(version.version_id),
                "block_id": str(version.block_id),
                "version_no": version.version_no,
                "title": version.title,
                "content": version.content,
                "content_hash": version.content_hash,
                "author_id": str(version.author_id),
                "author_email": author.email,
                "kb_id": str(kb.kb_id),
                "kb_name": kb.name,
                "created_at": version.created_at.isoformat(),
            },
            "base_version": base_version,
        }


@router.post("/approvals/{version_id}/decision")
async def decide_approval(version_id: UUID, req: ApprovalDecisionRequest) -> dict[str, Any]:
    """Approve or reject a pending version, enforcing Invariant I5 (Separation of Duties)."""
    factory = get_admin_session_factory()
    async with factory() as session:
        version = (
            await session.execute(select(Version).where(Version.version_id == version_id))
        ).scalar_one_or_none()
        if not version:
            raise HTTPException(status_code=404, detail="Version not found")

        if version.status != VersionStatus.PENDING:
            raise HTTPException(status_code=400, detail=f"Version is already {version.status.value}")

        # Enforce Invariant I5: Separation of duties (Author cannot self-approve)
        if req.reviewer_id == version.author_id:
            raise HTTPException(
                status_code=403,
                detail="Invariant I5 Violation: Author cannot approve or sign off their own submission."
            )

        # Verify electronic signature authentication if password is provided
        reviewer = (
            await session.execute(select(User).where(User.user_id == req.reviewer_id))
        ).scalar_one_or_none()
        if not reviewer:
            raise HTTPException(status_code=404, detail="Reviewer identity not found.")
        if req.reviewer_password:
            expected_hash = hashlib.sha256(req.reviewer_password.encode()).hexdigest()
            if expected_hash != reviewer.password_hash:
                raise HTTPException(
                    status_code=401,
                    detail="21 CFR Part 11 Electronic Signature Verification Failed: Invalid authorization password."
                )

        block = (
            await session.execute(select(Block).where(Block.block_id == version.block_id))
        ).scalar_one()

        kb = (
            await session.execute(select(KnowledgeBase).where(KnowledgeBase.kb_id == block.kb_id))
        ).scalar_one()

        if req.decision == "approve":
            # Historical superseding: Mark previously active version of this block as SUPERSEDED
            superseded_vid: str | None = None
            if block.current_version_id and block.current_version_id != version.version_id:
                prior_v = (
                    await session.execute(
                        select(Version).where(Version.version_id == block.current_version_id)
                    )
                ).scalar_one_or_none()
                if prior_v:
                    prior_v.status = VersionStatus.SUPERSEDED
                    superseded_vid = str(prior_v.version_id)

            version.status = VersionStatus.APPROVED
            version.reviewed_by = req.reviewer_id
            version.reviewed_at = func.now()
            block.current_version_id = version.version_id

            # Ingest approved content: chunk and embed into vector memory via ChunkingService
            sub_kb_stmt = select(SubKB.sub_kb_id).where(
                SubKB.kb_id == block.kb_id,
                SubKB.type == SubKBType.DOCUMENT
            )
            sub_kb_id = (await session.execute(sub_kb_stmt)).scalar_one_or_none()
            if sub_kb_id:
                await ChunkingService.index_document_version(
                    session=session,
                    version_id=version.version_id,
                    block_id=block.block_id,
                    sub_kb_id=sub_kb_id,
                    kb_id=block.kb_id,
                    content=version.content,
                )


            # Log compliant 21 CFR Part 11 approval with signature meaning and comments
            await AuditService.log_lifecycle_event(
                session=session,
                actor_id=req.reviewer_id,
                org_id=kb.org_id,
                action="version.approve",
                target_type="version",
                target_id=str(version.version_id),
                details={
                    "title": version.title,
                    "content_hash": version.content_hash,
                    "kb_id": str(kb.kb_id),
                    "author_id": str(version.author_id),
                    "signature_meaning": req.meaning or "I have reviewed and approved this version.",
                    "comments": req.comments or "Approved with regulatory sign-off.",
                    "superseded_version_id": superseded_vid,
                },
            )
            await session.commit()
            return {
                "status": "approved",
                "version_id": str(version_id),
                "superseded_version_id": superseded_vid,
            }

        elif req.decision == "reject":
            version.status = VersionStatus.REJECTED
            version.reviewed_by = req.reviewer_id
            version.reviewed_at = func.now()

            await AuditService.log_lifecycle_event(
                session=session,
                actor_id=req.reviewer_id,
                org_id=kb.org_id,
                action="version.reject",
                target_type="version",
                target_id=str(version.version_id),
                details={
                    "title": version.title,
                    "content_hash": version.content_hash,
                    "kb_id": str(kb.kb_id),
                    "author_id": str(version.author_id),
                    "signature_meaning": req.meaning or "I reject this submission.",
                    "comments": req.comments or "Rejected during review.",
                },
            )
            await session.commit()
            return {"status": "rejected", "version_id": str(version_id)}
        else:
            raise HTTPException(status_code=400, detail=f"Invalid decision: {req.decision}")


class RevertVersionRequest(BaseModel):
    actor_id: UUID
    reason: str | None = None


@router.post("/documents/{version_id}/revert")
async def revert_document_version(version_id: UUID, req: RevertVersionRequest) -> dict[str, Any]:
    """Revert a document block to a target historical version.

    Creates a new active version restoring the historical content, marks prior active
    version as superseded, re-indexes vector embeddings, and logs a tamper-evident audit event.
    """
    admin_factory = get_admin_session_factory()
    async with admin_factory() as session:
        target_version = (
            await session.execute(select(Version).where(Version.version_id == version_id))
        ).scalar_one_or_none()
        if not target_version:
            raise HTTPException(status_code=404, detail="Target document version not found.")

        block = (
            await session.execute(select(Block).where(Block.block_id == target_version.block_id))
        ).scalar_one_or_none()
        if not block:
            raise HTTPException(status_code=404, detail="Parent document block not found.")

        kb = (
            await session.execute(select(KnowledgeBase).where(KnowledgeBase.kb_id == block.kb_id))
        ).scalar_one_or_none()
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found.")

        # Check if already active
        if block.current_version_id == target_version.version_id and target_version.status == VersionStatus.APPROVED:
            raise HTTPException(
                status_code=400,
                detail=f"Version {target_version.version_no} is already the active version of this document.",
            )

        # Calculate next version number
        max_v_stmt = select(func.max(Version.version_no)).where(Version.block_id == block.block_id)
        max_v = (await session.execute(max_v_stmt)).scalar() or target_version.version_no
        next_version_no = max_v + 1

        # Supersede current active version if present
        prior_version_id = block.current_version_id
        if prior_version_id:
            prior_version = (
                await session.execute(select(Version).where(Version.version_id == prior_version_id))
            ).scalar_one_or_none()
            if prior_version:
                prior_version.status = VersionStatus.SUPERSEDED

        # Create new active version with restored content
        new_version_id = uuid4()
        new_version = Version(
            version_id=new_version_id,
            block_id=block.block_id,
            version_no=next_version_no,
            base_version_id=target_version.version_id,
            title=target_version.title,
            content=target_version.content,
            content_hash=target_version.content_hash,
            author_id=req.actor_id,
            status=VersionStatus.APPROVED,
            direct_push=True,
        )
        session.add(new_version)
        block.current_version_id = new_version_id

        # Re-index document in vector store for active retrieval
        sub_kb_stmt = select(SubKB.sub_kb_id).where(
            SubKB.kb_id == block.kb_id,
            SubKB.type == SubKBType.DOCUMENT,
        )
        sub_kb_id = (await session.execute(sub_kb_stmt)).scalar_one_or_none()
        if sub_kb_id:
            await ChunkingService.index_document_version(
                session=session,
                version_id=new_version_id,
                block_id=block.block_id,
                sub_kb_id=sub_kb_id,
                kb_id=block.kb_id,
                content=new_version.content,
            )

        rollback_reason = req.reason or f"Administrative rollback: Restored content from v{target_version.version_no}."

        await AuditService.log_lifecycle_event(
            session=session,
            actor_id=req.actor_id,
            org_id=kb.org_id,
            action="version.rollback",
            target_type="document_version",
            target_id=str(new_version_id),
            details={
                "block_id": str(block.block_id),
                "title": target_version.title,
                "restored_from_version_no": target_version.version_no,
                "restored_from_version_id": str(target_version.version_id),
                "new_version_no": next_version_no,
                "superseded_version_id": str(prior_version_id) if prior_version_id else None,
                "reason": rollback_reason,
            },
        )
        await session.commit()

        return {
            "success": True,
            "message": f"Successfully restored v{target_version.version_no} as active v{next_version_no}.",
            "new_version_id": str(new_version_id),
            "version_no": next_version_no,
            "block_id": str(block.block_id),
            "restored_version_no": target_version.version_no,
        }


# -------------------------------------------------------------------------
# Role Keys, Document Submission, & Sub-KB Explorer
# -------------------------------------------------------------------------


class CreateRoleRequest(BaseModel):
    org_id: UUID
    name: str
    description: str | None = None
    created_by: UUID | None = None
    permissions: list[str] = ["read"]
    direct_push: bool = False
    allowed_kbs: list[UUID] = []



class DocumentSubmissionRequest(BaseModel):
    kb_id: UUID
    title: str
    type: str = "policy"
    block_type: str | None = None
    base_block_id: UUID | None = None
    content: str
    author_id: UUID
    rationale: str | None = None
    direct_push: bool | None = None



@router.get("/roles/keys")
async def list_role_keys(org_id: UUID | None = None) -> list[dict[str, Any]]:
    """List roles with their access keys and user counts."""
    admin_factory = get_admin_session_factory()
    async with admin_factory() as session:
        query = select(Role)
        if org_id:
            query = query.where(Role.org_id == org_id)
        roles = (await session.execute(query)).scalars().all()
        result = []
        for r in roles:
            u_count = (
                await session.execute(
                    select(func.count(UserRole.user_id)).where(UserRole.role_id == r.role_id)
                )
            ).scalar() or 0
            result.append({
                "role_id": str(r.role_id),
                "name": r.name,
                "description": r.description or "",
                "is_system": r.is_system,
                "access_key": r.access_key or "NO_KEY",
                "users_count": u_count,
            })
        return result


@router.post("/roles/{role_id}/regenerate-key")
async def regenerate_role_key(role_id: UUID, admin_id: UUID | None = None) -> dict[str, Any]:
    """Generate a fresh access key for a role and record in audit log."""
    admin_factory = get_admin_session_factory()
    async with admin_factory() as session:
        role = (
            await session.execute(select(Role).where(Role.role_id == role_id))
        ).scalar_one_or_none()
        if not role:
            raise HTTPException(status_code=404, detail="Role not found")

        slug = "".join(c for c in role.name.upper() if c.isalnum())[:8] or "ROLE"
        new_key = f"KEY-{slug}-{secrets.token_hex(2).upper()}"
        role.access_key = new_key

        if admin_id:
            await AuditService.log_lifecycle_event(
                session=session,
                actor_id=admin_id,
                org_id=role.org_id,
                action="role.key_regenerated",
                target_type="role",
                target_id=str(role_id),
                details={"role_name": role.name, "new_key": new_key},
            )
        await session.commit()
        return {"role_id": str(role_id), "name": role.name, "access_key": new_key}


@router.post("/roles")
async def create_role(req: CreateRoleRequest) -> dict[str, Any]:
    """Create a new organization role with capabilities, optional KB grants, and auto-generated access key."""
    admin_factory = get_admin_session_factory()
    slug = "".join(c for c in req.name.upper() if c.isalnum())[:8] or "ROLE"
    auto_key = f"KEY-{slug}-{secrets.token_hex(2).upper()}"
    new_role_id = uuid4()

    async with admin_factory() as session:
        # Check for duplicate role name in the organization
        existing_role = (
            await session.execute(
                select(Role).where(
                    Role.org_id == req.org_id,
                    func.lower(Role.name) == req.name.strip().lower(),
                )
            )
        ).scalar_one_or_none()
        if existing_role:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A role named '{req.name.strip()}' already exists in this organization.",
            )

        new_role = Role(
            role_id=new_role_id,
            org_id=req.org_id,
            name=req.name.strip(),
            description=req.description,
            is_system=False,
            access_key=auto_key,
        )
        session.add(new_role)
        # Flush new_role so it is guaranteed to exist in the DB for foreign key constraints
        await session.flush()

        # Resolve granted_by user to guarantee valid FK (users.user_id, users.org_id)
        granted_by = req.created_by
        if granted_by:
            exists = (
                await session.execute(
                    select(User.user_id).where(User.user_id == granted_by, User.org_id == req.org_id)
                )
            ).scalar_one_or_none()
            if not exists:
                granted_by = None
        if not granted_by:
            first_user = (
                await session.execute(
                    select(User.user_id).where(User.org_id == req.org_id).limit(1)
                )
            ).scalar_one_or_none()
            granted_by = first_user or new_role_id

        # Ensure unique permissions and always include 'read'
        VALID_PERMS = {"read", "create", "update", "delete", "approve", "manage_access"}
        raw_perms = set(req.permissions or ["read"])
        raw_perms.add("read")
        if "audit" in raw_perms:
            raw_perms.remove("audit")
            raw_perms.add("approve")

        for p in raw_perms:
            if p in VALID_PERMS:
                rp = RolePermission(role_id=new_role_id, permission_code=p, org_id=req.org_id)
                session.add(rp)

        # Grant access to selected KBs
        for kb_id in req.allowed_kbs:
            grant = KBRoleGrant(
                kb_id=kb_id,
                role_id=new_role_id,
                org_id=req.org_id,
                permission_code="read",
                direct_push=req.direct_push,
                granted_by=granted_by,
            )
            session.add(grant)

        actor_id = granted_by
        await AuditService.log_lifecycle_event(
            session=session,
            actor_id=actor_id,
            org_id=req.org_id,
            action="role.create",
            target_type="role",
            target_id=str(new_role_id),
            details={
                "name": req.name.strip(),
                "access_key": auto_key,
                "permissions": list(raw_perms),
                "direct_push": req.direct_push,
                "allowed_kbs_count": len(req.allowed_kbs),
            },
        )

        # Auto-provision persona user for the newly created role so it appears in the identity switcher
        clean_name = "".join(c for c in req.name.lower() if c.isalnum()) or "role"
        persona_email = f"{clean_name}@novavita.bio"
        p_user = (
            await session.execute(
                select(User).where(User.org_id == req.org_id, User.email == persona_email)
            )
        ).scalar_one_or_none()
        if not p_user:
            p_user = User(
                user_id=uuid4(),
                org_id=req.org_id,
                email=persona_email,
                password_hash=hashlib.sha256("password".encode("utf-8")).hexdigest(),
                is_org_admin=False,
                status=LifecycleStatus.ACTIVE,
            )
            session.add(p_user)
            await session.flush()
        session.add(UserRole(user_id=p_user.user_id, role_id=new_role_id, org_id=req.org_id))

        await session.commit()
        return {
            "role_id": str(new_role_id),
            "name": req.name.strip(),
            "access_key": auto_key,
            "permissions": list(raw_perms),
            "direct_push": req.direct_push,
            "allowed_kbs": [str(k) for k in req.allowed_kbs],
        }



@router.post("/documents/submit")
async def submit_document(req: DocumentSubmissionRequest) -> dict[str, Any]:
    """Submit a document version: direct commit if permitted, else 4-eyes approval queue."""
    admin_factory = get_admin_session_factory()
    async with admin_factory() as session:
        kb = (
            await session.execute(select(KnowledgeBase).where(KnowledgeBase.kb_id == req.kb_id))
        ).scalar_one_or_none()
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")

        # Determine if author has direct push permissions
        grants = (
            await session.execute(
                select(KBRoleGrant)
                .join(UserRole, UserRole.role_id == KBRoleGrant.role_id)
                .where(
                    UserRole.user_id == req.author_id,
                    KBRoleGrant.kb_id == req.kb_id,
                )
            )
        ).scalars().all()

        user = (
            await session.execute(select(User).where(User.user_id == req.author_id))
        ).scalar_one_or_none()

        has_direct = user.is_org_admin if user else False
        for g in grants:
            if g.direct_push or g.permission_code in ["manage_access", "write_direct"]:
                has_direct = True
                break

        is_direct = has_direct if req.direct_push is None else (req.direct_push and has_direct)
        category = req.block_type or req.type or "policy"

        adapter = get_storage_adapter("document")
        result = await adapter.ingest(
            session=session,
            kb_id=req.kb_id,
            org_id=kb.org_id,
            actor_id=req.author_id,
            payload=req.content,
            title=req.title,
            block_type=category,
            base_block_id=req.base_block_id,
            direct_push=is_direct,
        )

        await session.commit()
        return {
            "status": "committed" if is_direct else "pending_approval",
            "version_id": result.item_id,
            "block_id": result.details.get("block_id"),
            "content_hash": result.details.get("content_hash"),
            "is_direct": is_direct,
            "version_no": result.details.get("version_no", 1),
            "base_version_id": result.details.get("base_version_id"),
        }



@router.get("/kbs/{kb_id}/explorer")
async def get_kb_substores(kb_id: UUID) -> dict[str, Any]:
    """Retrieve full inspection details across the 3 atomic sub-stores for a KB."""
    admin_factory = get_admin_session_factory()
    async with admin_factory() as session:
        # 1. Documents
        docs_rows = (
            await session.execute(
                select(
                    Version,
                    Block.type.label("block_type"),
                    User.email.label("author_email"),
                    Block.current_version_id.label("current_vid"),
                )
                .join(Block, Block.block_id == Version.block_id)
                .outerjoin(User, User.user_id == Version.author_id)
                .where(Block.kb_id == kb_id)
                .order_by(Version.created_at.desc())
            )
        ).all()

        documents = []
        for row in docs_rows:
            v, b_type, a_email, curr_vid = row[0], row[1], row[2], row[3]
            c_count = (
                await session.execute(
                    select(func.count(Chunk.chunk_id)).where(Chunk.version_id == v.version_id)
                )
            ).scalar() or 0
            is_active = (v.version_id == curr_vid) and (v.status == VersionStatus.APPROVED)
            documents.append({
                "version_id": str(v.version_id),
                "block_id": str(v.block_id),
                "title": v.title,
                "type": b_type,
                "version_no": v.version_no,
                "status": v.status.value if hasattr(v.status, "value") else str(v.status),
                "is_current": is_active,
                "content_snippet": v.content[:160] + "…" if len(v.content) > 160 else v.content,
                "content_hash": v.content_hash,
                "author_email": a_email or "system@enclave",
                "chunks_count": c_count,
                "created_at": v.created_at.isoformat() if v.created_at else "",
            })

        # 2. Structured Records
        rec_rows = (
            await session.execute(
                select(StructuredRecord)
                .where(StructuredRecord.kb_id == kb_id)
                .order_by(StructuredRecord.created_at.desc())
                .limit(50)
            )
        ).scalars().all()
        records = [
            {
                "record_id": str(r.record_id),
                "entity_type": r.entity_type,
                "identifier": r.identifier,
                "attributes": r.attributes,
                "status": r.status.value if hasattr(r.status, "value") else str(r.status),
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in rec_rows
        ]

        # 3. Transaction Logs
        log_rows = (
            await session.execute(
                select(TransactionLog)
                .where(TransactionLog.kb_id == kb_id)
                .order_by(TransactionLog.recorded_at.desc())
                .limit(50)
            )
        ).scalars().all()
        logs = [
            {
                "event_id": str(l.event_id),
                "event_type": l.event_type,
                "target_identifier": l.target_identifier,
                "actor_identifier": l.actor_identifier,
                "payload": l.event_payload,
                "created_at": (l.occurred_at or l.recorded_at).isoformat() if (l.occurred_at or l.recorded_at) else "",
            }
            for l in log_rows
        ]

        return {
            "kb_id": str(kb_id),
            "documents": documents,
            "records": records,
            "logs": logs,
        }

