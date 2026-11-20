"""
LinkedIn guest job search connector.
Fetches public entry-level Java positions in India across major tech cities:
Hyderabad, Bengaluru, Pune, Delhi NCR, Noida, Gurgaon, Chennai, Mumbai, Kolkata, and Pan-India.
Strictly filtered for the past 24 hours (f_TPR=r86400).
"""

import logging
from typing import List, Dict, Any
import requests
from bs4 import BeautifulSoup

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.linkedin")

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


class LinkedInSource:
    name = "LinkedIn"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        # Target fresh (past 24h) Java entry level positions across Indian IT hubs
        search_queries = [
            # Hyderabad
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=Hyderabad&f_TPR=r86400&f_E=1%2C2&start=0",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Fresher&location=Hyderabad&f_TPR=r86400&start=0",
            # Bengaluru
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=Bengaluru&f_TPR=r86400&f_E=1%2C2&start=0",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Fresher&location=Bengaluru&f_TPR=r86400&start=0",
            # Pune
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=Pune&f_TPR=r86400&f_E=1%2C2&start=0",
            # Delhi NCR / Noida / Gurgaon
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=Noida&f_TPR=r86400&f_E=1%2C2&start=0",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=Gurgaon&f_TPR=r86400&f_E=1%2C2&start=0",
            # Chennai
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=Chennai&f_TPR=r86400&f_E=1%2C2&start=0",
            # Mumbai
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=Mumbai&f_TPR=r86400&f_E=1%2C2&start=0",
            # Pan-India Paginated
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Fresher&location=India&f_TPR=r86400&f_E=1%2C2&start=0",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Fresher&location=India&f_TPR=r86400&f_E=1%2C2&start=25",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Junior+Java+Developer&location=India&f_TPR=r86400&start=0",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Spring+Boot+Fresher&location=India&f_TPR=r86400&start=0",
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Associate+Software+Engineer+Java&location=India&f_TPR=r86400&start=0",
        ]

        seen_urls = set()

        for url in search_queries:
            try:
                res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code != 200 or not res.text.strip():
                    continue

                soup = BeautifulSoup(res.text, "html.parser")
                cards = soup.find_all("div", class_="base-card")
                if not cards:
                    cards = soup.find_all("li")

                for card in cards:
                    title_elem = card.find("h3", class_="base-search-card__title")
                    company_elem = card.find("h4", class_="base-search-card__subtitle") or card.find("a", class_="hidden-nested-link")
                    location_elem = card.find("span", class_="job-search-card__location")
                    link_elem = card.find("a", class_="base-card__full-link") or card.find("a")
                    time_elem = card.find("time")

                    title = title_elem.get_text(strip=True) if title_elem else ""
                    company = company_elem.get_text(strip=True) if company_elem else "Company on LinkedIn"
                    location = location_elem.get_text(strip=True) if location_elem else "India"
                    job_url = link_elem.get("href", "").split("?")[0] if link_elem else ""
                    posted_at = time_elem.get("datetime") if time_elem else None

                    if not title or not job_url or job_url in seen_urls:
                        continue
                    seen_urls.add(job_url)

                    job_id = card.get("data-entity-urn", "")
                    if not job_id and job_url:
                        job_id = job_url.split("-")[-1] if "-" in job_url else job_url

                    raw_jobs.append({
                        "source": self.name,
                        "source_job_id": job_id,
                        "job_title": title,
                        "company": company,
                        "location": location,
                        "description": f"LinkedIn Job Posting for {title} at {company}. Location: {location}. Looking for entry-level Java / J2EE / Spring Boot developers.",
                        "job_url": job_url,
                        "experience": "Fresher / 0–2 Years",
                        "employment_type": "Full-time",
                        "posted_at": posted_at,
                    })

            except Exception as e:
                logger.warning(f"Error querying LinkedIn guest search: {e}")
                continue

        logger.info(f"LinkedIn connector fetched {len(raw_jobs)} candidate listings across all Indian regions.")
        return raw_jobs
