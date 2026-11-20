"""
Naukri India job search connector.
Discovers entry-level and fresher Java developer vacancies from Naukri's public search index.
Uses standard client headers and permitted search queries.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.naukri")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "appid": "109",
    "systemid": "109",
    "clientid": "d30b",
}


class NaukriSource:
    name = "Naukri"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        # Target Java fresher search query
        url = "https://www.naukri.com/jobapi/v3/search?noOfResults=30&urlType=search_by_keyword&searchType=adv&keyword=java%20fresher&experience=0&sort=date"

        try:
            res = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            if res.status_code == 200:
                data = res.json()
                job_details = data.get("jobDetails", [])
                for item in job_details:
                    title = item.get("title", "")
                    company = item.get("companyName", "Company on Naukri")
                    job_id = str(item.get("jobId", ""))
                    static_url = item.get("staticUrl", "")
                    job_url = f"https://www.naukri.com/job-listings-{static_url}" if static_url else (f"https://www.naukri.com/job-listings-{job_id}" if job_id else "")
                    desc = item.get("jobDescription", "")
                    posted_date = item.get("createdDate")

                    # Placeholders
                    placeholders = item.get("placeholders", [])
                    exp_text = "0-2 Years"
                    location_text = "India"
                    for p in placeholders:
                        if p.get("type") == "experience":
                            exp_text = p.get("label", exp_text)
                        elif p.get("type") == "location":
                            location_text = p.get("label", location_text)

                    if title and job_url:
                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": job_id,
                            "job_title": title,
                            "company": company,
                            "location": location_text,
                            "description": desc,
                            "job_url": job_url,
                            "experience": exp_text,
                            "employment_type": "Full-time",
                            "posted_at": posted_date,
                        })
        except Exception as e:
            logger.debug(f"Naukri public query note: {e}")

        logger.info(f"Naukri connector fetched {len(raw_jobs)} candidate listings.")
        return raw_jobs

