# Java Fresher Job Tracker

A lightweight, Docker-ready automated job tracker that collects recent **LinkedIn Java fresher / entry-level jobs in India**, filters them by actual job description (`fresher`, `0-1`, `trainee`, `new graduate`, + `Java`), stores unique jobs in **Supabase PostgreSQL**, sends a simple HTML email alert via **Google Apps Script**, and serves a static **HTML/CSS/JS** dashboard.

---

## Architecture

1. **Scraper (`scraper/`)**: Fetches past-24h LinkedIn listings across India, fetches full job descriptions to reject experienced roles, and inserts new matches into Supabase.
2. **Database (`database/schema.sql`)**: Supabase PostgreSQL (`jobs`, `email_logs`, `scraper_logs`) with Row Level Security (RLS) and duplicate protection on `(source, job_url)`.
3. **Email (`scraper/email_service.py`)**: Sends a simple HTML digest via Google Apps Script HTTPS Webhook (`GMAIL_WEBHOOK_URL`) only when new jobs are found.
4. **Server & Frontend (`server.py`, `frontend/`)**: Lightweight `ThreadingHTTPServer` serving the static dashboard at `/` and triggering the scraper asynchronously at `/cron`.

---

## Run Locally or with Docker

### Option 1: Docker
```bash
docker build -t job-bot .
docker run --env-file .env -p 10000:10000 job-bot
```

### Option 2: Python Directly
```bash
pip install -r requirements.txt
python server.py
```

- Dashboard: `http://localhost:8000` (or `:10000` in Docker)
- Trigger scrape: `GET /cron`
- Health check: `GET /health`
