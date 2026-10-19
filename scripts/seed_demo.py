"""Seed the database with sample college knowledge bases, users, documents, records, and logs."""

import asyncio
import uuid
from datetime import datetime, timezone
from sqlalchemy import text
from govrag.db.session import get_admin_session_factory


async def seed():
    factory = get_admin_session_factory()
    async with factory() as session:
        print("Checking if database already has organizations...")
        res = await session.execute(text("SELECT count(*) FROM organizations"))
        count = res.scalar_one()
        if count > 0:
            print("Database already contains data. Skipping re-seed.")
            return

        print("Seeding Apex Institute of Technology organization...")
        org_id = uuid.uuid4()
        await session.execute(
            text("INSERT INTO organizations (org_id, name) VALUES (:o, 'Apex Institute of Technology')"),
            {"o": org_id},
        )

        # Users
        admin_id = uuid.uuid4()
        faculty_id = uuid.uuid4()
        student_id = uuid.uuid4()

        await session.execute(
            text(
                "INSERT INTO users (user_id, org_id, email, password_hash, is_org_admin) VALUES "
                "(:adm, :o, 'admin@apex.edu', 'hashed_pw', true), "
                "(:fac, :o, 'faculty@apex.edu', 'hashed_pw', false), "
                "(:stu, :o, 'student@apex.edu', 'hashed_pw', false)"
            ),
            {"adm": admin_id, "fac": faculty_id, "stu": student_id, "o": org_id},
        )

        # Roles
        role_faculty = uuid.uuid4()
        role_student = uuid.uuid4()
        await session.execute(
            text(
                "INSERT INTO roles (role_id, org_id, name) VALUES "
                "(:rf, :o, 'Faculty Role'), "
                "(:rs, :o, 'Student Role')"
            ),
            {"rf": role_faculty, "rs": role_student, "o": org_id},
        )

        # Role capabilities
        for r in [role_faculty, role_student]:
            await session.execute(
                text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'read')"),
                {"r": r, "o": org_id},
            )

        # Assign roles to users
        await session.execute(
            text(
                "INSERT INTO user_roles (user_id, role_id, org_id) VALUES "
                "(:fac, :rf, :o), "
                "(:stu, :rs, :o)"
            ),
            {"fac": faculty_id, "rf": role_faculty, "stu": student_id, "rs": role_student, "o": org_id},
        )

        # The 5 KBs
        kbs = [
            ("Exam Cell Knowledge Base", "Official examination policies, grading rules, and question paper archives", role_faculty),
            ("Placement Cell Knowledge Base", "Recruiter profiles, placement statistics, and corporate policies", role_student),
            ("Faculty & HR Knowledge Base", "Faculty onboarding guidelines, sabbatical rules, and benefits", role_faculty),
            ("Student Services Knowledge Base", "Hostel rules, library policies, student welfare guidelines", role_student),
            ("Research Lab Knowledge Base", "R&D grant guidelines, laboratory equipment logs, publication ethics", role_faculty),
        ]

        for name, desc, assigned_role in kbs:
            # 1. Provision KB atomically (creates document, records, logs sub-KBs)
            res = await session.execute(
                text("SELECT provision_kb(:o, :name, :desc, :adm)"),
                {"o": org_id, "name": name, "desc": desc, "adm": admin_id},
            )
            kb_id = res.scalar_one()

            # 2. Grant read access to the designated role
            await session.execute(
                text(
                    "INSERT INTO kb_role_grants (kb_id, role_id, org_id, permission_code, granted_by) "
                    "VALUES (:k, :r, :o, 'read', :adm)"
                ),
                {"k": kb_id, "r": assigned_role, "o": org_id, "adm": admin_id},
            )

            # 3. Retrieve sub-KB IDs
            res_subs = await session.execute(
                text("SELECT sub_kb_id, type FROM sub_kbs WHERE kb_id = :k"),
                {"k": kb_id},
            )
            sub_map = {row[1]: row[0] for row in res_subs.all()}

            # 4. Insert sample Document block + approved version + chunk
            block_id = uuid.uuid4()
            version_id = uuid.uuid4()
            chunk_id = uuid.uuid4()

            await session.execute(
                text("INSERT INTO blocks (block_id, sub_kb_id, kb_id, type) VALUES (:b, :sub, :k, 'policy')"),
                {"b": block_id, "sub": sub_map["document"], "k": kb_id},
            )
            await session.execute(
                text(
                    "INSERT INTO versions (version_id, block_id, version_no, title, content, content_hash, author_id, status, reviewed_by, reviewed_at) "
                    "VALUES (:v, :b, 1, :title, :content, 'hash', :adm, 'approved', :adm, now())"
                ),
                {
                    "v": version_id,
                    "b": block_id,
                    "title": f"Charter: {name}",
                    "content": f"Official governing policy and operational protocol for {name}.",
                    "adm": admin_id,
                },
            )
            await session.execute(
                text("UPDATE blocks SET current_version_id = :v WHERE block_id = :b"),
                {"v": version_id, "b": block_id},
            )
            await session.execute(
                text(
                    "INSERT INTO chunks (chunk_id, version_id, block_id, sub_kb_id, kb_id, chunk_no, text) "
                    "VALUES (:c, :v, :b, :sub, :k, 1, :text)"
                ),
                {
                    "c": chunk_id,
                    "v": version_id,
                    "b": block_id,
                    "sub": sub_map["document"],
                    "k": kb_id,
                    "text": f"Policy extract for {name}: All requests must comply with university governance rules.",
                },
            )

            # 5. Insert sample Structured Records
            for i in range(1, 4):
                await session.execute(
                    text(
                        "INSERT INTO structured_records (record_id, sub_kb_id, kb_id, entity_type, identifier, attributes, created_by) "
                        "VALUES (gen_random_uuid(), :sub, :k, 'DepartmentAsset', :ident, :attr, :adm)"
                    ),
                    {
                        "sub": sub_map["structured_records"],
                        "k": kb_id,
                        "ident": f"ASSET-{kb_id.hex[:4].upper()}-{i:03d}",
                        "attr": '{"category": "Equipment", "active": true, "criticality": "HIGH"}',
                        "adm": admin_id,
                    },
                )

            # 6. Insert sample Transaction Logs
            for i in range(1, 4):
                await session.execute(
                    text(
                        "INSERT INTO transaction_logs (event_id, sub_kb_id, kb_id, event_type, actor_identifier, target_identifier, event_payload, occurred_at) "
                        "VALUES (gen_random_uuid(), :sub, :k, 'ACCESS_GRANTED', 'admin@apex.edu', :ident, :payload, now())"
                    ),
                    {
                        "sub": sub_map["transaction_logs"],
                        "k": kb_id,
                        "ident": f"ASSET-{kb_id.hex[:4].upper()}-{i:03d}",
                        "payload": '{"method": "system_audit", "status": "CONFIRMED"}',
                    },
                )

        await session.commit()
        print("Successfully seeded Apex Institute of Technology with 5 Knowledge Bases and demo data!")


if __name__ == "__main__":
    asyncio.run(seed())
