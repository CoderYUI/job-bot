"""
Remotive public developer API source connector.
Fetches verified remote Java software engineering vacancies using Remotive's public developer API.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.remotive")

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


class RemotiveSource:
    name = "Remotive"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        url = "https://remotive.com/api/remote-jobs?category=software-dev&search=java"
        try:
            res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
            if res.status_code == 200:
                data = res.json()
                jobs_list = data.get("jobs", [])
                for item in jobs_list:
                    title = item.get("title", "")
                    company = item.get("company_name", "Tech Company")
                    location = item.get("candidate_required_location", "Remote")
                    desc = item.get("description", "")
                    job_url = item.get("url", "")
                    job_id = str(item.get("id", ""))
                    pub_date = item.get("publication_date")

                    if title and job_url:
                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": job_id,
                            "job_title": title,
                            "company": company,
                            "location": location,
                            "description": desc,
                            "job_url": job_url,
                            "experience": "0–2 Years",
                            "employment_type": "Full-time",
                            "posted_at": pub_date,
                        })
        except Exception as e:
            logger.warning(f"Error querying Remotive API: {e}")

        logger.info(f"Remotive connector fetched {len(raw_jobs)} candidate listings.")
        return raw_jobs

