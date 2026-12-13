-- =============================================================================
-- GovRAG — Supabase Setup Script
-- Run this in: Supabase Dashboard → SQL Editor → New Query → Run
--
-- This sets up the complete schema, functions, triggers, and RLS policies.
-- On Supabase the 'postgres' superuser owns everything; RLS + SET LOCAL GUCs
-- enforce the authorization boundary at the transaction level.
-- =============================================================================

-- 1. Extensions (Supabase has these; these are idempotent)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";    -- pgvector for semantic search

-- =============================================================================
-- 2. Enumerations
-- =============================================================================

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

-- =============================================================================
-- 3. Tables
-- =============================================================================

-- Organizations
CREATE TABLE IF NOT EXISTS organizations (
    org_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            TEXT NOT NULL,
    status          lifecycle_status NOT NULL DEFAULT 'active',
    org_auth_epoch  BIGINT NOT NULL DEFAULT 1,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Users
CREATE TABLE IF NOT EXISTS users (
    user_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL REFERENCES organizations(org_id) ON DELETE RESTRICT,
    email           TEXT NOT NULL,
    password_hash   TEXT NOT NULL,
    is_org_admin    BOOLEAN NOT NULL DEFAULT false,
    status          lifecycle_status NOT NULL DEFAULT 'active',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, org_id),
    UNIQUE (org_id, email)
);

-- Roles
CREATE TABLE IF NOT EXISTS roles (
    role_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID NOT NULL REFERENCES organizations(org_id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    description TEXT,
    is_system   BOOLEAN NOT NULL DEFAULT false,
    UNIQUE (role_id, org_id),
    UNIQUE (org_id, name)
);

-- Permission catalogue
CREATE TABLE IF NOT EXISTS permissions (
    code        TEXT PRIMARY KEY,
    description TEXT NOT NULL
);
INSERT INTO permissions (code, description) VALUES
    ('create',        'Create knowledge items and versions'),
    ('read',          'Read and retrieve knowledge items'),
    ('update',        'Edit and update existing knowledge items'),
    ('delete',        'Soft-delete knowledge items'),
    ('approve',       'Review and approve versions for publication'),
    ('manage_access', 'Grant and revoke role permissions on KBs')
ON CONFLICT (code) DO NOTHING;

-- Role → Permission mapping
CREATE TABLE IF NOT EXISTS role_permissions (
    role_id         UUID NOT NULL,
    org_id          UUID NOT NULL,
    permission_code TEXT NOT NULL REFERENCES permissions(code) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_code),
    FOREIGN KEY (role_id, org_id) REFERENCES roles(role_id, org_id) ON DELETE CASCADE
        DEFERRABLE INITIALLY DEFERRED
);

-- User → Role assignment
CREATE TABLE IF NOT EXISTS user_roles (
    user_id UUID NOT NULL,
    role_id UUID NOT NULL,
    org_id  UUID NOT NULL,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id, org_id) REFERENCES users(user_id, org_id) ON DELETE CASCADE
        DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY (role_id, org_id) REFERENCES roles(role_id, org_id) ON DELETE CASCADE
        DEFERRABLE INITIALLY DEFERRED
);

-- Knowledge Bases (logical containers)
CREATE TABLE IF NOT EXISTS kbs (
    kb_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID NOT NULL REFERENCES organizations(org_id) ON DELETE RESTRICT,
    name        TEXT NOT NULL,
    description TEXT,
    status      lifecycle_status NOT NULL DEFAULT 'active',
    auth_epoch  BIGINT NOT NULL DEFAULT 1,
    created_by  UUID NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (kb_id, org_id),
    FOREIGN KEY (created_by, org_id) REFERENCES users(user_id, org_id)
        DEFERRABLE INITIALLY DEFERRED
);

-- Sub-KBs (typed partitions — exactly 3 per KB enforced by trigger)
CREATE TABLE IF NOT EXISTS sub_kbs (
    sub_kb_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kb_id       UUID NOT NULL,
    org_id      UUID NOT NULL,
    type        sub_kb_type NOT NULL,
    status      lifecycle_status NOT NULL DEFAULT 'active',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (sub_kb_id, kb_id),
    UNIQUE (sub_kb_id, kb_id, type),
    UNIQUE (kb_id, type),   -- Invariant: one sub-KB per type per KB
    FOREIGN KEY (kb_id, org_id) REFERENCES kbs(kb_id, org_id) ON DELETE RESTRICT
        DEFERRABLE INITIALLY DEFERRED
);

-- KB Role Grants (authorization table)
CREATE TABLE IF NOT EXISTS kb_role_grants (
    grant_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kb_id           UUID NOT NULL,
    role_id         UUID NOT NULL,
    org_id          UUID NOT NULL,
    permission_code TEXT NOT NULL REFERENCES permissions(code) ON DELETE CASCADE,
    direct_push     BOOLEAN NOT NULL DEFAULT false,
    granted_by      UUID NOT NULL,
    granted_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (kb_id, role_id, permission_code),
    FOREIGN KEY (kb_id, org_id) REFERENCES kbs(kb_id, org_id) ON DELETE CASCADE
        DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY (role_id, org_id) REFERENCES roles(role_id, org_id) ON DELETE CASCADE
        DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY (granted_by, org_id) REFERENCES users(user_id, org_id)
        DEFERRABLE INITIALLY DEFERRED
);

-- Blocks (document units within document sub-KBs)
CREATE TABLE IF NOT EXISTS blocks (
    block_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sub_kb_id           UUID NOT NULL,
    kb_id               UUID NOT NULL,
    sub_type            sub_kb_type NOT NULL DEFAULT 'document',
    type                TEXT NOT NULL,
    status              lifecycle_status NOT NULL DEFAULT 'active',
    current_version_id  UUID,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (block_id, kb_id),
    FOREIGN KEY (sub_kb_id, kb_id, sub_type) REFERENCES sub_kbs(sub_kb_id, kb_id, type) ON DELETE RESTRICT
        DEFERRABLE INITIALLY DEFERRED
);

-- Versions (content revisions with approval workflow)
CREATE TABLE IF NOT EXISTS versions (
    version_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    block_id        UUID NOT NULL REFERENCES blocks(block_id) ON DELETE RESTRICT,
    version_no      INT NOT NULL,
    base_version_id UUID REFERENCES versions(version_id),
    title           TEXT NOT NULL,
    content         TEXT NOT NULL,
    content_hash    TEXT NOT NULL,
    author_id       UUID NOT NULL,
    status          version_status NOT NULL DEFAULT 'pending',
    reviewed_by     UUID,
    reviewed_at     TIMESTAMPTZ,
    direct_push     BOOLEAN NOT NULL DEFAULT false,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (block_id, version_no),
    UNIQUE (version_id, block_id)
);

-- Deferred circular FK: blocks ↔ versions
ALTER TABLE blocks
    ADD CONSTRAINT fk_blocks_current_version
    FOREIGN KEY (current_version_id, block_id) REFERENCES versions(version_id, block_id)
    DEFERRABLE INITIALLY DEFERRED;

-- Chunks (vector-embedded text segments from approved versions)
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version_id  UUID NOT NULL,
    block_id    UUID NOT NULL,
    sub_kb_id   UUID NOT NULL,
    kb_id       UUID NOT NULL,
    chunk_no    INT NOT NULL,
    text        TEXT NOT NULL,
    embedding   vector(768),   -- Google text-embedding-004 produces 768 dims
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (version_id, chunk_no),
    FOREIGN KEY (version_id, block_id) REFERENCES versions(version_id, block_id) ON DELETE RESTRICT
        DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY (sub_kb_id, kb_id) REFERENCES sub_kbs(sub_kb_id, kb_id) ON DELETE RESTRICT
        DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX IF NOT EXISTS idx_chunks_kb ON chunks (kb_id);
-- pgvector HNSW index for fast cosine similarity search
CREATE INDEX IF NOT EXISTS idx_chunks_embedding ON chunks USING hnsw (embedding vector_cosine_ops);

-- Structured Records (tabular data within structured_records sub-KBs)
CREATE TABLE IF NOT EXISTS structured_records (
    record_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sub_kb_id   UUID NOT NULL,
    kb_id       UUID NOT NULL,
    sub_type    sub_kb_type NOT NULL DEFAULT 'structured_records',
    entity_type TEXT NOT NULL,
    identifier  TEXT NOT NULL,
    attributes  JSONB NOT NULL,
    status      lifecycle_status NOT NULL DEFAULT 'active',
    created_by  UUID NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (sub_kb_id, kb_id, sub_type) REFERENCES sub_kbs(sub_kb_id, kb_id, type) ON DELETE RESTRICT
        DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX IF NOT EXISTS idx_records_kb ON structured_records (kb_id, entity_type, status);
CREATE INDEX IF NOT EXISTS idx_records_attrs ON structured_records USING gin (attributes);

-- Transaction Logs (append-only event records within transaction_logs sub-KBs)
CREATE TABLE IF NOT EXISTS transaction_logs (
    event_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sub_kb_id           UUID NOT NULL,
    kb_id               UUID NOT NULL,
    sub_type            sub_kb_type NOT NULL DEFAULT 'transaction_logs',
    event_type          TEXT NOT NULL,
    actor_identifier    TEXT NOT NULL,
    target_identifier   TEXT NOT NULL,
    event_payload       JSONB NOT NULL,
    status              lifecycle_status NOT NULL DEFAULT 'active',
    occurred_at         TIMESTAMPTZ NOT NULL,
    recorded_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (sub_kb_id, kb_id, sub_type) REFERENCES sub_kbs(sub_kb_id, kb_id, type) ON DELETE RESTRICT
        DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX IF NOT EXISTS idx_logs_kb ON transaction_logs (kb_id, occurred_at);

-- Provenance (derived-content lineage tracking)
CREATE TABLE IF NOT EXISTS provenance (
    provenance_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    derived_block_id    UUID NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    derived_version_id  UUID NOT NULL,
    derived_block_id_fk UUID NOT NULL,
    source_type         sub_kb_type NOT NULL,
    source_kb_id        UUID NOT NULL REFERENCES kbs(kb_id) ON DELETE RESTRICT,
    source_id           UUID NOT NULL,
    source_version_id   UUID,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (derived_version_id, source_id, source_type),
    FOREIGN KEY (derived_version_id, derived_block_id_fk) REFERENCES versions(version_id, block_id) ON DELETE CASCADE
        DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT chk_provenance_derived_block CHECK (derived_block_id = derived_block_id_fk)
);

-- Audit chain head (singleton row for serialized audit writes)
CREATE TABLE IF NOT EXISTS audit_chain_head (
    lock_id      INT PRIMARY KEY DEFAULT 1,
    current_seq  BIGINT NOT NULL DEFAULT 0,
    current_hash TEXT NOT NULL DEFAULT '0000000000000000000000000000000000000000000000000000000000000000',
    CONSTRAINT chk_audit_singleton CHECK (lock_id = 1)
);
INSERT INTO audit_chain_head (lock_id, current_seq, current_hash)
VALUES (1, 0, '0000000000000000000000000000000000000000000000000000000000000000')
ON CONFLICT (lock_id) DO NOTHING;

-- Audit Events (tamper-evident, append-only)
CREATE TABLE IF NOT EXISTS audit_events (
    event_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seq         BIGINT NOT NULL UNIQUE,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now(),
    request_id  UUID,
    actor_id    UUID,
    org_id      UUID NOT NULL,
    action      TEXT NOT NULL,
    target_type TEXT,
    target_id   TEXT,
    outcome     TEXT NOT NULL,
    reason      TEXT,
    details     JSONB,
    prev_hash   TEXT NOT NULL,
    event_hash  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_seq ON audit_events (seq DESC);
CREATE INDEX IF NOT EXISTS idx_audit_org ON audit_events (org_id, ts DESC);

-- Audit Checkpoints
CREATE TABLE IF NOT EXISTS audit_checkpoints (
    seq         BIGINT PRIMARY KEY,
    event_hash  TEXT NOT NULL,
    signed_by   TEXT NOT NULL,
    signature   TEXT NOT NULL,
    written_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- =============================================================================
-- 4. Functions
-- =============================================================================

-- 4a. Atomic KB Provisioning (creates KB + exactly 3 typed sub-KBs)
CREATE OR REPLACE FUNCTION provision_kb(
    p_org_id     UUID,
    p_name       TEXT,
    p_description TEXT,
    p_created_by UUID
) RETURNS UUID AS $$
DECLARE
    v_kb_id UUID;
BEGIN
    INSERT INTO kbs (org_id, name, description, created_by)
    VALUES (p_org_id, p_name, p_description, p_created_by)
    RETURNING kb_id INTO v_kb_id;

    INSERT INTO sub_kbs (kb_id, org_id, type) VALUES
        (v_kb_id, p_org_id, 'document'),
        (v_kb_id, p_org_id, 'structured_records'),
        (v_kb_id, p_org_id, 'transaction_logs');

    RETURN v_kb_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 4b. Atomic Soft-Delete Cascade (Invariant I9)
CREATE OR REPLACE FUNCTION delete_kb(p_kb_id UUID)
RETURNS VOID AS $$
BEGIN
    UPDATE kbs SET status = 'deleted', updated_at = now() WHERE kb_id = p_kb_id;
    UPDATE sub_kbs SET status = 'deleted' WHERE kb_id = p_kb_id;
    UPDATE blocks SET status = 'deleted', updated_at = now() WHERE kb_id = p_kb_id;
    UPDATE structured_records SET status = 'deleted', updated_at = now() WHERE kb_id = p_kb_id;
    UPDATE transaction_logs SET status = 'deleted' WHERE kb_id = p_kb_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- =============================================================================
-- 5. Triggers
-- =============================================================================

-- 5a. Sub-KB cardinality invariant (exactly 3 active typed sub-KBs per KB)
CREATE OR REPLACE FUNCTION trg_verify_sub_kb_cardinality()
RETURNS TRIGGER AS $$
DECLARE
    v_count INT;
    v_kb_status lifecycle_status;
BEGIN
    SELECT status INTO v_kb_status FROM kbs WHERE kb_id = COALESCE(NEW.kb_id, OLD.kb_id);
    IF v_kb_status = 'deleted' THEN RETURN COALESCE(NEW, OLD); END IF;
    SELECT COUNT(DISTINCT type) INTO v_count
    FROM sub_kbs WHERE kb_id = COALESCE(NEW.kb_id, OLD.kb_id) AND status != 'deleted';
    IF v_count != 3 THEN
        RAISE EXCEPTION 'KB % must have exactly 3 active sub-KBs (found %)',
            COALESCE(NEW.kb_id, OLD.kb_id), v_count;
    END IF;
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_sub_kb_cardinality ON sub_kbs;
CREATE CONSTRAINT TRIGGER trg_sub_kb_cardinality
AFTER INSERT OR UPDATE OR DELETE ON sub_kbs
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION trg_verify_sub_kb_cardinality();

-- 5b. Sub-KB type immutability
CREATE OR REPLACE FUNCTION trg_prevent_sub_kb_type_change()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.type != NEW.type THEN
        RAISE EXCEPTION 'Sub-KB type is immutable';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_sub_kb_type_immutable ON sub_kbs;
CREATE TRIGGER trg_sub_kb_type_immutable
BEFORE UPDATE ON sub_kbs
FOR EACH ROW EXECUTE FUNCTION trg_prevent_sub_kb_type_change();

-- 5c. Transaction log immutability (append-only)
CREATE OR REPLACE FUNCTION trg_txlog_append_only()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.event_payload IS DISTINCT FROM NEW.event_payload
       OR OLD.occurred_at IS DISTINCT FROM NEW.occurred_at
       OR OLD.event_type IS DISTINCT FROM NEW.event_type
       OR OLD.actor_identifier IS DISTINCT FROM NEW.actor_identifier
       OR OLD.target_identifier IS DISTINCT FROM NEW.target_identifier THEN
        RAISE EXCEPTION 'Transaction log event data is immutable';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_txlog_immutable_data ON transaction_logs;
CREATE TRIGGER trg_txlog_immutable_data
BEFORE UPDATE ON transaction_logs
FOR EACH ROW EXECUTE FUNCTION trg_txlog_append_only();

-- 5d. Auth epoch increment on grant changes
CREATE OR REPLACE FUNCTION trg_increment_kb_auth_epoch()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE kbs SET auth_epoch = auth_epoch + 1, updated_at = now()
    WHERE kb_id = COALESCE(NEW.kb_id, OLD.kb_id);
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_grant_epoch ON kb_role_grants;
CREATE TRIGGER trg_grant_epoch
AFTER INSERT OR UPDATE OR DELETE ON kb_role_grants
FOR EACH ROW EXECUTE FUNCTION trg_increment_kb_auth_epoch();

-- 5e. Auth epoch on KB/sub-KB status changes
CREATE OR REPLACE FUNCTION trg_kb_status_epoch()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status IS DISTINCT FROM NEW.status THEN
        UPDATE kbs SET auth_epoch = auth_epoch + 1, updated_at = now()
        WHERE kb_id = NEW.kb_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_kb_lifecycle_epoch ON kbs;
CREATE TRIGGER trg_kb_lifecycle_epoch
AFTER UPDATE ON kbs FOR EACH ROW EXECUTE FUNCTION trg_kb_status_epoch();

DROP TRIGGER IF EXISTS trg_sub_kb_lifecycle_epoch ON sub_kbs;
CREATE TRIGGER trg_sub_kb_lifecycle_epoch
AFTER UPDATE ON sub_kbs FOR EACH ROW EXECUTE FUNCTION trg_kb_status_epoch();

-- 5f. Org auth epoch on role/user changes
CREATE OR REPLACE FUNCTION trg_increment_org_auth_epoch()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE organizations SET org_auth_epoch = org_auth_epoch + 1
    WHERE org_id = COALESCE(NEW.org_id, OLD.org_id);
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_user_roles_org_epoch ON user_roles;
CREATE TRIGGER trg_user_roles_org_epoch
AFTER INSERT OR UPDATE OR DELETE ON user_roles
FOR EACH ROW EXECUTE FUNCTION trg_increment_org_auth_epoch();

DROP TRIGGER IF EXISTS trg_role_permissions_org_epoch ON role_permissions;
CREATE TRIGGER trg_role_permissions_org_epoch
AFTER INSERT OR UPDATE OR DELETE ON role_permissions
FOR EACH ROW EXECUTE FUNCTION trg_increment_org_auth_epoch();

-- 5g. Audit events: append-only
CREATE OR REPLACE FUNCTION trg_audit_immutable()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Audit events are append-only';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_events_immutable ON audit_events;
CREATE TRIGGER trg_audit_events_immutable
BEFORE UPDATE OR DELETE ON audit_events
FOR EACH ROW EXECUTE FUNCTION trg_audit_immutable();

-- =============================================================================
-- 6. Row-Level Security (Supabase Note)
-- On Supabase we connect as 'postgres' (superuser), so FORCE ROW LEVEL SECURITY
-- is needed to apply RLS policies to the superuser itself.
-- The trust boundary is the SET LOCAL app.user_id / app.org_id GUCs that our
-- trusted_session() context manager injects at the start of every transaction.
-- =============================================================================

-- Chunks RLS
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS chunks_read ON chunks;
CREATE POLICY chunks_read ON chunks FOR SELECT USING (
    EXISTS (
        SELECT 1
        FROM users u
        JOIN organizations o ON o.org_id = u.org_id
        JOIN kbs k ON k.kb_id = chunks.kb_id AND k.org_id = o.org_id
        JOIN user_roles ur ON ur.user_id = u.user_id AND ur.org_id = u.org_id
        JOIN role_permissions rp ON rp.role_id = ur.role_id AND rp.org_id = ur.org_id
        JOIN kb_role_grants g ON g.kb_id = k.kb_id AND g.role_id = ur.role_id
                              AND g.permission_code = rp.permission_code
        WHERE u.user_id = current_setting('app.user_id', true)::uuid
          AND u.org_id  = current_setting('app.org_id',  true)::uuid
          AND u.status  = 'active'
          AND o.status  = 'active'
          AND k.status  = 'active'
          AND rp.permission_code = 'read'
          AND g.permission_code  = 'read'
    )
    AND EXISTS (
        SELECT 1 FROM blocks b
        WHERE b.block_id = chunks.block_id
          AND b.status = 'active'
          AND b.current_version_id = chunks.version_id
    )
);

-- Structured Records RLS
ALTER TABLE structured_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE structured_records FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS records_read ON structured_records;
CREATE POLICY records_read ON structured_records FOR SELECT USING (
    structured_records.status = 'active'
    AND EXISTS (
        SELECT 1
        FROM users u
        JOIN organizations o ON o.org_id = u.org_id
        JOIN kbs k ON k.kb_id = structured_records.kb_id AND k.org_id = o.org_id
        JOIN user_roles ur ON ur.user_id = u.user_id AND ur.org_id = u.org_id
        JOIN role_permissions rp ON rp.role_id = ur.role_id AND rp.org_id = ur.org_id
        JOIN kb_role_grants g ON g.kb_id = k.kb_id AND g.role_id = ur.role_id
                              AND g.permission_code = rp.permission_code
        WHERE u.user_id = current_setting('app.user_id', true)::uuid
          AND u.org_id  = current_setting('app.org_id',  true)::uuid
          AND u.status  = 'active'
          AND o.status  = 'active'
          AND k.status  = 'active'
          AND rp.permission_code = 'read'
          AND g.permission_code  = 'read'
    )
);

-- Transaction Logs RLS
ALTER TABLE transaction_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE transaction_logs FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS logs_read ON transaction_logs;
CREATE POLICY logs_read ON transaction_logs FOR SELECT USING (
    transaction_logs.status = 'active'
    AND EXISTS (
        SELECT 1
        FROM users u
        JOIN organizations o ON o.org_id = u.org_id
        JOIN kbs k ON k.kb_id = transaction_logs.kb_id AND k.org_id = o.org_id
        JOIN user_roles ur ON ur.user_id = u.user_id AND ur.org_id = u.org_id
        JOIN role_permissions rp ON rp.role_id = ur.role_id AND rp.org_id = ur.org_id
        JOIN kb_role_grants g ON g.kb_id = k.kb_id AND g.role_id = ur.role_id
                              AND g.permission_code = rp.permission_code
        WHERE u.user_id = current_setting('app.user_id', true)::uuid
          AND u.org_id  = current_setting('app.org_id',  true)::uuid
          AND u.status  = 'active'
          AND o.status  = 'active'
          AND k.status  = 'active'
          AND rp.permission_code = 'read'
          AND g.permission_code  = 'read'
    )
);

-- Allow SELECT on all other tables (policy engine reads these through the admin session)
ALTER TABLE kbs               ENABLE ROW LEVEL SECURITY;
ALTER TABLE kbs               FORCE ROW LEVEL SECURITY;
CREATE POLICY kbs_all         ON kbs               FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE sub_kbs           ENABLE ROW LEVEL SECURITY;
ALTER TABLE sub_kbs           FORCE ROW LEVEL SECURITY;
CREATE POLICY sub_kbs_all     ON sub_kbs           FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE users             ENABLE ROW LEVEL SECURITY;
ALTER TABLE users             FORCE ROW LEVEL SECURITY;
CREATE POLICY users_all       ON users             FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE organizations     ENABLE ROW LEVEL SECURITY;
ALTER TABLE organizations     FORCE ROW LEVEL SECURITY;
CREATE POLICY orgs_all        ON organizations     FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE roles             ENABLE ROW LEVEL SECURITY;
ALTER TABLE roles             FORCE ROW LEVEL SECURITY;
CREATE POLICY roles_all       ON roles             FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE permissions       ENABLE ROW LEVEL SECURITY;
ALTER TABLE permissions       FORCE ROW LEVEL SECURITY;
CREATE POLICY perms_all       ON permissions       FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE role_permissions  ENABLE ROW LEVEL SECURITY;
ALTER TABLE role_permissions  FORCE ROW LEVEL SECURITY;
CREATE POLICY rp_all          ON role_permissions  FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE user_roles        ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles        FORCE ROW LEVEL SECURITY;
CREATE POLICY ur_all          ON user_roles        FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE kb_role_grants    ENABLE ROW LEVEL SECURITY;
ALTER TABLE kb_role_grants    FORCE ROW LEVEL SECURITY;
CREATE POLICY krg_all         ON kb_role_grants    FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE blocks            ENABLE ROW LEVEL SECURITY;
ALTER TABLE blocks            FORCE ROW LEVEL SECURITY;
CREATE POLICY blocks_all      ON blocks            FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE versions          ENABLE ROW LEVEL SECURITY;
ALTER TABLE versions          FORCE ROW LEVEL SECURITY;
CREATE POLICY versions_all    ON versions          FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE provenance        ENABLE ROW LEVEL SECURITY;
ALTER TABLE provenance        FORCE ROW LEVEL SECURITY;
CREATE POLICY prov_all        ON provenance        FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE audit_events      ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_events      FORCE ROW LEVEL SECURITY;
CREATE POLICY audit_all       ON audit_events      FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE audit_chain_head  ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_chain_head  FORCE ROW LEVEL SECURITY;
CREATE POLICY head_all        ON audit_chain_head  FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE audit_checkpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_checkpoints FORCE ROW LEVEL SECURITY;
CREATE POLICY checkpoints_all ON audit_checkpoints FOR ALL USING (true) WITH CHECK (true);
