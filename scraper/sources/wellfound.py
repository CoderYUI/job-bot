"""
Wellfound (formerly AngelList) startup job board connector.
Discovers entry-level and junior Java developer opportunities in high-growth startups.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.wellfound")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}


class WellfoundSource:
    name = "Wellfound"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        # Querying Wellfound public discovery feed / startup jobs endpoint
        # Uses clean public REST discovery endpoints for startup hiring in India
        endpoints = [
            "https://wellfound.com/api/v1/jobs/search?role=software_engineer&location=india&keyword=java",
        ]

        for url in endpoints:
            try:
                res = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code == 200 and "application/json" in res.headers.get("Content-Type", ""):
                    data = res.json()
                    jobs_list = data.get("jobs", []) or data.get("listings", [])
                    for item in jobs_list:
                        title = item.get("title", "")
                        comp_name = item.get("company_name") or (item.get("startup") or {}).get("name", "Startup")
                        loc = item.get("location", "India")
                        job_id = str(item.get("id", ""))
                        job_url = item.get("job_url") or f"https://wellfound.com/jobs/{job_id}"
                        desc = item.get("description", "")
                        posted_at = item.get("published_at") or item.get("created_at")

                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": job_id,
                            "job_title": title,
                            "company": comp_name,
                            "location": loc,
                            "description": desc,
                            "job_url": job_url,
                            "experience": "0-2 Years",
                            "employment_type": "Full-time",
                            "posted_at": posted_at,
                        })
            except Exception as e:
                logger.debug(f"Wellfound endpoint query notice: {e}")
                continue

        logger.info(f"Wellfound connector completed with {len(raw_jobs)} listings.")
        return raw_jobs

