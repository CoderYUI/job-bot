"""
Indeed India RSS & public feed connector.
Reads officially permitted public RSS feeds for entry-level Java positions in India,
filtered for recent listings (past 2 days via fromage=2).
"""

import logging
import xml.etree.ElementTree as ET
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.indeed")

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


class IndeedSource:
    name = "Indeed"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        rss_urls = [
            "https://in.indeed.com/rss?q=java+fresher&l=India&sort=date&fromage=2",
            "https://in.indeed.com/rss?q=junior+java+developer&l=India&sort=date&fromage=2",
            "https://in.indeed.com/rss?q=spring+boot+fresher&l=India&sort=date&fromage=2",
            "https://in.indeed.com/rss?q=java+trainee&l=India&sort=date&fromage=2",
        ]

        for url in rss_urls:
            try:
                res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code != 200 or not res.content:
                    continue

                try:
                    root = ET.fromstring(res.content)
                except ET.ParseError:
                    continue

                channel = root.find("channel")
                if channel is None:
                    continue

                for item in channel.findall("item"):
                    raw_title = item.findtext("title", "").strip()
                    link = item.findtext("link", "").strip()
                    description = item.findtext("description", "").strip()
                    pub_date = item.findtext("pubDate", "").strip()
                    guid = item.findtext("guid", "").strip()

                    # Format: "Job Title - Company - Location"
                    parts = [p.strip() for p in raw_title.split(" - ")]
                    if len(parts) >= 3:
                        job_title = parts[0]
                        company = parts[1]
                        location = " - ".join(parts[2:])
                    elif len(parts) == 2:
                        job_title = parts[0]
                        company = parts[1]
                        location = "India"
                    else:
                        job_title = raw_title
                        company = "Company on Indeed"
                        location = "India"

                    if job_title and link:
                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": guid or link,
                            "job_title": job_title,
                            "company": company,
                            "location": location,
                            "description": description,
                            "job_url": link,
                            "experience": "Fresher / 0-2 Years",
                            "employment_type": "Full-time",
                            "posted_at": pub_date,
                        })

            except Exception as e:
                logger.warning(f"Error fetching Indeed RSS ({url}): {e}")
                continue

        logger.info(f"Indeed connector fetched {len(raw_jobs)} candidate listings.")
        return raw_jobs
