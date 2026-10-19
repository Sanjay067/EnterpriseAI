-- =============================================================================
-- GovRAG Database Functions and Triggers
-- =============================================================================

-- 1. Atomic KB Provisioning
CREATE OR REPLACE FUNCTION provision_kb(
    p_org_id UUID,
    p_name TEXT,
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

-- 2. Deferred constraint trigger: verify exactly 3 typed sub-KBs exist at commit
CREATE OR REPLACE FUNCTION trg_verify_sub_kb_cardinality()
RETURNS TRIGGER AS $$
DECLARE
    v_count INT;
    v_kb_status lifecycle_status;
BEGIN
    -- If the parent KB is deleted, soft-deleted sub-KBs are expected
    SELECT status INTO v_kb_status FROM kbs WHERE kb_id = NEW.kb_id;
    IF v_kb_status = 'deleted' THEN
        RETURN NEW;
    END IF;

    SELECT COUNT(DISTINCT type) INTO v_count
    FROM sub_kbs WHERE kb_id = NEW.kb_id AND status != 'deleted';

    IF v_count != 3 THEN
        RAISE EXCEPTION 'KB % must have exactly 3 active sub-KBs of distinct types (found %)', NEW.kb_id, v_count;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_sub_kb_cardinality ON sub_kbs;
CREATE CONSTRAINT TRIGGER trg_sub_kb_cardinality
AFTER INSERT OR UPDATE OR DELETE ON sub_kbs
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION trg_verify_sub_kb_cardinality();

-- 3. Prevent sub-KB type mutation
CREATE OR REPLACE FUNCTION trg_prevent_sub_kb_type_change()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.type != NEW.type THEN
        RAISE EXCEPTION 'Sub-KB type is immutable. Cannot change % to %', OLD.type, NEW.type;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_sub_kb_type_immutable ON sub_kbs;
CREATE TRIGGER trg_sub_kb_type_immutable
BEFORE UPDATE ON sub_kbs
FOR EACH ROW EXECUTE FUNCTION trg_prevent_sub_kb_type_change();

-- 4. Transaction log event data immutability
CREATE OR REPLACE FUNCTION trg_txlog_append_only()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.event_payload IS DISTINCT FROM NEW.event_payload
       OR OLD.occurred_at IS DISTINCT FROM NEW.occurred_at
       OR OLD.event_type IS DISTINCT FROM NEW.event_type
       OR OLD.actor_identifier IS DISTINCT FROM NEW.actor_identifier
       OR OLD.target_identifier IS DISTINCT FROM NEW.target_identifier THEN
        RAISE EXCEPTION 'Transaction log event data is immutable. Only status may be updated.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_txlog_immutable_data ON transaction_logs;
CREATE TRIGGER trg_txlog_immutable_data
BEFORE UPDATE ON transaction_logs
FOR EACH ROW EXECUTE FUNCTION trg_txlog_append_only();

-- 5. Authorization Epoch Triggers
-- Increment kbs.auth_epoch on grant changes
CREATE OR REPLACE FUNCTION trg_increment_kb_auth_epoch()
RETURNS TRIGGER AS $$
DECLARE
    v_kb_id UUID;
BEGIN
    v_kb_id := COALESCE(NEW.kb_id, OLD.kb_id);
    UPDATE kbs SET auth_epoch = auth_epoch + 1, updated_at = now()
    WHERE kb_id = v_kb_id;
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_grant_epoch ON kb_role_grants;
CREATE TRIGGER trg_grant_epoch
AFTER INSERT OR UPDATE OR DELETE ON kb_role_grants
FOR EACH ROW EXECUTE FUNCTION trg_increment_kb_auth_epoch();

-- Increment kbs.auth_epoch on KB or sub-KB status change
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
AFTER UPDATE ON kbs
FOR EACH ROW EXECUTE FUNCTION trg_kb_status_epoch();

DROP TRIGGER IF EXISTS trg_sub_kb_lifecycle_epoch ON sub_kbs;
CREATE TRIGGER trg_sub_kb_lifecycle_epoch
AFTER UPDATE ON sub_kbs
FOR EACH ROW EXECUTE FUNCTION trg_kb_status_epoch();

-- Increment organizations.org_auth_epoch on org-wide auth changes
CREATE OR REPLACE FUNCTION trg_increment_org_auth_epoch()
RETURNS TRIGGER AS $$
DECLARE
    v_org_id UUID;
BEGIN
    v_org_id := COALESCE(NEW.org_id, OLD.org_id);
    UPDATE organizations SET org_auth_epoch = org_auth_epoch + 1
    WHERE org_id = v_org_id;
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

-- Trigger: user status change increments org epoch
CREATE OR REPLACE FUNCTION trg_user_status_org_epoch()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status IS DISTINCT FROM NEW.status THEN
        UPDATE organizations SET org_auth_epoch = org_auth_epoch + 1
        WHERE org_id = NEW.org_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_user_status_epoch ON users;
CREATE TRIGGER trg_user_status_epoch
AFTER UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION trg_user_status_org_epoch();

-- 6. Audit Immutability Trigger
CREATE OR REPLACE FUNCTION trg_audit_immutable()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Audit events are append-only. UPDATE and DELETE are prohibited.';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_events_immutable ON audit_events;
CREATE TRIGGER trg_audit_events_immutable
BEFORE UPDATE OR DELETE ON audit_events
FOR EACH ROW EXECUTE FUNCTION trg_audit_immutable();

-- 7. Atomic Soft-Deletion Cascade (Invariant I9)
CREATE OR REPLACE FUNCTION delete_kb(p_kb_id UUID)
RETURNS VOID AS $$
BEGIN
    -- 1. Soft delete logical KB
    UPDATE kbs SET status = 'deleted', updated_at = now()
    WHERE kb_id = p_kb_id;

    -- 2. Soft delete sub-KBs
    UPDATE sub_kbs SET status = 'deleted'
    WHERE kb_id = p_kb_id;

    -- 3. Soft delete blocks
    UPDATE blocks SET status = 'deleted', updated_at = now()
    WHERE kb_id = p_kb_id;

    -- 4. Soft delete structured records
    UPDATE structured_records SET status = 'deleted', updated_at = now()
    WHERE kb_id = p_kb_id;

    -- 5. Soft delete transaction logs
    UPDATE transaction_logs SET status = 'deleted'
    WHERE kb_id = p_kb_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
