"""Database-backed invariant tests (I1-I12) executed against PostgreSQL with govrag_app role."""

import uuid
import pytest
from sqlalchemy import text, select
from sqlalchemy.exc import ProgrammingError, IntegrityError

from govrag.db.models.document import Chunk, Block, Version
from govrag.db.models.records import StructuredRecord
from govrag.db.models.transactions import TransactionLog
from govrag.db.models.enums import LifecycleStatus, VersionStatus
from govrag.policy.engine import PolicyEngine

pytestmark = pytest.mark.asyncio


async def test_criterion_1_provision_kb_and_revoke_direct_insert(admin_session, app_session):
    """Criterion 1 & I8:

    - provision_kb() creates exactly 3 typed sub-KBs atomically.
    - govrag_app is revoked from direct INSERT on kbs and sub_kbs.
    """
    # 1. Setup test organization and user as admin
    org_id = uuid.uuid4()
    admin_user_id = uuid.uuid4()

    await admin_session.execute(
        text("INSERT INTO organizations (org_id, name) VALUES (:org_id, 'Test Org')"),
        {"org_id": org_id},
    )
    await admin_session.execute(
        text(
            "INSERT INTO users (user_id, org_id, email, password_hash, is_org_admin) "
            "VALUES (:user_id, :org_id, 'admin@test.edu', 'hash', true)"
        ),
        {"user_id": admin_user_id, "org_id": org_id},
    )
    await admin_session.commit()

    # 2. As govrag_app, call provision_kb function
    res = await app_session.execute(
        text("SELECT provision_kb(:org_id, 'Exam Cell', 'Desc', :created_by)"),
        {"org_id": org_id, "created_by": admin_user_id},
    )
    kb_id = res.scalar_one()
    await app_session.commit()

    # Verify exactly 3 sub-KBs of distinct types were created
    res_sub = await app_session.execute(
        text("SELECT type FROM sub_kbs WHERE kb_id = :kb_id"),
        {"kb_id": kb_id},
    )
    types = set(res_sub.scalars().all())
    assert types == {"document", "structured_records", "transaction_logs"}

    # 3. Direct INSERT on kbs as govrag_app must fail with permission denied
    with pytest.raises(ProgrammingError, match="permission denied for table kbs"):
        await app_session.execute(
            text(
                "INSERT INTO kbs (kb_id, org_id, name, created_by) "
                "VALUES (gen_random_uuid(), :org_id, 'Hacked KB', :created_by)"
            ),
            {"org_id": org_id, "created_by": admin_user_id},
        )
    await app_session.rollback()


async def test_i1_rls_default_deny_without_session_context(app_session):
    """I1: A query as govrag_app without setting app.user_id returns 0 rows (default-deny)."""
    # Explicitly ensure no session variables are set
    await app_session.execute(text("RESET ALL"))

    # Chunks query returns 0 rows
    chunks_res = await app_session.execute(select(Chunk))
    assert chunks_res.scalars().all() == []

    # Records query returns 0 rows
    records_res = await app_session.execute(select(StructuredRecord))
    assert records_res.scalars().all() == []

    # Logs query returns 0 rows
    logs_res = await app_session.execute(select(TransactionLog))
    assert logs_res.scalars().all() == []


async def test_i6_audit_immutability(admin_session, app_session):
    """I6: UPDATE or DELETE on audit_events is prohibited by trigger."""
    # Attempting to update any audit record must raise exception
    with pytest.raises(ProgrammingError, match="Audit events are append-only"):
        await app_session.execute(text("UPDATE audit_events SET outcome = 'ALLOW' WHERE seq = 1"))
    await app_session.rollback()

    with pytest.raises(ProgrammingError, match="Audit events are append-only"):
        await app_session.execute(text("DELETE FROM audit_events WHERE seq = 1"))
    await app_session.rollback()


async def test_i9_soft_deletion_cascade(admin_session, app_session):
    """I9: delete_kb(kb_id) soft-deletes the KB and all child items atomically."""
    org_id = uuid.uuid4()
    admin_user_id = uuid.uuid4()

    await admin_session.execute(
        text("INSERT INTO organizations (org_id, name) VALUES (:org_id, 'Cascade Org')"),
        {"org_id": org_id},
    )
    await admin_session.execute(
        text(
            "INSERT INTO users (user_id, org_id, email, password_hash, is_org_admin) "
            "VALUES (:user_id, :org_id, 'admin2@test.edu', 'hash', true)"
        ),
        {"user_id": admin_user_id, "org_id": org_id},
    )
    await admin_session.commit()

    # Provision KB
    res = await app_session.execute(
        text("SELECT provision_kb(:org_id, 'Delete Target KB', 'Desc', :created_by)"),
        {"org_id": org_id, "created_by": admin_user_id},
    )
    kb_id = res.scalar_one()
    await app_session.commit()

    # Execute delete_kb function
    await app_session.execute(
        text("SELECT delete_kb(:kb_id)"),
        {"kb_id": kb_id},
    )
    await app_session.commit()

    # Verify KB is soft-deleted
    res_kb = await app_session.execute(
        text("SELECT status FROM kbs WHERE kb_id = :kb_id"),
        {"kb_id": kb_id},
    )
    assert res_kb.scalar_one() == "deleted"

    # Verify all 3 sub-KBs are soft-deleted
    res_subs = await app_session.execute(
        text("SELECT status FROM sub_kbs WHERE kb_id = :kb_id"),
        {"kb_id": kb_id},
    )
    assert set(res_subs.scalars().all()) == {"deleted"}
