-- Database initialization script
-- Creates the restricted application role (govrag_app)
-- and enables required extensions.
-- Runs once on first container startup.

-- Extensions (owned by govrag_admin / superuser)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Application role: restricted, no superuser, cannot bypass RLS
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'govrag_app') THEN
        CREATE ROLE govrag_app WITH LOGIN PASSWORD 'app_dev_password' NOBYPASSRLS;
    END IF;
END
$$;

-- Grant connect
GRANT CONNECT ON DATABASE govrag TO govrag_app;

-- Grant usage on public schema
GRANT USAGE ON SCHEMA public TO govrag_app;

-- NOTE: Table-level grants and RLS policies are applied by Alembic migrations
-- after tables are created. This script only establishes the role.
