"""
Database integration module for Supabase PostgreSQL.
Handles atomic job inserts, duplicate prevention, email logs, and scraper run metrics.
Supports both the official Supabase Python client and direct PostgREST REST API.
"""

import logging
from typing import Dict, Any, Optional, List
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
            "Prefer": "return=representation"
        }
        self.is_configured = bool(self.url and self.secret_key)
        if not self.is_configured:
            logger.warning("Supabase URL or Secret Key not configured. Database operations will be mocked/skipped.")

    def insert_if_new(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Inserts a job into the 'jobs' table only if (source, job_url) is unique.
        Returns the inserted record with database ID if newly added, or None if duplicate.
        """
        if not self.is_configured:
            logger.info(f"[MOCK DB] Would insert: {job_data.get('job_title')} at {job_data.get('company')}")
            return {"id": 999999, **job_data}

        source = job_data.get("source")
        job_url = job_data.get("job_url")

        # 1. Check if job already exists using source and job_url
        try:
            check_url = f"{self.rest_url}/jobs"
            params = {
                "source": f"eq.{source}",
                "job_url": f"eq.{job_url}",
                "select": "id"
            }
            res = requests.get(check_url, headers=self.headers, params=params, timeout=10)
            if res.status_code == 200:
                existing = res.json()
                if existing and len(existing) > 0:
                    logger.debug(f"Job already exists in database: {source} - {job_data.get('job_title')}")
                    return None
            else:
                logger.error(f"Failed to check existing job: {res.status_code} - {res.text}")
        except Exception as e:
            logger.error(f"Error checking duplicate for {job_url}: {e}")

        # 2. Insert new job
        try:
            insert_url = f"{self.rest_url}/jobs"
            # Using PostgREST upsert resolution=ignore-duplicates for race-condition safety
            custom_headers = {
                **self.headers,
                "Prefer": "return=representation,resolution=ignore-duplicates"
            }
            res = requests.post(insert_url, headers=custom_headers, json=job_data, timeout=15)
            if res.status_code in (200, 201):
                records = res.json()
                if records and len(records) > 0:
                    inserted = records[0]
                    logger.info(f"Successfully inserted new job ID {inserted.get('id')}: {job_data.get('job_title')} ({job_data.get('company')})")
                    return inserted
                return None
            else:
                logger.error(f"Failed to insert job: HTTP {res.status_code} - {res.text}")
                return None
        except Exception as e:
            logger.error(f"Exception inserting job {job_data.get('job_title')}: {e}")
            return None

    def log_scraper_start(self, source_name: str) -> Optional[int]:
        """Creates a record in scraper_logs indicating the start of a fetch cycle."""
        if not self.is_configured:
            return None

        try:
            url = f"{self.rest_url}/scraper_logs"
            payload = {
                "source": source_name,
                "started_at": datetime.now(timezone.utc).isoformat(),
                "status": "running"
            }
            res = requests.post(url, headers=self.headers, json=payload, timeout=10)
            if res.status_code in (200, 201):
                data = res.json()
                if data and len(data) > 0:
                    return data[0].get("id")
        except Exception as e:
            logger.error(f"Failed to log scraper start for {source_name}: {e}")
        return None

    def log_scraper_finish(
        self,
        log_id: Optional[int],
        jobs_found: int,
        jobs_added: int,
        status: str = "completed",
        error_message: Optional[str] = None
    ) -> None:
        """Updates the scraper_logs record with results, counts, and completion timestamp."""
        if not self.is_configured or not log_id:
            return

        try:
            url = f"{self.rest_url}/scraper_logs"
            params = {"id": f"eq.{log_id}"}
            payload = {
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "jobs_found": jobs_found,
                "jobs_added": jobs_added,
                "status": status,
                "error_message": error_message
            }
            requests.patch(url, headers=self.headers, params=params, json=payload, timeout=10)
        except Exception as e:
            logger.error(f"Failed to log scraper finish for log_id {log_id}: {e}")

    def log_email_attempt(
        self,
        job_id: int,
        recipient_email: str,
        status: str = "sent",
        error_message: Optional[str] = None
    ) -> None:
        """Records an email delivery attempt in email_logs."""
        if not self.is_configured:
            return

        try:
            url = f"{self.rest_url}/email_logs"
            payload = {
                "job_id": job_id,
                "recipient_email": recipient_email,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "status": status,
                "error_message": error_message
            }
            # resolution=merge-duplicates or ignore-duplicates
            custom_headers = {
                **self.headers,
                "Prefer": "return=minimal,resolution=ignore-duplicates"
            }
            requests.post(url, headers=custom_headers, json=payload, timeout=10)
        except Exception as e:
            logger.error(f"Failed to record email log for job {job_id}: {e}")

    def is_email_already_sent(self, job_id: int, recipient_email: str) -> bool:
        """Checks if a job was already emailed to the specified recipient."""
        if not self.is_configured:
            return False

        try:
            url = f"{self.rest_url}/email_logs"
            params = {
                "job_id": f"eq.{job_id}",
                "recipient_email": f"eq.{recipient_email}",
                "status": "eq.sent",
                "select": "id"
            }
            res = requests.get(url, headers=self.headers, params=params, timeout=10)
            if res.status_code == 200:
                data = res.json()
                return len(data) > 0
        except Exception as e:
            logger.error(f"Error checking email sent status: {e}")
        return False


# Singleton database instance
db = SupabaseDatabase(SUPABASE_URL, SUPABASE_SECRET_KEY)

