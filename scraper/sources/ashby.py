"""
Ashby ATS source connector.
Fetches public job postings from modern technology companies via Ashby's public API.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.ashby")

# Tech companies utilizing Ashby with India or remote-India presence
ASHBY_COMPANIES = [
    "ramp",
    "linear",
    "fivetran",
    "deel",
    "dbtlabs",
    "notion",
    "perplexity",
    "retool",
    "monzo",
]

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


class AshbySource:
    name = "Ashby"

    def __init__(self, companies: List[str] = None):
        self.companies = companies or ASHBY_COMPANIES

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        for company in self.companies:
            url = f"https://api.ashbyhq.com/posting-api/job-board/{company}"
            try:
                res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code != 200:
                    continue

                data = res.json()
                jobs = data.get("jobs", [])
                for item in jobs:
                    title = item.get("title", "")
                    location = item.get("location", "") or item.get("secondaryLocations", [""])[0] if item.get("secondaryLocations") else ""
                    job_url = item.get("jobUrl", "") or f"https://jobs.ashbyhq.com/{company}/{item.get('id')}"
                    job_id = str(item.get("id", ""))
                    published_at = item.get("publishedAt")
                    employment_type = item.get("employmentType", "Full-time")
                    # Ashby sometimes provides brief department info
                    desc = f"Department: {item.get('department', '')}. Employment Type: {employment_type}. Ashby Job Opening."

                    raw_jobs.append({
                        "source": self.name,
                        "source_job_id": job_id,
                        "job_title": title,
                        "company": company.capitalize(),
                        "location": location or "India",
                        "description": desc,
                        "job_url": job_url,
                        "experience": "",
                        "employment_type": employment_type,
                        "posted_at": published_at,
                    })

            except Exception as e:
                logger.warning(f"Error fetching Ashby board for {company}: {e}")
                continue

        logger.info(f"Ashby connector fetched {len(raw_jobs)} candidate listings across {len(self.companies)} companies.")
        return raw_jobs

