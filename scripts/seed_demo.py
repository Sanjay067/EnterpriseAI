"""Seed the database with sample BioPharma knowledge bases, users, documents, records, and logs."""

import asyncio
import uuid
import hashlib
from datetime import datetime, timezone
from sqlalchemy import text
from server.db.session import get_admin_session_factory


async def seed():
    factory = get_admin_session_factory()
    async with factory() as session:
        print("Checking if Novavita BioPharma Inc. is already seeded...")
        res = await session.execute(text("SELECT count(*) FROM users WHERE email = 'admin@novavita.bio'"))
        count = res.scalar_one()
        if count > 0:
            print("Novavita BioPharma demo data already seeded. Skipping re-seed.")
            return


        print("Seeding Novavita BioPharma Inc. organization...")
        org_id = uuid.uuid4()
        await session.execute(
            text("INSERT INTO organizations (org_id, name) VALUES (:o, 'Novavita BioPharma Inc.')"),
            {"o": org_id},
        )

        # Users
        admin_id = uuid.uuid4()
        cra_id = uuid.uuid4()
        reg_id = uuid.uuid4()
        pw_hash = hashlib.sha256("password".encode()).hexdigest()

        await session.execute(
            text(
                "INSERT INTO users (user_id, org_id, email, password_hash, is_org_admin, status) VALUES "
                "(:adm, :o, 'admin@novavita.bio', :pw, true, 'active'), "
                "(:cra, :o, 'cra@novavita.bio', :pw, false, 'active'), "
                "(:reg, :o, 'regulatory@novavita.bio', :pw, false, 'active')"
            ),
            {"adm": admin_id, "cra": cra_id, "reg": reg_id, "o": org_id, "pw": pw_hash},
        )

        # Roles
        role_qa_dir = uuid.uuid4()
        role_cra = uuid.uuid4()
        role_reg = uuid.uuid4()
        await session.execute(
            text(
                "INSERT INTO roles (role_id, org_id, name, description, is_system, access_key) VALUES "
                "(:rd, :o, 'Quality Assurance Director', 'Chief Quality Officer & GxP Compliance Administrator', true, 'NOVA-QUALITY-DIR-0091'), "
                "(:rc, :o, 'Clinical Research Associate (CRA)', 'Clinical trial monitor, investigator brochure & protocol specialist', false, 'NOVA-CLINICAL-SEC-4420'), "
                "(:rr, :o, 'Regulatory Affairs Officer', 'FDA 21 CFR Part 11 submissions, e-signatures & compliance auditor', false, 'NOVA-REGULATORY-SEC-1088')"
            ),
            {"rd": role_qa_dir, "rc": role_cra, "rr": role_reg, "o": org_id},
        )

        # Role capabilities
        for r in [role_qa_dir, role_cra, role_reg]:
            await session.execute(
                text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'read')"),
                {"r": r, "o": org_id},
            )
        await session.execute(
            text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'create'), (:r, :o, 'update')"),
            {"r": role_cra, "o": org_id},
        )
        await session.execute(
            text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'create'), (:r, :o, 'update'), (:r, :o, 'approve')"),
            {"r": role_reg, "o": org_id},
        )
        await session.execute(
            text("INSERT INTO role_permissions (role_id, org_id, permission_code) VALUES (:r, :o, 'create'), (:r, :o, 'update'), (:r, :o, 'delete'), (:r, :o, 'approve'), (:r, :o, 'manage_access')"),
            {"r": role_qa_dir, "o": org_id},
        )

        # Assign roles to users
        await session.execute(
            text(
                "INSERT INTO user_roles (user_id, role_id, org_id) VALUES "
                "(:adm, :rd, :o), "
                "(:cra, :rc, :o), "
                "(:reg, :rr, :o)"
            ),
            {"adm": admin_id, "rd": role_qa_dir, "cra": cra_id, "rc": role_cra, "reg": reg_id, "rr": role_reg, "o": org_id},
        )

        # The 5 BioPharma Knowledge Bases
        kbs = [
            (
                "Quality Assurance & GxP SOPs",
                "Official cGMP manufacturing protocols, ISO Class 5 cleanroom standards, and CAPA procedures",
                role_cra,
                "SOP-QA-401 Cleanroom Environmental Monitoring: Airborne particulate counts in Grade A laminar flow zones must not exceed 3,520 particles/m3 for particles >= 0.5 um during active filling operations. Any excursion requires immediate CAPA root cause analysis and 4-Eyes sign-off by Quality Assurance.",
                "QA",
            ),
            (
                "Clinical Trials & Protocol Registry",
                "Phase I-III oncology clinical trial protocols, investigator brochures, and patient consent charters",
                role_cra,
                "Clinical Protocol NV-204 (Targeted Solid Tumor Immunotherapy): Multi-center double-blind randomized trial with 450 subjects. Primary endpoint is Progression-Free Survival (PFS) at 24 months. Serious adverse events (SAEs) must be unblinded and transmitted within 24 hours.",
                "CLINICAL",
            ),
            (
                "Regulatory Affairs & FDA Submissions",
                "21 CFR Part 11 electronic records validation, IND/NDA dossier archives, and EMA standards",
                role_reg,
                "FDA 21 CFR Part 11 Electronic Compliance Framework: All electronic batch records and sign-offs must employ dual-factor authentication, tamper-evident SHA-256 cryptographic binding, and immutable audit logs preserved for 25 years post-commercialization.",
                "REGULATORY",
            ),
            (
                "Pharmacovigilance & Drug Safety",
                "Post-market adverse event surveillance, CIOMS reporting thresholds, and signal detection algorithms",
                role_reg,
                "Pharmacovigilance Operating Charter: Post-market adverse drug reactions (ADRs) must be triaged using the WHO-UMC causality algorithm. Fatal or life-threatening unexpected reactions must be reported to FDA MedWatch and EudraVigilance within 7 calendar days.",
                "SAFETY",
            ),
            (
                "Formulation & Cold-Chain Batch Records",
                "Master batch records, lyophilization cycle parameters, and -80C ultra-cold lot certificates",
                role_cra,
                "Master Batch Specification MBR-Nov-77: Lyophilized biologic formulation requires continuous ultra-cold storage at -80C (+/- 5C). Temperature excursions exceeding -70C for more than 15 minutes trigger immediate lot quarantine and Qualified Person inspection.",
                "BATCH",
            ),
        ]

        for name, desc, assigned_role, chunk_text, prefix in kbs:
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
                    "VALUES (:v, :b, 1, :title, :content, 'hash_bio_v1', :adm, 'approved', :adm, now())"
                ),
                {
                    "v": version_id,
                    "b": block_id,
                    "title": f"Master Charter: {name}",
                    "content": f"Official governing life sciences policy and operational protocol for {name}. Compliant with FDA 21 CFR Part 11 and ICH GxP guidelines.",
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
                    "text": chunk_text,
                },
            )

            # Demo: one pending amendment awaiting 4-eyes approval (Quality Assurance KB)
            if "Quality Assurance" in name:
                pending_version_id = uuid.uuid4()
                await session.execute(
                    text(
                        "INSERT INTO versions (version_id, block_id, version_no, base_version_id, title, content, "
                        "content_hash, author_id, status) "
                        "VALUES (:pv, :b, 2, :base_v, :title, :content, 'demo_pending_hash_pharma', :cra, 'pending')"
                    ),
                    {
                        "pv": pending_version_id,
                        "b": block_id,
                        "base_v": version_id,
                        "title": "Amendment: Cleanroom Airborne Particulate Action Limit Tightening",
                        "content": (
                            "Proposed revision to SOP-QA-401 Cleanroom Air Monitoring: tightening continuous "
                            "ISO Class 5 non-viable particulate limit from <= 3,520 particles/m3 to <= 3,000 particles/m3 "
                            "during active sterile filling operations. Requires 4-Eyes regulatory sign-off before releasing to live manufacturing guidelines."
                        ),
                        "cra": cra_id,
                    },
                )

            # 5. Insert sample Structured Records
            for i in range(1, 4):
                await session.execute(
                    text(
                        "INSERT INTO structured_records (record_id, sub_kb_id, kb_id, entity_type, identifier, attributes, created_by) "
                        "VALUES (gen_random_uuid(), :sub, :k, 'PharmaAsset', :ident, :attr, :adm)"
                    ),
                    {
                        "sub": sub_map["structured_records"],
                        "k": kb_id,
                        "ident": f"{prefix}-LOT-{i:03d}",
                        "attr": f'{{"category": "ValidatedSystem", "active": true, "gxp_criticality": "HIGH", "batch_series": "{prefix}-2026"}}',
                        "adm": admin_id,
                    },
                )

            # 6. Insert sample Transaction Logs
            for i in range(1, 4):
                await session.execute(
                    text(
                        "INSERT INTO transaction_logs (event_id, sub_kb_id, kb_id, event_type, actor_identifier, target_identifier, event_payload, occurred_at) "
                        "VALUES (gen_random_uuid(), :sub, :k, 'GxP_AUDIT_LOGGED', 'admin@novavita.bio', :ident, :payload, now())"
                    ),
                    {
                        "sub": sub_map["transaction_logs"],
                        "k": kb_id,
                        "ident": f"{prefix}-LOT-{i:03d}",
                        "payload": '{"method": "21CFR_PART11_AUDIT", "status": "VERIFIED_COMPLIANT"}',
                    },
                )

        await session.commit()
        print("Successfully seeded Novavita BioPharma Inc. with 5 Life Sciences Knowledge Bases and demo data!")


if __name__ == "__main__":
    asyncio.run(seed())
