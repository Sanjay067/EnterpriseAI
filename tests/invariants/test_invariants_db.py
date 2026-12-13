"""Database-backed invariant tests (I1-I12) executed against PostgreSQL with govrag_app role."""

import uuid
import pytest
from sqlalchemy import text, select
from sqlalchemy.exc import ProgrammingError, IntegrityError, DBAPIError

from server.db.models.document import Chunk, Block, Version
from server.db.models.records import StructuredRecord
from server.db.models.transactions import TransactionLog
from server.db.models.provenance import Provenance
from server.db.models.enums import LifecycleStatus, VersionStatus, SubKBType
from server.policy.engine import PolicyEngine

pytestmark = pytest.mark.asyncio


async def test_criterion_1_provision_kb_and_revoke_direct_insert(admin_session, app_session):
    """Criterion 1 & I8:
    - provision_kb() creates exactly 3 typed sub-KBs atomically.
    - govrag_app is revoked from direct INSERT on kbs and sub_kbs.
    """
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

    # As govrag_app, call provision_kb function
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

    # Direct INSERT on kbs as govrag_app must fail with permission denied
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
    """I6: Audit events cannot be modified or deleted.
    - govrag_app is denied UPDATE/DELETE by table privileges (permission denied).
    - Even govrag_admin (superuser) is blocked by the trg_audit_events_immutable trigger.
    """
    # 1. As govrag_app, UPDATE and DELETE are rejected by table permissions
    with pytest.raises(ProgrammingError, match="permission denied for table audit_events"):
        await app_session.execute(text("UPDATE audit_events SET outcome = 'ALLOW' WHERE seq = 1"))
    await app_session.rollback()

    with pytest.raises(ProgrammingError, match="permission denied for table audit_events"):
        await app_session.execute(text("DELETE FROM audit_events WHERE seq = 1"))
    await app_session.rollback()

    # 2. Insert a real audit event via write_audit_entry
    from server.audit.chain import AuditEvent, write_audit_entry

    test_org_id = uuid.uuid4()
    await admin_session.execute(
        text("INSERT INTO organizations (org_id, name) VALUES (:org_id, 'Audit Test Org')"),
        {"org_id": test_org_id},
    )
    event = AuditEvent(
        org_id=test_org_id,
        action="test.action",
        outcome="ALLOW",
    )
    inserted = await write_audit_entry(admin_session, event)
    target_seq = inserted.seq
    await admin_session.commit()

    # 3. Even as govrag_admin, trigger rejects UPDATE and DELETE on existing rows
    with pytest.raises((DBAPIError, ProgrammingError), match="Audit events are append-only"):
        await admin_session.execute(
            text("UPDATE audit_events SET outcome = 'DENY' WHERE seq = :seq"),
            {"seq": target_seq},
        )
    await admin_session.rollback()

    with pytest.raises((DBAPIError, ProgrammingError), match="Audit events are append-only"):
        await admin_session.execute(
            text("DELETE FROM audit_events WHERE seq = :seq"),
            {"seq": target_seq},
        )
    await admin_session.rollback()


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


async def test_i2_currency_approved_version_only(admin_session, make_trusted_session):
    """I2: Only chunks belonging to the current approved version are retrievable under RLS."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()
    role_id = uuid.uuid4()

    # 1. Setup org, user, role, grant
    await admin_session.execute(text("INSERT INTO organizations (org_id, name) VALUES (:o, 'Curr Org')"), {"o": org_id})
    await admin_session.execute(
        text("INSERT INTO users (user_id, org_id, email, password_hash) VALUES (:u, :o, 'curr@test.edu', 'pw')"),
        {"u": user_id, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO roles (role_id, org_id, name) VALUES (:r, :o, 'Faculty')"),
        {"r": role_id, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'read')"),
        {"r": role_id, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO user_roles (user_id, role_id, org_id) VALUES (:u, :r, :o)"),
        {"u": user_id, "r": role_id, "o": org_id},
    )

    # Provision KB
    res = await admin_session.execute(
        text("SELECT provision_kb(:o, 'Exam Guidelines', 'Desc', :u)"),
        {"o": org_id, "u": user_id},
    )
    kb_id = res.scalar_one()

    # Grant read on KB to Faculty role
    await admin_session.execute(
        text(
            "INSERT INTO kb_role_grants (kb_id, role_id, org_id, permission_code, granted_by) "
            "VALUES (:k, :r, :o, 'read', :u)"
        ),
        {"k": kb_id, "r": role_id, "o": org_id, "u": user_id},
    )

    # Get document sub_kb_id
    res_sub = await admin_session.execute(
        text("SELECT sub_kb_id FROM sub_kbs WHERE kb_id = :k AND type = 'document'"),
        {"k": kb_id},
    )
    doc_sub_kb_id = res_sub.scalar_one()

    # Create Block
    block_id = uuid.uuid4()
    await admin_session.execute(
        text(
            "INSERT INTO blocks (block_id, sub_kb_id, kb_id, type, status) "
            "VALUES (:b, :sub, :k, 'syllabus', 'active')"
        ),
        {"b": block_id, "sub": doc_sub_kb_id, "k": kb_id},
    )

    # Create pending version
    v1_id = uuid.uuid4()
    await admin_session.execute(
        text(
            "INSERT INTO versions (version_id, block_id, version_no, title, content, content_hash, author_id, status) "
            "VALUES (:v, :b, 1, 'Draft Syllabus', 'Draft content', 'hash1', :u, 'pending')"
        ),
        {"v": v1_id, "b": block_id, "u": user_id},
    )

    # Insert chunk for pending version
    c1_id = uuid.uuid4()
    await admin_session.execute(
        text(
            "INSERT INTO chunks (chunk_id, version_id, block_id, sub_kb_id, kb_id, chunk_no, text) "
            "VALUES (:c, :v, :b, :sub, :k, 1, 'Secret draft exam question')"
        ),
        {"c": c1_id, "v": v1_id, "b": block_id, "sub": doc_sub_kb_id, "k": kb_id},
    )
    await admin_session.commit()

    # 2. Query as user under RLS — pending version chunk must NOT be returned
    async with make_trusted_session(user_id, org_id) as session:
        chunks = (await session.execute(select(Chunk).where(Chunk.block_id == block_id))).scalars().all()
        assert chunks == [], "Pending version chunk must not be returned under RLS"

    # 3. Approve version and set as current_version_id
    await admin_session.execute(
        text("UPDATE versions SET status = 'approved', reviewed_by = :u, reviewed_at = now() WHERE version_id = :v"),
        {"v": v1_id, "u": user_id},
    )
    await admin_session.execute(
        text("UPDATE blocks SET current_version_id = :v WHERE block_id = :b"),
        {"v": v1_id, "b": block_id},
    )
    await admin_session.commit()

    # 4. Query again — approved current version chunk must now be retrievable
    async with make_trusted_session(user_id, org_id) as session:
        chunks_approved = (await session.execute(select(Chunk).where(Chunk.block_id == block_id))).scalars().all()
        assert len(chunks_approved) == 1
        assert chunks_approved[0].text == "Secret draft exam question"


async def test_i4_multi_source_provenance_derivation(admin_session, make_trusted_session):
    """I4: Derived item is only retrievable if caller has read grants on ALL source KBs."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()
    role_id = uuid.uuid4()

    # Setup org, user, role
    await admin_session.execute(text("INSERT INTO organizations (org_id, name) VALUES (:o, 'Prov Org')"), {"o": org_id})
    await admin_session.execute(
        text("INSERT INTO users (user_id, org_id, email, password_hash) VALUES (:u, :o, 'prov@test.edu', 'pw')"),
        {"u": user_id, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO roles (role_id, org_id, name) VALUES (:r, :o, 'Researcher')"),
        {"r": role_id, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'read')"),
        {"r": role_id, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO user_roles (user_id, role_id, org_id) VALUES (:u, :r, :o)"),
        {"u": user_id, "r": role_id, "o": org_id},
    )

    # Provision Source KB 1, Source KB 2, and Derived KB
    res1 = await admin_session.execute(text("SELECT provision_kb(:o, 'Source KB 1', 'Desc', :u)"), {"o": org_id, "u": user_id})
    kb_src1 = res1.scalar_one()

    res2 = await admin_session.execute(text("SELECT provision_kb(:o, 'Source KB 2', 'Desc', :u)"), {"o": org_id, "u": user_id})
    kb_src2 = res2.scalar_one()

    res_der = await admin_session.execute(text("SELECT provision_kb(:o, 'Derived KB', 'Desc', :u)"), {"o": org_id, "u": user_id})
    kb_derived = res_der.scalar_one()

    # Grant read on all 3 KBs initially
    for kb in [kb_src1, kb_src2, kb_derived]:
        await admin_session.execute(
            text(
                "INSERT INTO kb_role_grants (kb_id, role_id, org_id, permission_code, granted_by) "
                "VALUES (:k, :r, :o, 'read', :u)"
            ),
            {"k": kb, "r": role_id, "o": org_id, "u": user_id},
        )

    # Get derived document sub_kb
    res_der_sub = await admin_session.execute(
        text("SELECT sub_kb_id FROM sub_kbs WHERE kb_id = :k AND type = 'document'"),
        {"k": kb_derived},
    )
    derived_sub_kb_id = res_der_sub.scalar_one()

    # Create derived block and approved version
    der_block_id = uuid.uuid4()
    der_version_id = uuid.uuid4()
    await admin_session.execute(
        text("INSERT INTO blocks (block_id, sub_kb_id, kb_id, type) VALUES (:b, :sub, :k, 'derived_memory')"),
        {"b": der_block_id, "sub": derived_sub_kb_id, "k": kb_derived},
    )
    await admin_session.execute(
        text(
            "INSERT INTO versions (version_id, block_id, version_no, title, content, content_hash, author_id, status) "
            "VALUES (:v, :b, 1, 'Cross-KB Synthesis', 'Content', 'h', :u, 'approved')"
        ),
        {"v": der_version_id, "b": der_block_id, "u": user_id},
    )
    await admin_session.execute(
        text("UPDATE blocks SET current_version_id = :v WHERE block_id = :b"),
        {"v": der_version_id, "b": der_block_id},
    )

    # Link provenance to BOTH source KBs
    src1_id = uuid.uuid4()
    src2_id = uuid.uuid4()
    await admin_session.execute(
        text(
            "INSERT INTO provenance (derived_block_id, derived_version_id, derived_block_id_fk, source_type, source_kb_id, source_id) "
            "VALUES (:b, :v, :b, 'document', :src_kb, :src_id)"
        ),
        {"b": der_block_id, "v": der_version_id, "src_kb": kb_src1, "src_id": src1_id},
    )
    await admin_session.execute(
        text(
            "INSERT INTO provenance (derived_block_id, derived_version_id, derived_block_id_fk, source_type, source_kb_id, source_id) "
            "VALUES (:b, :v, :b, 'document', :src_kb, :src_id)"
        ),
        {"b": der_block_id, "v": der_version_id, "src_kb": kb_src2, "src_id": src2_id},
    )

    # Add chunk to derived version
    der_chunk_id = uuid.uuid4()
    await admin_session.execute(
        text(
            "INSERT INTO chunks (chunk_id, version_id, block_id, sub_kb_id, kb_id, chunk_no, text) "
            "VALUES (:c, :v, :b, :sub, :k, 1, 'Synthesized cross-departmental intelligence')"
        ),
        {"c": der_chunk_id, "v": der_version_id, "b": der_block_id, "sub": derived_sub_kb_id, "k": kb_derived},
    )
    await admin_session.commit()

    # 1. When user has grants on all 3 KBs -> chunk is visible
    async with make_trusted_session(user_id, org_id) as session:
        chunks = (await session.execute(select(Chunk).where(Chunk.chunk_id == der_chunk_id))).scalars().all()
        assert len(chunks) == 1

    # 2. Revoke grant on Source KB 2 only
    await admin_session.execute(
        text("DELETE FROM kb_role_grants WHERE kb_id = :k AND role_id = :r"),
        {"k": kb_src2, "r": role_id},
    )
    await admin_session.commit()

    # 3. Query again — derived chunk must be invisible because user lacks grant on Source KB 2
    async with make_trusted_session(user_id, org_id) as session:
        chunks_after_revoke = (await session.execute(select(Chunk).where(Chunk.chunk_id == der_chunk_id))).scalars().all()
        assert chunks_after_revoke == [], "Derived chunk must be withheld when grant on any source KB is revoked"


async def test_i10_pre_dispatch_and_policy_engine(admin_session):
    """I10: PolicyEngine.can_perform and get_authorized_kbs enforce pre-dispatch barrier."""
    org_id = uuid.uuid4()
    admin_user = uuid.uuid4()
    standard_user = uuid.uuid4()
    role_staff = uuid.uuid4()

    await admin_session.execute(text("INSERT INTO organizations (org_id, name) VALUES (:o, 'Gate Org')"), {"o": org_id})
    await admin_session.execute(
        text("INSERT INTO users (user_id, org_id, email, password_hash, is_org_admin) VALUES (:u, :o, 'adm@test.edu', 'pw', true)"),
        {"u": admin_user, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO users (user_id, org_id, email, password_hash, is_org_admin) VALUES (:u, :o, 'std@test.edu', 'pw', false)"),
        {"u": standard_user, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO roles (role_id, org_id, name) VALUES (:r, :o, 'Staff')"),
        {"r": role_staff, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'read')"),
        {"r": role_staff, "o": org_id},
    )
    await admin_session.execute(
        text("INSERT INTO user_roles (user_id, role_id, org_id) VALUES (:u, :r, :o)"),
        {"u": standard_user, "r": role_staff, "o": org_id},
    )

    # Provision KB 1 (granted to Staff) and KB 2 (unauthorized)
    res1 = await admin_session.execute(text("SELECT provision_kb(:o, 'Authorized KB', 'D', :u)"), {"o": org_id, "u": admin_user})
    kb1 = res1.scalar_one()

    res2 = await admin_session.execute(text("SELECT provision_kb(:o, 'Unauthorized KB', 'D', :u)"), {"o": org_id, "u": admin_user})
    kb2 = res2.scalar_one()

    await admin_session.execute(
        text(
            "INSERT INTO kb_role_grants (kb_id, role_id, org_id, permission_code, granted_by) "
            "VALUES (:k, :r, :o, 'read', :u)"
        ),
        {"k": kb1, "r": role_staff, "o": org_id, "u": admin_user},
    )
    await admin_session.commit()

    # PolicyEngine checks
    # Standard user has access to KB1, but not KB2
    can_read_kb1 = await PolicyEngine.can_perform(admin_session, standard_user, kb1, "read")
    can_read_kb2 = await PolicyEngine.can_perform(admin_session, standard_user, kb2, "read")
    assert can_read_kb1 is True
    assert can_read_kb2 is False

    # Pre-auth gate returns strictly [kb1] for standard user
    auth_kbs = await PolicyEngine.get_authorized_kbs(admin_session, standard_user, "read")
    assert auth_kbs == [kb1]

    # Admin user gets both
    admin_auth_kbs = set(await PolicyEngine.get_authorized_kbs(admin_session, admin_user, "read"))
    assert admin_auth_kbs == {kb1, kb2}
