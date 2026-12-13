-- =============================================================================
-- GovRAG Row-Level Security Policies and Privileges
-- =============================================================================

-- 1. Privilege Grants and Restrictions for govrag_app
-- Revoke direct table creation/insert on kbs and sub_kbs
REVOKE INSERT ON kbs FROM govrag_app;
REVOKE INSERT ON sub_kbs FROM govrag_app;
GRANT EXECUTE ON FUNCTION provision_kb TO govrag_app;
GRANT EXECUTE ON FUNCTION delete_kb TO govrag_app;

-- Grant appropriate DML on other tables
GRANT SELECT, INSERT, UPDATE ON blocks, versions, chunks TO govrag_app;
GRANT SELECT, INSERT, UPDATE ON structured_records TO govrag_app;
GRANT SELECT, INSERT, UPDATE ON transaction_logs TO govrag_app;
GRANT SELECT, INSERT, DELETE ON provenance TO govrag_app;

GRANT SELECT ON kbs, sub_kbs, users, roles, permissions,
    role_permissions, user_roles, kb_role_grants, organizations TO govrag_app;
GRANT INSERT, UPDATE, DELETE ON kb_role_grants TO govrag_app;
GRANT INSERT, UPDATE, DELETE ON user_roles TO govrag_app;
GRANT INSERT, UPDATE, DELETE ON role_permissions TO govrag_app;

GRANT INSERT ON audit_events TO govrag_app;
GRANT SELECT, UPDATE ON audit_chain_head TO govrag_app;
GRANT SELECT, INSERT ON audit_checkpoints TO govrag_app;

-- 2. Chunks Table RLS
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS chunks_read ON chunks;
CREATE POLICY chunks_read ON chunks FOR SELECT USING (
    -- 1. Caller has effective 'read' permission on this chunk's KB:
    --    active user, active org, active KB, matching org, role capability + KB grant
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
          AND u.org_id = current_setting('app.org_id', true)::uuid
          AND u.status = 'active'
          AND o.status = 'active'
          AND k.status = 'active'
          AND rp.permission_code = 'read'
          AND g.permission_code = 'read'
    )
    -- 2. Block is active and chunk belongs to the current approved version
    AND EXISTS (
        SELECT 1 FROM blocks b
        WHERE b.block_id = chunks.block_id
          AND b.status = 'active'
          AND b.current_version_id = chunks.version_id
    )
    -- 3. Derived items: caller must be able to read every live source KB
    AND NOT EXISTS (
        SELECT 1 FROM provenance p
        JOIN kbs sk ON sk.kb_id = p.source_kb_id
        WHERE p.derived_block_id = chunks.block_id
          AND (
              sk.status != 'active'
              OR NOT EXISTS (
                  SELECT 1
                  FROM users u2
                  JOIN organizations o2 ON o2.org_id = u2.org_id
                  JOIN user_roles ur2 ON ur2.user_id = u2.user_id AND ur2.org_id = u2.org_id
                  JOIN role_permissions rp2 ON rp2.role_id = ur2.role_id AND rp2.org_id = ur2.org_id
                  JOIN kb_role_grants sg ON sg.kb_id = sk.kb_id AND sg.role_id = ur2.role_id
                                         AND sg.permission_code = rp2.permission_code
                  WHERE u2.user_id = current_setting('app.user_id', true)::uuid
                    AND u2.status = 'active'
                    AND o2.status = 'active'
                    AND rp2.permission_code = 'read'
                    AND sg.permission_code = 'read'
              )
          )
    )
);

-- 3. Structured Records Table RLS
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
          AND u.org_id = current_setting('app.org_id', true)::uuid
          AND u.status = 'active'
          AND o.status = 'active'
          AND k.status = 'active'
          AND rp.permission_code = 'read'
          AND g.permission_code = 'read'
    )
);

-- 4. Transaction Logs Table RLS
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
          AND u.org_id = current_setting('app.org_id', true)::uuid
          AND u.status = 'active'
          AND o.status = 'active'
          AND k.status = 'active'
          AND rp.permission_code = 'read'
          AND g.permission_code = 'read'
    )
);
