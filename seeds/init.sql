-- Create tables if they don't exist
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS watermarks (
    id SERIAL PRIMARY KEY,
    consumer_id VARCHAR(255) NOT NULL UNIQUE,
    last_exported_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Create index on updated_at
CREATE INDEX IF NOT EXISTS idx_users_updated_at ON users(updated_at);

-- Create index on is_deleted for faster filtering
CREATE INDEX IF NOT EXISTS idx_users_is_deleted ON users(is_deleted);

-- Function to generate random timestamp within last 30 days
CREATE OR REPLACE FUNCTION random_timestamp(days_ago integer)
RETURNS TIMESTAMP WITH TIME ZONE AS $$
BEGIN
    RETURN NOW() - (random() * days_ago * interval '1 day');
END;
$$ LANGUAGE plpgsql;

-- Function to seed data (idempotent)
CREATE OR REPLACE FUNCTION seed_users()
RETURNS void AS $$
DECLARE
    user_count integer;
    target_count integer := 100000;
    i integer;
    first_name text;
    last_name text;
    user_email text;
    created_ts TIMESTAMP WITH TIME ZONE;
    updated_ts TIMESTAMP WITH TIME ZONE;
    is_deleted_flag boolean;
BEGIN
    -- Check current count
    SELECT COUNT(*) INTO user_count FROM users;
    
    -- Only seed if we have less than target
    IF user_count < target_count THEN
        FOR i IN 1..(target_count - user_count) LOOP
            -- Generate random name
            first_name := 'User' || floor(random() * 1000)::text;
            last_name := 'LastName' || floor(random() * 1000)::text;
            
            -- Generate unique email
            user_email := 'user' || (user_count + i) || '@example.com';
            
            -- Generate random timestamp within last 30 days
            created_ts := NOW() - (random() * 30 * interval '1 day');
            
            -- updated_at should be >= created_at
            updated_ts := created_ts + (random() * 10 * interval '1 day');
            
            -- 1% chance of being deleted
            is_deleted_flag := random() < 0.01;
            
            -- Insert user
            INSERT INTO users (name, email, created_at, updated_at, is_deleted)
            VALUES (
                first_name || ' ' || last_name,
                user_email,
                created_ts,
                updated_ts,
                is_deleted_flag
            );
        END LOOP;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Execute seed function
SELECT seed_users();

-- Drop seed function (cleanup)
DROP FUNCTION IF EXISTS seed_users();
DROP FUNCTION IF EXISTS random_timestamp;

-- Simple verification with SELECT (no RAISE statements)
SELECT COUNT(*) as total_users FROM users;
SELECT COUNT(*) as deleted_users FROM users WHERE is_deleted = TRUE;
