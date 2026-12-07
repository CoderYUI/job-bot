"""
Database integration module for Supabase PostgreSQL via PostgREST REST API.
Handles duplicate checks, job insertion, email logs, and scraper run metrics.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import requests

from scraper.config import SUPABASE_URL, SUPABASE_SECRET_KEY

logger = logging.getLogger("job_tracker.database")


class SupabaseDatabase:
    def __init__(self, url: str, secret_key: str):
        self.url = url.rstrip("/")
        self.secret_key = secret_key
        self.rest_url = f"{self.url}/rest/v1"
        self.headers = {
            "apikey": self.secret_key,
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }
        self.is_configured = bool(self.url and self.secret_key)
        if not self.is_configured:
            logger.warning("Supabase URL or Secret Key not configured. Running in mock DB mode.")

    def job_exists(self, source: str, job_url: str) -> bool:
        """Checks if (source, job_url) already exists in public.jobs."""
        if not self.is_configured or not job_url:
            return False

        try:
            res = requests.get(
                f"{self.rest_url}/jobs",
                headers=self.headers,
                params={"source": f"eq.{source}", "job_url": f"eq.{job_url}", "select": "id"},
                timeout=10,
            )
            if res.status_code == 200:
                return len(res.json()) > 0
        except Exception as e:
            logger.debug(f"Duplicate check error for {job_url}: {e}")
        return False

    def insert_if_new(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Inserts a job into 'jobs' only if (source, job_url) does not already exist."""
        if not self.is_configured:
            logger.info(f"[MOCK DB] Would insert: {job_data.get('job_title')} at {job_data.get('company')}")
            return {"id": 999999, **job_data}

        source = job_data.get("source", "")
        job_url = job_data.get("job_url", "")
        if self.job_exists(source, job_url):
            return None

        try:
            custom_headers = {
                **self.headers,
                "Prefer": "return=representation,resolution=ignore-duplicates",
            }
            res = requests.post(f"{self.rest_url}/jobs", headers=custom_headers, json=job_data, timeout=15)
            if res.status_code in (200, 201):
                records = res.json()
                if records:
                    inserted = records[0]
                    logger.info(f"Inserted job ID {inserted.get('id')}: {job_data.get('job_title')} ({job_data.get('company')})")
                    return inserted
            else:
                logger.error(f"Failed to insert job: HTTP {res.status_code} - {res.text}")
        except Exception as e:
            logger.error(f"Exception inserting job {job_data.get('job_title')}: {e}")
        return None

    def log_scraper_start(self, source_name: str) -> Optional[int]:
        """Creates a record in scraper_logs indicating the start of a fetch cycle."""
        if not self.is_configured:
            return None

        try:
            payload = {
                "source": source_name,
                "started_at": datetime.now(timezone.utc).isoformat(),
                "status": "running",
            }
            res = requests.post(f"{self.rest_url}/scraper_logs", headers=self.headers, json=payload, timeout=10)
            if res.status_code in (200, 201) and res.json():
                return res.json()[0].get("id")
        except Exception as e:
            logger.error(f"Failed to log scraper start for {source_name}: {e}")
        return None

    def log_scraper_finish(
        self,
        log_id: Optional[int],
        jobs_found: int,
        jobs_added: int,
        status: str = "completed",
        error_message: Optional[str] = None,
    ) -> None:
        """Updates the scraper_logs record with counts and completion timestamp."""
        if not self.is_configured or not log_id:
            return

        try:
            payload = {
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "jobs_found": jobs_found,
                "jobs_added": jobs_added,
                "status": status,
                "error_message": error_message,
            }
            requests.patch(
                f"{self.rest_url}/scraper_logs",
                headers=self.headers,
                params={"id": f"eq.{log_id}"},
                json=payload,
                timeout=10,
            )
        except Exception as e:
            logger.error(f"Failed to log scraper finish for log_id {log_id}: {e}")

    def log_email_attempt(
        self,
        job_id: int,
        recipient_email: str,
        status: str = "sent",
        error_message: Optional[str] = None,
    ) -> None:
        """Records an email delivery attempt in email_logs."""
        if not self.is_configured:
            return

        try:
            payload = {
                "job_id": job_id,
                "recipient_email": recipient_email,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "status": status,
                "error_message": error_message,
            }
            custom_headers = {
                **self.headers,
                "Prefer": "return=minimal,resolution=ignore-duplicates",
            }
            requests.post(f"{self.rest_url}/email_logs", headers=custom_headers, json=payload, timeout=10)
        except Exception as e:
            logger.error(f"Failed to record email log for job {job_id}: {e}")


db = SupabaseDatabase(SUPABASE_URL, SUPABASE_SECRET_KEY)
