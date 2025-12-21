-- Migration: Add analyzed_by_haiku tracking to news_events
-- Date: 2025-12-21
-- Description: Tracks whether Haiku Scout has assessed this news in its 5-minute cycle

-- Add analyzed_by_haiku column (tracks if news has been included in a Haiku Scout cycle)
ALTER TABLE sentiment.news_events
ADD COLUMN IF NOT EXISTS analyzed_by_haiku BOOLEAN DEFAULT FALSE;

-- Add index for efficient querying of unanalyzed news
CREATE INDEX IF NOT EXISTS idx_news_analyzed_by_haiku
    ON sentiment.news_events(analyzed_by_haiku, published_at DESC)
    WHERE analyzed_by_haiku = FALSE AND sentiment_score IS NOT NULL;

-- Comment
COMMENT ON COLUMN sentiment.news_events.analyzed_by_haiku IS 'Has Haiku Scout assessed this news in its 5-minute anomaly analysis cycle?';

-- Verify
SELECT
    column_name,
    data_type,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_schema = 'sentiment'
    AND table_name = 'news_events'
    AND column_name = 'analyzed_by_haiku';
