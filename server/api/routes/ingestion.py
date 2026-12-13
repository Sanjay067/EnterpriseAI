"""Unified heterogeneous 3-plane ingestion routes."""

from typing import Any
from uuid import UUID
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.db.models.auth import KBRoleGrant, Role, RolePermission, User, UserRole
from server.db.models.document import Block, Version
from server.db.models.enums import LifecycleStatus
from server.db.models.kb import KnowledgeBase
from server.db.session import get_admin_session_factory
from server.storage import IngestionResult, get_storage_adapter

ingestion_router = APIRouter(prefix="/api/ingestion", tags=["Ingestion"])


class DirectIngestRequest(BaseModel):
    kb_id: UUID
    data_plane: str  # "document" | "record" | "transaction_log"
    actor_id: UUID
    payload: Any  # raw text, json object, or list of objects
    title: str | None = None
    entity_type: str | None = None
    block_type: str | None = "policy"
    base_block_id: UUID | None = None
    direct_push: bool | None = None


async def _verify_actor_permissions(
    session: AsyncSession, kb_id: UUID, actor_id: UUID
) -> tuple[User, KnowledgeBase, bool]:
    """Verify actor and determine whether they have direct-push or approval-gated write rights."""
    user = (await session.execute(select(User).where(User.user_id == actor_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Actor not recognized.")

    kb = (await session.execute(select(KnowledgeBase).where(KnowledgeBase.kb_id == kb_id))).scalar_one_or_none()
    if not kb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target Knowledge Base not found.")

    if user.org_id != kb.org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-organization data ingestion is strictly prohibited.",
        )

    # Org admin always has full direct push rights
    if user.is_org_admin:
        return user, kb, True

    # 1. Fetch user's assigned roles
    roles_stmt = select(Role).join(UserRole, UserRole.role_id == Role.role_id).where(UserRole.user_id == actor_id)
    roles = (await session.execute(roles_stmt)).scalars().all()
    if not roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has no assigned roles.",
        )

    role_ids = [r.role_id for r in roles]

    # 2. Check KB access grants for these roles
    user_kb_grants = (
        await session.execute(
            select(KBRoleGrant).where(KBRoleGrant.role_id.in_(role_ids))
        )
    ).scalars().all()

    # If the user's role has specific KB assignments, ensure this KB is permitted
    has_direct = False
    if user_kb_grants:
        matching_grant = next((g for g in user_kb_grants if g.kb_id == kb_id), None)
        if not matching_grant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your current role is not assigned access to the '{kb.name}' Knowledge Base.",
            )
        has_direct = matching_grant.direct_push

    # 3. Check role permissions (create, update, manage_access, write)
    perms_stmt = select(RolePermission.permission_code).where(RolePermission.role_id.in_(role_ids))
    perms = set((await session.execute(perms_stmt)).scalars().all())

    can_write = any(p in perms for p in ("create", "update", "manage_access", "write_direct", "delete"))
    if any(r.is_system or "admin" in r.name.lower() for r in roles):
        can_write = True
        has_direct = True

    if not can_write and not has_direct:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your current role is read-only and is not authorized to submit or upload documents.",
        )

    return user, kb, has_direct


@ingestion_router.get("/blocks")
async def list_kb_blocks(kb_id: UUID) -> list[dict[str, Any]]:
    """List document blocks in a KB for revision targeting and amendment."""
    factory = get_admin_session_factory()
    async with factory() as session:
        stmt = (
            select(
                Block.block_id,
                Block.type,
                Block.created_at,
                Version.title,
                Version.version_no,
                Version.version_id,
            )
            .outerjoin(Version, Version.version_id == Block.current_version_id)
            .where(
                Block.kb_id == kb_id,
                Block.status == LifecycleStatus.ACTIVE,
            )
            .order_by(Block.created_at.desc())
        )
        rows = (await session.execute(stmt)).all()
        return [
            {
                "block_id": str(r.block_id),
                "type": r.type,
                "title": r.title or "Untitled Document",
                "current_version_no": r.version_no or 1,
                "current_version_id": str(r.version_id) if r.version_id else None,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in rows
        ]


@ingestion_router.post("/upload")
async def upload_file(
    kb_id: UUID = Form(...),
    actor_id: UUID = Form(...),
    data_plane: str = Form("auto"),  # auto | document | record | transaction_log
    title: str | None = Form(None),
    entity_type: str | None = Form(None),
    block_type: str | None = Form(None),
    base_block_id: UUID | None = Form(None),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """Ingest a physical file (PDF, DOCX, TXT, CSV, JSON) into its designated storage plane engine."""
    factory = get_admin_session_factory()
    async with factory() as session:
        user, kb, has_direct = await _verify_actor_permissions(session, kb_id, actor_id)

        filename = file.filename or "unknown_file"
        lower_name = filename.lower()

        # Auto-detect data plane if specified as "auto"
        plane = data_plane
        if plane == "auto":
            if lower_name.endswith((".pdf", ".docx", ".txt", ".md")):
                plane = "document"
            elif lower_name.endswith(".csv"):
                plane = "record"
            elif lower_name.endswith(".json"):
                plane = "transaction_log" if "log" in lower_name or "audit" in lower_name else "record"
            else:
                plane = "document"

        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

        adapter = get_storage_adapter(plane)
        result: IngestionResult = await adapter.ingest(
            session=session,
            kb_id=kb_id,
            org_id=user.org_id,
            actor_id=user.user_id,
            payload=file_bytes,
            filename=filename,
            title=title or filename,
            entity_type=entity_type or "standard_record",
            block_type=block_type or "policy",
            base_block_id=base_block_id,
            direct_push=has_direct,
        )

        await session.commit()
        return result.model_dump()


@ingestion_router.post("/direct")
async def direct_ingest(req: DirectIngestRequest) -> dict[str, Any]:
    """Ingest structured JSON or raw text directly via API."""
    factory = get_admin_session_factory()
    async with factory() as session:
        user, kb, has_direct = await _verify_actor_permissions(session, req.kb_id, req.actor_id)

        # Allow explicit override only if authorized
        is_direct = has_direct if req.direct_push is None else (req.direct_push and has_direct)

        adapter = get_storage_adapter(req.data_plane)
        result: IngestionResult = await adapter.ingest(
            session=session,
            kb_id=req.kb_id,
            org_id=user.org_id,
            actor_id=user.user_id,
            payload=req.payload,
            title=req.title or "API Ingestion",
            entity_type=req.entity_type or "api_record",
            block_type=req.block_type or "policy",
            base_block_id=req.base_block_id,
            direct_push=is_direct,
        )

        await session.commit()
        return result.model_dump()

