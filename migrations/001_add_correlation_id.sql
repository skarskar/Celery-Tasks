-- Migration: Add correlation_id to task tracking tables
-- Description: Adds correlation_id column to celery_taskstate and task_progress tables
-- Date: 2025-11-29

-- Add correlation_id to celery_taskstate table (if using database backend)
ALTER TABLE celery_taskstate ADD COLUMN IF NOT EXISTS correlation_id VARCHAR(36);
CREATE INDEX IF NOT EXISTS idx_celery_taskstate_correlation_id ON celery_taskstate(correlation_id);

-- Add correlation_id to task_progress table
ALTER TABLE task_progress ADD COLUMN IF NOT EXISTS correlation_id VARCHAR(36);
CREATE INDEX IF NOT EXISTS idx_task_progress_correlation_id ON task_progress(correlation_id);
CREATE INDEX IF NOT EXISTS idx_task_progress_task_id_correlation_id ON task_progress(task_id, correlation_id);

-- Add created_at timestamp to task_progress for better tracking
ALTER TABLE task_progress ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE task_progress ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

-- Create a view to correlate task_id with correlation_id
CREATE OR REPLACE VIEW task_correlation AS
SELECT DISTINCT task_id, correlation_id 
FROM task_progress
WHERE correlation_id IS NOT NULL;
