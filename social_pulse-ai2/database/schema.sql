-- ============================================================================
-- SocialPulse AI — Database Schema Setup (PostgreSQL)
-- ============================================================================

-- 1. Create User and Database (Run as superuser if needed)
-- CREATE USER socialpulse_user WITH PASSWORD 'your_secure_password_here';
-- CREATE DATABASE socialpulse_db OWNER socialpulse_user;
-- \c socialpulse_db;

-- Enable UUID extension if we want to generate UUIDs inside PostgreSQL
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. Create Tables

-- Table: posts
CREATE TABLE IF NOT EXISTS posts (
    post_id VARCHAR(128) PRIMARY KEY,
    platform VARCHAR(32) NOT NULL,
    topic VARCHAR(256),
    content_type VARCHAR(32),
    posted_at TIMESTAMPTZ NOT NULL,
    title TEXT,
    url TEXT,
    hashtags TEXT,
    caption_length INT,
    posting_hour INT,
    posting_day_of_week VARCHAR(16),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Table: engagement_metrics
CREATE TABLE IF NOT EXISTS engagement_metrics (
    metric_id SERIAL PRIMARY KEY,
    post_id VARCHAR(128) NOT NULL REFERENCES posts(post_id) ON DELETE CASCADE,
    snapshot_date DATE NOT NULL,
    views BIGINT DEFAULT 0,
    likes INT DEFAULT 0,
    comments INT DEFAULT 0,
    shares INT DEFAULT 0,
    saves INT DEFAULT 0,
    watch_time_minutes DOUBLE PRECISION DEFAULT 0.0,
    retention_rate DOUBLE PRECISION DEFAULT 0.0,
    followers_gained INT DEFAULT 0,
    engagement_rate DOUBLE PRECISION DEFAULT 0.0,
    viral_score DOUBLE PRECISION DEFAULT 0.0,
    CONSTRAINT uq_post_snapshot UNIQUE (post_id, snapshot_date)
);

-- Table: comments
CREATE TABLE IF NOT EXISTS comments (
    comment_id VARCHAR(128) PRIMARY KEY,
    post_id VARCHAR(128) NOT NULL REFERENCES posts(post_id) ON DELETE CASCADE,
    platform VARCHAR(32) NOT NULL,
    comment_text TEXT NOT NULL,
    comment_date TIMESTAMPTZ,
    likes INT DEFAULT 0,
    sentiment VARCHAR(32),
    emotion VARCHAR(32),
    processed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Table: ingestion_logs
CREATE TABLE IF NOT EXISTS ingestion_logs (
    log_id SERIAL PRIMARY KEY,
    platform VARCHAR(32) NOT NULL,
    run_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(16) NOT NULL,
    records_ingested INT DEFAULT 0,
    records_failed INT DEFAULT 0,
    records_skipped INT DEFAULT 0,
    duration_seconds DOUBLE PRECISION DEFAULT 0.0,
    error_message TEXT
);

-- Table: trends
CREATE TABLE IF NOT EXISTS trends (
    trend_id SERIAL PRIMARY KEY,
    topic VARCHAR(256) NOT NULL,
    platform VARCHAR(32),
    trend_date DATE NOT NULL,
    score DOUBLE PRECISION DEFAULT 0.0,
    source VARCHAR(64),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 3. Indexes for Analytics Performance
CREATE INDEX IF NOT EXISTS idx_posts_platform ON posts(platform);
CREATE INDEX IF NOT EXISTS idx_posts_topic ON posts(topic);
CREATE INDEX IF NOT EXISTS idx_posts_posted_at ON posts(posted_at);

CREATE INDEX IF NOT EXISTS idx_metrics_post_id ON engagement_metrics(post_id);
CREATE INDEX IF NOT EXISTS idx_metrics_snapshot_date ON engagement_metrics(snapshot_date);

CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments(post_id);
CREATE INDEX IF NOT EXISTS idx_comments_sentiment ON comments(sentiment);
CREATE INDEX IF NOT EXISTS idx_comments_emotion ON comments(emotion);
CREATE INDEX IF NOT EXISTS idx_comments_processed ON comments(processed);

CREATE INDEX IF NOT EXISTS idx_ingestion_platform ON ingestion_logs(platform);
CREATE INDEX IF NOT EXISTS idx_ingestion_run_at ON ingestion_logs(run_at);

CREATE INDEX IF NOT EXISTS idx_trends_topic ON trends(topic);
CREATE INDEX IF NOT EXISTS idx_trends_date ON trends(trend_date);

-- 4. Triggers to auto-update updated_at on posts table
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_posts_updated_at
    BEFORE UPDATE ON posts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 5. Business Intelligence View: v_post_performance
-- Joins posts with their most recent engagement metrics snapshot.
CREATE OR REPLACE VIEW v_post_performance AS
WITH latest_metrics AS (
    SELECT DISTINCT ON (post_id) *
    FROM engagement_metrics
    ORDER BY post_id, snapshot_date DESC
)
SELECT 
    p.post_id,
    p.platform,
    p.topic,
    p.content_type,
    p.posted_at,
    p.title,
    p.url,
    p.hashtags,
    p.caption_length,
    p.posting_hour,
    p.posting_day_of_week,
    m.snapshot_date AS metrics_updated_at,
    COALESCE(m.views, 0) AS views,
    COALESCE(m.likes, 0) AS likes,
    COALESCE(m.comments, 0) AS comments,
    COALESCE(m.shares, 0) AS shares,
    COALESCE(m.saves, 0) AS saves,
    COALESCE(m.watch_time_minutes, 0.0) AS watch_time_minutes,
    COALESCE(m.retention_rate, 0.0) AS retention_rate,
    COALESCE(m.followers_gained, 0) AS followers_gained,
    COALESCE(m.engagement_rate, 0.0) AS engagement_rate,
    COALESCE(m.viral_score, 0.0) AS viral_score
FROM posts p
LEFT JOIN latest_metrics m ON p.post_id = m.post_id;

-- 6. Schema Documentation Comments
COMMENT ON TABLE posts IS 'Stores core platform-agnostic metadata for social media posts.';
COMMENT ON TABLE engagement_metrics IS 'Stores daily historic snapshot metrics for post performance over time.';
COMMENT ON TABLE comments IS 'Stores user comments for natural language processing (sentiment/emotion).';
COMMENT ON TABLE ingestion_logs IS 'Tracks audit and performance metadata for ETL execution runs.';
COMMENT ON TABLE trends IS 'Tracks trending topics and external search/hashtag momentum score trends.';
COMMENT ON VIEW v_post_performance IS 'Aggregates posts with their latest metrics to simplify dashboarding and ML training.';
