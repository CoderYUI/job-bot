"""
Jobicy public developer API source connector.
Fetches verified remote Java engineering vacancies using Jobicy's public REST endpoint.
Permitted and designed for automated aggregation with zero authentication barriers.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.jobicy")

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


class JobicySource:
    name = "Jobicy"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        # Jobicy public REST API for Java roles
        url = "https://jobicy.com/api/v2/remote-jobs?count=40&tag=java"
        try:
            res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
            if res.status_code == 200:
                data = res.json()
                jobs_list = data.get("jobs", [])
                for item in jobs_list:
                    title = item.get("jobTitle", "")
                    company = item.get("companyName", "Tech Company")
                    location = item.get("jobGeo", "Remote")
                    desc = item.get("jobDescription", "")
                    job_url = item.get("url", "")
                    job_id = str(item.get("id", ""))
                    pub_date = item.get("pubDate")
                    job_level = item.get("jobLevel", "Entry Level")

                    if title and job_url:
                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": job_id,
                            "job_title": title,
                            "company": company,
                            "location": location,
                            "description": desc,
                            "job_url": job_url,
                            "experience": job_level or "0–2 Years",
                            "employment_type": "Full-time",
                            "posted_at": pub_date,
                        })
        except Exception as e:
            logger.warning(f"Error querying Jobicy API: {e}")

        logger.info(f"Jobicy connector fetched {len(raw_jobs)} candidate listings.")
        return raw_jobs

