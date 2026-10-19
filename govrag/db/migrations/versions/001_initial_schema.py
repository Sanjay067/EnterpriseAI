"""Initial schema with full security specification, functions, and RLS

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-10-19

"""
from pathlib import Path
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.util.concurrency import await_only
from pgvector.sqlalchemy import Vector

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def execute_sql_script(bind, sql_text: str) -> None:
    """Execute raw multi-statement SQL script using asyncpg driver connection."""
    driver_conn = bind.connection.driver_connection
    await_only(driver_conn.execute(sql_text))


def upgrade() -> None:
    bind = op.get_bind()

    # 1. Extensions
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "vector"')

    # 2. Custom Types / ENUMs
    execute_sql_script(
        bind,
        """
        DO $$ BEGIN
            CREATE TYPE sub_kb_type AS ENUM ('document', 'structured_records', 'transaction_logs');
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        DO $$ BEGIN
            CREATE TYPE lifecycle_status AS ENUM ('active', 'suspended', 'deleted');
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        DO $$ BEGIN
            CREATE TYPE version_status AS ENUM ('pending', 'approving', 'approved', 'superseded', 'rejected');
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        """,
    )

    sub_kb_type = postgresql.ENUM(
        'document', 'structured_records', 'transaction_logs', name='sub_kb_type', create_type=False
    )
    lifecycle_status = postgresql.ENUM(
        'active', 'suspended', 'deleted', name='lifecycle_status', create_type=False
    )
    version_status = postgresql.ENUM(
        'pending', 'approving', 'approved', 'superseded', 'rejected', name='version_status', create_type=False
    )

    # 3. Tables
    # Organizations
    op.create_table(
        'organizations',
        sa.Column('org_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('status', lifecycle_status, server_default='active', nullable=False),
        sa.Column('org_auth_epoch', sa.BigInteger(), server_default='1', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Users
    op.create_table(
        'users',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('organizations.org_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('email', sa.Text(), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('is_org_admin', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('status', lifecycle_status, server_default='active', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('user_id', 'org_id', name='uq_users_user_id_org_id'),
        sa.UniqueConstraint('org_id', 'email', name='uq_users_org_id_email'),
    )

    # Roles
    op.create_table(
        'roles',
        sa.Column('role_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('organizations.org_id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_system', sa.Boolean(), server_default='false', nullable=False),
        sa.UniqueConstraint('role_id', 'org_id', name='uq_roles_role_id_org_id'),
        sa.UniqueConstraint('org_id', 'name', name='uq_roles_org_id_name'),
    )

    # Permissions
    op.create_table(
        'permissions',
        sa.Column('code', sa.Text(), primary_key=True),
        sa.Column('description', sa.Text(), nullable=False),
    )

    # Seed core permissions
    op.execute("""
        INSERT INTO permissions (code, description) VALUES
            ('create', 'Create knowledge items and versions'),
            ('read', 'Read and retrieve knowledge items'),
            ('update', 'Edit and update existing knowledge items'),
            ('delete', 'Soft-delete knowledge items'),
            ('approve', 'Review and approve versions for publication'),
            ('manage_access', 'Grant and revoke role permissions on KBs')
        ON CONFLICT (code) DO NOTHING;
    """)

    # Role Permissions
    op.create_table(
        'role_permissions',
        sa.Column('role_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('permission_code', sa.Text(), sa.ForeignKey('permissions.code', ondelete='CASCADE'), nullable=False),
        sa.PrimaryKeyConstraint('role_id', 'permission_code'),
        sa.ForeignKeyConstraint(['role_id', 'org_id'], ['roles.role_id', 'roles.org_id'], ondelete='CASCADE', name='fk_role_permissions_role_org'),
    )

    # User Roles
    op.create_table(
        'user_roles',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.PrimaryKeyConstraint('user_id', 'role_id'),
        sa.ForeignKeyConstraint(['user_id', 'org_id'], ['users.user_id', 'users.org_id'], ondelete='CASCADE', name='fk_user_roles_user_org'),
        sa.ForeignKeyConstraint(['role_id', 'org_id'], ['roles.role_id', 'roles.org_id'], ondelete='CASCADE', name='fk_user_roles_role_org'),
    )

    # Knowledge Bases
    op.create_table(
        'kbs',
        sa.Column('kb_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('organizations.org_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', lifecycle_status, server_default='active', nullable=False),
        sa.Column('auth_epoch', sa.BigInteger(), server_default='1', nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('kb_id', 'org_id', name='uq_kbs_kb_id_org_id'),
        sa.ForeignKeyConstraint(['created_by', 'org_id'], ['users.user_id', 'users.org_id'], name='fk_kbs_created_by_org'),
    )

    # Sub-KBs
    op.create_table(
        'sub_kbs',
        sa.Column('sub_kb_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type', sub_kb_type, nullable=False),
        sa.Column('status', lifecycle_status, server_default='active', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('sub_kb_id', 'kb_id', name='uq_sub_kbs_sub_kb_id_kb_id'),
        sa.UniqueConstraint('sub_kb_id', 'kb_id', 'type', name='uq_sub_kbs_sub_kb_id_kb_id_type'),
        sa.UniqueConstraint('kb_id', 'type', name='uq_sub_kbs_kb_id_type'),
        sa.ForeignKeyConstraint(['kb_id', 'org_id'], ['kbs.kb_id', 'kbs.org_id'], ondelete='RESTRICT', name='fk_sub_kbs_kb_org'),
    )

    # KB Role Grants
    op.create_table(
        'kb_role_grants',
        sa.Column('grant_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('permission_code', sa.Text(), sa.ForeignKey('permissions.code', ondelete='CASCADE'), nullable=False),
        sa.Column('direct_push', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('granted_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('granted_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('kb_id', 'role_id', 'permission_code', name='uq_kb_role_grants'),
        sa.ForeignKeyConstraint(['kb_id', 'org_id'], ['kbs.kb_id', 'kbs.org_id'], ondelete='CASCADE', name='fk_kb_role_grants_kb_org'),
        sa.ForeignKeyConstraint(['role_id', 'org_id'], ['roles.role_id', 'roles.org_id'], ondelete='CASCADE', name='fk_kb_role_grants_role_org'),
        sa.ForeignKeyConstraint(['granted_by', 'org_id'], ['users.user_id', 'users.org_id'], name='fk_kb_role_grants_granted_by_org'),
    )

    # Blocks
    op.create_table(
        'blocks',
        sa.Column('block_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('sub_kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sub_type', sub_kb_type, server_default='document', nullable=False),
        sa.Column('type', sa.Text(), nullable=False),
        sa.Column('status', lifecycle_status, server_default='active', nullable=False),
        sa.Column('current_version_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('block_id', 'kb_id', name='uq_blocks_block_id_kb_id'),
        sa.ForeignKeyConstraint(['sub_kb_id', 'kb_id', 'sub_type'], ['sub_kbs.sub_kb_id', 'sub_kbs.kb_id', 'sub_kbs.type'], ondelete='RESTRICT', name='fk_blocks_sub_kb'),
    )

    # Versions
    op.create_table(
        'versions',
        sa.Column('version_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('block_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('blocks.block_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('version_no', sa.Integer(), nullable=False),
        sa.Column('base_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('versions.version_id'), nullable=True),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('content_hash', sa.Text(), nullable=False),
        sa.Column('author_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', version_status, server_default='pending', nullable=False),
        sa.Column('reviewed_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('direct_push', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('block_id', 'version_no', name='uq_versions_block_version_no'),
        sa.UniqueConstraint('version_id', 'block_id', name='uq_versions_version_id_block_id'),
    )

    # Circular deferred FK on blocks.current_version_id
    op.create_foreign_key(
        'fk_blocks_current_version',
        'blocks',
        'versions',
        ['current_version_id', 'block_id'],
        ['version_id', 'block_id'],
        deferrable=True,
        initially='DEFERRED',
    )

    # Chunks
    op.create_table(
        'chunks',
        sa.Column('chunk_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('block_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sub_kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chunk_no', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('embedding', Vector(1024), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('version_id', 'chunk_no', name='uq_chunks_version_chunk_no'),
        sa.ForeignKeyConstraint(['version_id', 'block_id'], ['versions.version_id', 'versions.block_id'], ondelete='RESTRICT', name='fk_chunks_version_block'),
        sa.ForeignKeyConstraint(['sub_kb_id', 'kb_id'], ['sub_kbs.sub_kb_id', 'sub_kbs.kb_id'], ondelete='RESTRICT', name='fk_chunks_sub_kb'),
    )

    # Structured Records
    op.create_table(
        'structured_records',
        sa.Column('record_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('sub_kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sub_type', sub_kb_type, server_default='structured_records', nullable=False),
        sa.Column('entity_type', sa.Text(), nullable=False),
        sa.Column('identifier', sa.Text(), nullable=False),
        sa.Column('attributes', postgresql.JSONB(), nullable=False),
        sa.Column('status', lifecycle_status, server_default='active', nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['sub_kb_id', 'kb_id', 'sub_type'], ['sub_kbs.sub_kb_id', 'sub_kbs.kb_id', 'sub_kbs.type'], ondelete='RESTRICT', name='fk_records_sub_kb'),
    )
    op.create_index('idx_records_kb_entity', 'structured_records', ['kb_id', 'entity_type', 'status'])
    op.create_index('idx_records_attributes', 'structured_records', ['attributes'], postgresql_using='gin')

    # Transaction Logs
    op.create_table(
        'transaction_logs',
        sa.Column('event_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('sub_kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('kb_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sub_type', sub_kb_type, server_default='transaction_logs', nullable=False),
        sa.Column('event_type', sa.Text(), nullable=False),
        sa.Column('actor_identifier', sa.Text(), nullable=False),
        sa.Column('target_identifier', sa.Text(), nullable=False),
        sa.Column('event_payload', postgresql.JSONB(), nullable=False),
        sa.Column('status', lifecycle_status, server_default='active', nullable=False),
        sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['sub_kb_id', 'kb_id', 'sub_type'], ['sub_kbs.sub_kb_id', 'sub_kbs.kb_id', 'sub_kbs.type'], ondelete='RESTRICT', name='fk_txlogs_sub_kb'),
    )
    op.create_index('idx_logs_occurred', 'transaction_logs', ['kb_id', 'occurred_at'])
    op.create_index('idx_logs_event_type', 'transaction_logs', ['kb_id', 'event_type', 'status'])

    # Provenance
    op.create_table(
        'provenance',
        sa.Column('provenance_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('derived_block_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('blocks.block_id', ondelete='CASCADE'), nullable=False),
        sa.Column('derived_version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('derived_block_id_fk', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_type', sub_kb_type, nullable=False),
        sa.Column('source_kb_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('kbs.kb_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('source_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_version_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('derived_version_id', 'source_id', 'source_type', name='uq_provenance_derived_source'),
        sa.ForeignKeyConstraint(['derived_version_id', 'derived_block_id_fk'], ['versions.version_id', 'versions.block_id'], ondelete='CASCADE', name='fk_provenance_derived_version_block'),
        sa.CheckConstraint('derived_block_id = derived_block_id_fk', name='chk_provenance_derived_block'),
    )

    # Audit Chain Head
    op.create_table(
        'audit_chain_head',
        sa.Column('lock_id', sa.Integer(), primary_key=True, default=1),
        sa.Column('current_seq', sa.BigInteger(), server_default='0', nullable=False),
        sa.Column('current_hash', sa.Text(), server_default='0000000000000000000000000000000000000000000000000000000000000000', nullable=False),
        sa.CheckConstraint('lock_id = 1', name='chk_audit_chain_head_singleton'),
    )
    op.execute("""
        INSERT INTO audit_chain_head (lock_id, current_seq, current_hash)
        VALUES (1, 0, '0000000000000000000000000000000000000000000000000000000000000000')
        ON CONFLICT (lock_id) DO NOTHING;
    """)

    # Audit Events
    op.create_table(
        'audit_events',
        sa.Column('event_id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('seq', sa.BigInteger(), nullable=False, unique=True),
        sa.Column('ts', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('request_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('actor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('action', sa.Text(), nullable=False),
        sa.Column('target_type', sa.Text(), nullable=True),
        sa.Column('target_id', sa.Text(), nullable=True),
        sa.Column('outcome', sa.Text(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('details', postgresql.JSONB(), nullable=True),
        sa.Column('prev_hash', sa.Text(), nullable=False),
        sa.Column('event_hash', sa.Text(), nullable=False),
    )

    # Audit Checkpoints
    op.create_table(
        'audit_checkpoints',
        sa.Column('seq', sa.BigInteger(), primary_key=True),
        sa.Column('event_hash', sa.Text(), nullable=False),
        sa.Column('signed_by', sa.Text(), nullable=False),
        sa.Column('signature', sa.Text(), nullable=False),
        sa.Column('written_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # 4. Functions & Triggers
    sql_dir = Path(__file__).parent.parent.parent
    functions_sql = (sql_dir / 'functions.sql').read_text(encoding='utf-8')
    execute_sql_script(bind, functions_sql)

    # 5. Row-Level Security Policies & Role Privileges
    rls_sql = (sql_dir / 'rls.sql').read_text(encoding='utf-8')
    execute_sql_script(bind, rls_sql)


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('audit_checkpoints')
    op.drop_table('audit_events')
    op.drop_table('audit_chain_head')
    op.drop_table('provenance')
    op.drop_table('transaction_logs')
    op.drop_table('structured_records')
    op.drop_table('chunks')
    op.drop_table('versions')
    op.drop_table('blocks')
    op.drop_table('kb_role_grants')
    op.drop_table('sub_kbs')
    op.drop_table('kbs')
    op.drop_table('user_roles')
    op.drop_table('role_permissions')
    op.drop_table('permissions')
    op.drop_table('roles')
    op.drop_table('users')
    op.drop_table('organizations')

    op.execute('DROP TYPE IF EXISTS version_status')
    op.execute('DROP TYPE IF EXISTS lifecycle_status')
    op.execute('DROP TYPE IF EXISTS sub_kb_type')
