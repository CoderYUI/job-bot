-- ==============================================================================
-- Java Fresher Job Tracker: Supabase PostgreSQL Schema
-- ==============================================================================
-- Run in Supabase Dashboard -> SQL Editor -> New Query.

CREATE TABLE IF NOT EXISTS public.jobs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source TEXT NOT NULL,
    source_job_id TEXT,
    job_title TEXT NOT NULL,
    company TEXT,
    location TEXT,
    description TEXT,
    job_url TEXT NOT NULL,
    experience TEXT,
    employment_type TEXT,
    posted_at TIMESTAMPTZ,
    discovered_at TIMESTAMPTZ DEFAULT NOW(),
    is_java_related BOOLEAN DEFAULT TRUE,
    is_fresher_friendly BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT jobs_source_url_unique UNIQUE (source, job_url)
);

CREATE INDEX IF NOT EXISTS jobs_posted_at_idx ON public.jobs (posted_at DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS jobs_discovered_at_idx ON public.jobs (discovered_at DESC);
CREATE INDEX IF NOT EXISTS jobs_source_idx ON public.jobs (source);
CREATE INDEX IF NOT EXISTS jobs_company_idx ON public.jobs (company);
CREATE INDEX IF NOT EXISTS jobs_fresher_idx ON public.jobs (is_fresher_friendly);

CREATE TABLE IF NOT EXISTS public.email_logs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job_id BIGINT REFERENCES public.jobs(id) ON DELETE CASCADE,
    recipient_email TEXT NOT NULL,
    sent_at TIMESTAMPTZ DEFAULT NOW(),
    status TEXT DEFAULT 'sent',
    error_message TEXT,
    CONSTRAINT email_logs_job_recipient_unique UNIQUE (job_id, recipient_email)
);

CREATE INDEX IF NOT EXISTS email_logs_sent_at_idx ON public.email_logs (sent_at DESC);
CREATE INDEX IF NOT EXISTS email_logs_status_idx ON public.email_logs (status);

CREATE TABLE IF NOT EXISTS public.scraper_logs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source TEXT NOT NULL,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    jobs_found INTEGER DEFAULT 0,
    jobs_added INTEGER DEFAULT 0,
    status TEXT DEFAULT 'running',
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS scraper_logs_started_at_idx ON public.scraper_logs (started_at DESC);
CREATE INDEX IF NOT EXISTS scraper_logs_source_idx ON public.scraper_logs (source);

-- Row Level Security (RLS)
ALTER TABLE public.jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.email_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scraper_logs ENABLE ROW LEVEL SECURITY;

GRANT SELECT ON public.jobs TO anon, authenticated;
DROP POLICY IF EXISTS "Allow public and authenticated read of jobs" ON public.jobs;
DROP POLICY IF EXISTS "Authenticated users can view jobs" ON public.jobs;
CREATE POLICY "Allow public and authenticated read of jobs"
    ON public.jobs
    FOR SELECT
    TO anon, authenticated
    USING (true);

REVOKE INSERT, UPDATE, DELETE ON public.jobs FROM anon, authenticated;
REVOKE ALL ON public.email_logs FROM anon, authenticated;
REVOKE ALL ON public.scraper_logs FROM anon, authenticated;

GRANT ALL ON public.jobs TO service_role;
GRANT ALL ON public.email_logs TO service_role;
GRANT ALL ON public.scraper_logs TO service_role;
