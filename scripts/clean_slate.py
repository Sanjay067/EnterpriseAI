"""Clean slate script: Purge all operational and demo data, resetting database to genesis."""

import asyncio
from sqlalchemy import text
from server.db.session import get_admin_session_factory


async def clean_slate():
    factory = get_admin_session_factory()
    async with factory() as session:
        print("Purging all demo and operational data across all tables...")
        await session.execute(
            text(
                "TRUNCATE chunks, versions, blocks, structured_records, transaction_logs, "
                "audit_events, provenance, kb_role_grants, user_roles, role_permissions, "
                "roles, sub_kbs, kbs, users, organizations CASCADE;"
            )
        )
        print("Resetting cryptographic audit chain head to genesis (seq = 0)...")
        await session.execute(
            text(
                "UPDATE audit_chain_head "
                "SET current_seq = 0, "
                "    current_hash = '0000000000000000000000000000000000000000000000000000000000000000' "
                "WHERE lock_id = 1;"
            )
        )
        await session.commit()
        print("Clean slate complete. Database is empty and ready for Day-0 enterprise bootstrap.")


if __name__ == "__main__":
    asyncio.run(clean_slate())
