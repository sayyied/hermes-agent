-- Learning System Tables for Honcho PostgreSQL
-- Integrates with existing Hermes-Honcho hybrid memory layer
-- Created: April 9, 2026

-- Enable pgvector extension if not already enabled
CREATE EXTENSION IF NOT EXISTS vector;

-- Table: reflections
-- Stores task reflections from the Autonomous Learning System
CREATE TABLE IF NOT EXISTS reflections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile VARCHAR(50) NOT NULL,  -- sayeeda, ada, makeda, amara, lakshmi, shifa, adila
    task_summary TEXT NOT NULL,
    what_went_wrong JSONB DEFAULT '[]',
    what_worked JSONB DEFAULT '[]',
    user_frustration TEXT,
    skill_candidate BOOLEAN DEFAULT FALSE,
    memory_priority VARCHAR(10) DEFAULT 'medium',  -- low, medium, high
    success BOOLEAN,  -- NEW: Did the task succeed?
    success_confidence FLOAT,  -- NEW: 0.0-1.0 confidence in success assessment
    error_rate FLOAT,  -- NEW: error_count / tool_count
    tool_calls JSONB DEFAULT '[]',  -- Tools used in this task
    raw_reflection TEXT,  -- Original reflection text
    reflection_id VARCHAR(50) UNIQUE,  -- refl_xxxxxxxx from file system
    created_at TIMESTAMP DEFAULT NOW(),
    embedding VECTOR(1536)  -- For semantic search of similar reflections
);

-- Index for fast profile lookups
CREATE INDEX IF NOT EXISTS idx_reflections_profile ON reflections(profile);
CREATE INDEX IF NOT EXISTS idx_reflections_skill_candidate ON reflections(skill_candidate) WHERE skill_candidate = TRUE;
CREATE INDEX IF NOT EXISTS idx_reflections_created_at ON reflections(created_at);

-- Table: council_patterns
-- Cross-validated patterns detected across multiple profiles
CREATE TABLE IF NOT EXISTS council_patterns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    theme VARCHAR(200) NOT NULL,  -- Pattern description
    frequency INT DEFAULT 1,  -- How many times seen
    confidence FLOAT DEFAULT 0.5,  -- 0.0-1.0
    source_profiles JSONB DEFAULT '[]',  -- Which profiles hit this pattern
    source_reflections JSONB DEFAULT '[]',  -- Reflection IDs that contributed
    suggested_action VARCHAR(50),  -- create_skill, add_guardrail, add_memory
    validated BOOLEAN DEFAULT FALSE,  -- TRUE when 2+ profiles confirm
    validation_count INT DEFAULT 0,  -- Number of profiles that confirmed
    severity VARCHAR(20) DEFAULT 'medium',  -- low, medium, high, critical
    decay_factor FLOAT DEFAULT 1.0,  -- Temporal decay: 0.95^days_since_last_seen
    created_at TIMESTAMP DEFAULT NOW(),
    last_seen TIMESTAMP DEFAULT NOW(),
    embedding VECTOR(1536)  -- For semantic pattern matching
);

-- Index for pattern validation
CREATE INDEX IF NOT EXISTS idx_council_patterns_validated ON council_patterns(validated) WHERE validated = TRUE;
CREATE INDEX IF NOT EXISTS idx_council_patterns_last_seen ON council_patterns(last_seen);

-- Table: council_guardrails
-- Guardrails distributed across all profiles
CREATE TABLE IF NOT EXISTS council_guardrails (
    id VARCHAR(50) PRIMARY KEY,  -- e.g., "gateway-kill", "ssh-key-deletion"
    name VARCHAR(200) NOT NULL,
    pattern TEXT NOT NULL,  -- Regex pattern
    severity VARCHAR(20) NOT NULL,  -- critical, high, medium, low
    suggestion TEXT,
    auto_correct BOOLEAN DEFAULT FALSE,
    correction_template TEXT,
    source VARCHAR(50) DEFAULT 'hardcoded',  -- hardcoded, auto_detected, user_added
    source_pattern_id UUID REFERENCES council_patterns(id),
    distributed_to JSONB DEFAULT '[]',  -- Profiles that have this rule
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Index for active guardrails
CREATE INDEX IF NOT EXISTS idx_council_guardrails_active ON council_guardrails(active) WHERE active = TRUE;
CREATE INDEX IF NOT EXISTS idx_council_guardrails_severity ON council_guardrails(severity);

-- Table: tool_metrics
-- Per-tool performance tracking across profiles
CREATE TABLE IF NOT EXISTS tool_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tool_name VARCHAR(100) NOT NULL,
    profile VARCHAR(50),  -- NULL for aggregate metrics
    success_count INT DEFAULT 0,
    failure_count INT DEFAULT 0,
    total_calls INT DEFAULT 0,
    success_rate FLOAT GENERATED ALWAYS AS (
        CASE WHEN total_calls > 0 THEN success_count::FLOAT / total_calls ELSE 0 END
    ) STORED,
    avg_latency_ms FLOAT,
    p95_latency_ms FLOAT,
    last_success TIMESTAMP,
    last_failure TIMESTAMP,
    error_patterns JSONB DEFAULT '{}',  -- {"timeout": 5, "permission_denied": 3}
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Unique constraint: one row per tool+profile combination
CREATE UNIQUE INDEX IF NOT EXISTS idx_tool_metrics_unique ON tool_metrics(tool_name, COALESCE(profile, ''));

-- Table: learning_sync_log
-- Tracks what learnings have been distributed to which profiles
CREATE TABLE IF NOT EXISTS learning_sync_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sync_type VARCHAR(50) NOT NULL,  -- pattern, guardrail, reflection
    source_id UUID NOT NULL,  -- ID of pattern/guardrail/reflection
    target_profile VARCHAR(50) NOT NULL,
    sync_status VARCHAR(20) DEFAULT 'pending',  -- pending, synced, failed
    sync_error TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    synced_at TIMESTAMP
);

-- Index for sync status
CREATE INDEX IF NOT EXISTS idx_learning_sync_log_status ON learning_sync_log(sync_status);
CREATE INDEX IF NOT EXISTS idx_learning_sync_log_profile ON learning_sync_log(target_profile);

-- Table: domain_specialists
-- Tracks which profile is expert in which domain
CREATE TABLE IF NOT EXISTS domain_specialists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile VARCHAR(50) NOT NULL,
    domain VARCHAR(100) NOT NULL,  -- code, research, narrative, finance, wellness, quality, orchestration
    expertise_score FLOAT DEFAULT 0.0,  -- Based on reflection success rates
    reflection_count INT DEFAULT 0,
    success_count INT DEFAULT 0,
    last_active TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Unique constraint: one row per profile+domain
CREATE UNIQUE INDEX IF NOT EXISTS idx_domain_specialists_unique ON domain_specialists(profile, domain);

-- Insert default domain specializations
INSERT INTO domain_specialists (profile, domain, expertise_score) VALUES
    ('ada', 'code', 0.8),
    ('ada', 'system', 0.8),
    ('makeda', 'research', 0.8),
    ('amara', 'narrative', 0.8),
    ('lakshmi', 'finance', 0.8),
    ('shifa', 'wellness', 0.8),
    ('adila', 'quality', 0.8),
    ('sayeeda', 'orchestration', 0.9)
ON CONFLICT (profile, domain) DO NOTHING;

-- Comments for documentation
COMMENT ON TABLE reflections IS 'Task reflections from the Autonomous Learning System (ALS)';
COMMENT ON TABLE council_patterns IS 'Cross-validated patterns detected across multiple profiles';
COMMENT ON TABLE council_guardrails IS 'Guardrails distributed across all profiles';
COMMENT ON TABLE tool_metrics IS 'Per-tool performance tracking across profiles';
COMMENT ON TABLE learning_sync_log IS 'Tracks distribution of learnings to profiles';
COMMENT ON TABLE domain_specialists IS 'Profile expertise tracking by domain';

-- Grant permissions (adjust as needed)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO hermes;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO hermes;
