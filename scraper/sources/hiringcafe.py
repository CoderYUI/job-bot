"""
HiringCafe jobs search connector.
Queries direct company career pages aggregated through HiringCafe's public search API.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.hiringcafe")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Content-Type": "application/json",
}


class HiringCafeSource:
    name = "Hiring Cafe"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        url = "https://hiring.cafe/api/search-jobs"
        payload = {
            "search_term": "Java fresher OR Java junior",
            "country": "India",
            "experience_levels": ["Entry Level", "Junior", "Internship"],
            "page": 1,
            "size": 30
        }

        try:
            res = requests.post(url, headers=HEADERS, json=payload, timeout=REQUEST_TIMEOUT)
            if res.status_code == 200:
                data = res.json()
                results = data.get("jobs", []) or data.get("results", [])
                for it in results:
                    title = it.get("title", "")
                    company = it.get("company_name", "") or it.get("company", "Company")
                    location = it.get("location", "India")
                    apply_url = it.get("apply_url") or it.get("url", "")
                    job_id = str(it.get("id", ""))
                    desc = it.get("description", "") or it.get("snippet", "")
                    date_posted = it.get("date_posted") or it.get("created_at")

                    if apply_url and title:
                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": job_id,
                            "job_title": title,
                            "company": company,
                            "location": location or "India",
                            "description": desc,
                            "job_url": apply_url,
                            "experience": "Entry Level",
                            "employment_type": "Full-time",
                            "posted_at": date_posted,
                        })
        except Exception as e:
            logger.debug(f"HiringCafe fetch note: {e}")

        logger.info(f"Hiring Cafe connector completed with {len(raw_jobs)} listings.")
        return raw_jobs

