"""
Lever ATS source connector.
Fetches public job postings from companies with India engineering operations via Lever's public API.
"""

import logging
from typing import List, Dict, Any
from datetime import datetime, timezone
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.lever")

# Verified active tech companies utilizing Lever with India engineering presence
LEVER_COMPANIES = [
    "cred",
    "veeva",
    "postman",
    "atlan",
]

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


class LeverSource:
    name = "Lever"

    def __init__(self, companies: List[str] = None):
        self.companies = companies or LEVER_COMPANIES

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        for company in self.companies:
            url = f"https://api.lever.co/v0/postings/{company}?mode=json"
            try:
                res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code != 200:
                    continue

                postings = res.json()
                if not isinstance(postings, list):
                    continue

                for post in postings:
                    title = post.get("text", "")
                    categories = post.get("categories") or {}
                    location = categories.get("location", "")
                    commitment = categories.get("commitment", "Full-time")
                    description = post.get("descriptionPlain") or post.get("description") or ""
                    job_url = post.get("hostedUrl", "")
                    job_id = str(post.get("id", ""))
                    created_at_ms = post.get("createdAt")

                    posted_at = None
                    if created_at_ms:
                        try:
                            posted_at = datetime.fromtimestamp(created_at_ms / 1000.0, tz=timezone.utc).isoformat()
                        except Exception:
                            posted_at = None

                    raw_jobs.append({
                        "source": self.name,
                        "source_job_id": job_id,
                        "job_title": title,
                        "company": company.upper() if company in ["cred", "veeva"] else company.capitalize(),
                        "location": location or "India",
                        "description": description,
                        "job_url": job_url,
                        "experience": "",
                        "employment_type": commitment or "Full-time",
                        "posted_at": posted_at,
                    })

            except Exception as e:
                logger.warning(f"Error fetching Lever postings for {company}: {e}")
                continue

        logger.info(f"Lever connector fetched {len(raw_jobs)} candidate listings across {len(self.companies)} companies.")
        return raw_jobs
