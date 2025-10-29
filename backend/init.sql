-- Initial database setup for CivicEye
-- This script creates the basic database structure and initial data

-- Create database if it doesn't exist (for local development)
-- Note: This won't work in managed databases like RDS
-- CREATE DATABASE IF NOT EXISTS civiceye;

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create enum types
DO $$ BEGIN
    CREATE TYPE complaint_status AS ENUM ('submitted', 'under_review', 'in_progress', 'resolved', 'closed');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE complaint_priority AS ENUM ('low', 'medium', 'high', 'urgent');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('citizen', 'admin', 'moderator');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Create indexes for performance (will be created by Alembic migrations)
-- These are here as reference for manual setup if needed

-- Spatial indexes for location-based queries
-- CREATE INDEX IF NOT EXISTS idx_complaints_location ON complaints USING GIST (ST_Point(longitude, latitude));

-- Performance indexes
-- CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints (status);
-- CREATE INDEX IF NOT EXISTS idx_complaints_category ON complaints (category);
-- CREATE INDEX IF NOT EXISTS idx_complaints_created_at ON complaints (created_at);
-- CREATE INDEX IF NOT EXISTS idx_complaints_user_id ON complaints (user_id);

-- Full-text search indexes
-- CREATE INDEX IF NOT EXISTS idx_complaints_search ON complaints USING GIN (to_tsvector('english', title || ' ' || COALESCE(description, '') || ' ' || COALESCE(address, '')));

-- Insert default complaint categories
INSERT INTO complaint_categories (id, name, description, icon, color, is_active, sort_order) VALUES
    (uuid_generate_v4(), 'Roads', 'Road infrastructure issues including potholes, cracks, and maintenance', 'road', '#FF6B35', true, 1),
    (uuid_generate_v4(), 'Garbage', 'Waste management and sanitation issues', 'trash', '#4ECDC4', true, 2),
    (uuid_generate_v4(), 'Traffic Signals', 'Traffic light malfunctions and timing issues', 'traffic-light', '#45B7D1', true, 3),
    (uuid_generate_v4(), 'Street Lights', 'Street lighting problems and outages', 'lightbulb', '#F7DC6F', true, 4),
    (uuid_generate_v4(), 'Water Issues', 'Water supply, drainage, and flooding problems', 'water', '#3498DB', true, 5),
    (uuid_generate_v4(), 'Parks', 'Public park maintenance and safety issues', 'tree', '#27AE60', true, 6),
    (uuid_generate_v4(), 'Noise', 'Noise pollution and disturbance complaints', 'volume-x', '#E74C3C', true, 7),
    (uuid_generate_v4(), 'Other', 'Other civic issues not covered by specific categories', 'help-circle', '#95A5A6', true, 8)
ON CONFLICT (name) DO NOTHING;

-- Create admin user (password: admin123 - CHANGE IN PRODUCTION)
-- Password hash for 'admin123' using bcrypt
INSERT INTO users (id, email, name, role, password_hash, is_active, created_at) VALUES
    (uuid_generate_v4(), 'admin@civiceye.com', 'System Administrator', 'admin', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBdXzgVkzIBHyW', true, NOW())
ON CONFLICT (email) DO NOTHING;

-- Create sample data for development (only in development environment)
-- This will be controlled by environment variables in the application