-- Run by db/setup.py as the PostgreSQL admin. Safe to rerun.
\set ON_ERROR_STOP on
\getenv loader_password GAMESCOPE_PASSWORD
\getenv reader_password GAMESCOPE_READER_PASSWORD

-- Never take over a database this script didn't create.
DO $$
BEGIN
    IF EXISTS (
        SELECT FROM pg_database WHERE datname = 'gamescope'
        AND pg_get_userbyid(datdba) <> 'gamescope'
    ) THEN
        RAISE EXCEPTION 'A different database called gamescope already exists';
    END IF;
END $$;

SELECT format('CREATE ROLE %I LOGIN', name)
FROM (VALUES ('gamescope'), ('gamescope_reader')) AS roles (name)
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = name) \gexec

ALTER ROLE gamescope PASSWORD :'loader_password';
ALTER ROLE gamescope_reader PASSWORD :'reader_password';
-- The AI analyst's user: reads only, and can't hold up the database with a slow query.
ALTER ROLE gamescope_reader SET default_transaction_read_only = on;
ALTER ROLE gamescope_reader SET statement_timeout = '15s';

SELECT 'CREATE DATABASE gamescope OWNER gamescope ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'gamescope') \gexec

REVOKE ALL ON DATABASE gamescope FROM PUBLIC;
GRANT CONNECT ON DATABASE gamescope TO gamescope_reader;
