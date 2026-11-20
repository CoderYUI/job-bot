"""
Greenhouse ATS source connector.
Fetches public job postings from high-growth tech companies hiring in India via Greenhouse Public API.
Uses verified active public board tokens with major engineering centers in India.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.greenhouse")

# Verified active tech companies with engineering offices in India on Greenhouse
GREENHOUSE_COMPANIES = [
    "okta",
    "stripe",
    "gitlab",
    "rubrik",
    "mongodb",
    "twilio",
    "elastic",
    "datadog",
    "inmobi",
    "samsara",
    "thoughtworks",
    "canonical",
    "nutanix",
    "confluent",
    "cloudflare",
]

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


class GreenhouseSource:
    name = "Greenhouse"

    def __init__(self, companies: List[str] = None):
        self.companies = companies or GREENHOUSE_COMPANIES

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        for company in self.companies:
            url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true"
            try:
                res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code != 200:
                    continue

                data = res.json()
                jobs = data.get("jobs", [])
                for item in jobs:
                    title = item.get("title", "")
                    location_name = (item.get("location") or {}).get("name", "")
                    content = item.get("content", "")
                    job_url = item.get("absolute_url", "")
                    job_id = str(item.get("id", ""))
                    updated_at = item.get("updated_at")

                    # Pre-check: skip obvious high-level executive or non-tech leadership
                    title_lower = title.lower()
                    if any(bad in title_lower for bad in ["director", "lead", "principal", "manager", "architect", "head of", "vp", "staff"]):
                        continue

                    raw_jobs.append({
                        "source": self.name,
                        "source_job_id": job_id,
                        "job_title": title,
                        "company": company.capitalize(),
                        "location": location_name or "India",
                        "description": content,
                        "job_url": job_url,
                        "experience": "",
                        "employment_type": "Full-time",
                        "posted_at": updated_at,
                    })

            except Exception as e:
                logger.warning(f"Error fetching Greenhouse board for {company}: {e}")
                continue

        logger.info(f"Greenhouse connector fetched {len(raw_jobs)} candidate listings across {len(self.companies)} companies.")
        return raw_jobs
