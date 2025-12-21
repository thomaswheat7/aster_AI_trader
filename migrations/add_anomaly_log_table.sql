-- Migration: Add anomaly_log table for tracking detected market anomalies
-- Date: 2025-12-21
-- Description: Creates meta.anomaly_log table with permanent retention

-- Create meta schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS meta;

-- Create anomaly_log table
CREATE TABLE IF NOT EXISTS meta.anomaly_log (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    anomaly_type VARCHAR(50) NOT NULL,  -- PRICE_SPIKE, VOLUME_SPIKE, FUNDING_EXTREME, WHALE_TRADE
    symbol VARCHAR(20),                  -- BTC, ETH, SOL, HYPE, ZEC, or NULL for market-wide
    severity VARCHAR(20) NOT NULL,       -- MEDIUM, HIGH, CRITICAL
    details JSONB,                       -- Flexible storage for anomaly-specific data
    analyzed_by_ai BOOLEAN DEFAULT FALSE, -- Has Haiku analyzed this?
    ai_assessment TEXT,                  -- Haiku's interpretation
    escalated BOOLEAN DEFAULT FALSE,     -- Was this escalated to Sonnet?
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for efficient queries
CREATE INDEX IF NOT EXISTS idx_anomaly_log_timestamp
    ON meta.anomaly_log(timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_anomaly_log_type_symbol
    ON meta.anomaly_log(anomaly_type, symbol);

CREATE INDEX IF NOT EXISTS idx_anomaly_log_severity
    ON meta.anomaly_log(severity)
    WHERE severity IN ('HIGH', 'CRITICAL');

CREATE INDEX IF NOT EXISTS idx_anomaly_log_analyzed
    ON meta.anomaly_log(analyzed_by_ai)
    WHERE analyzed_by_ai = FALSE;

CREATE INDEX IF NOT EXISTS idx_anomaly_log_escalated
    ON meta.anomaly_log(escalated)
    WHERE escalated = TRUE;

-- Grant permissions to crypto_bot user
GRANT USAGE ON SCHEMA meta TO crypto_bot;
GRANT SELECT, INSERT, UPDATE ON meta.anomaly_log TO crypto_bot;
GRANT USAGE, SELECT ON SEQUENCE meta.anomaly_log_id_seq TO crypto_bot;

-- Add comment
COMMENT ON TABLE meta.anomaly_log IS 'Stores detected market anomalies with permanent retention. Used by anomaly detector and Haiku Scout.';

-- Verify table creation
SELECT
    schemaname,
    tablename,
    tableowner
FROM pg_tables
WHERE schemaname = 'meta'
    AND tablename = 'anomaly_log';

-- Show sample of recent anomalies (will be empty on first run)
SELECT COUNT(*) as total_anomalies FROM meta.anomaly_log;
