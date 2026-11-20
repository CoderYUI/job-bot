"""
Shine.com India job portal connector.
Fetches public entry-level and fresher Java developer vacancies from Shine.com.
Covers small, mid-sized, and large Indian IT consultancies and service companies.
"""

import logging
from typing import List, Dict, Any
import requests
from bs4 import BeautifulSoup

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.shine")

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


class ShineSource:
    name = "Shine"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []
        urls = [
            "https://www.shine.com/job-search/java-fresher-jobs?q=java-fresher&sort=date",
            "https://www.shine.com/job-search/java-developer-jobs?q=java-developer&minexp=0&maxexp=1&sort=date",
            "https://www.shine.com/job-search/core-java-fresher-jobs?q=core-java-fresher&sort=date",
        ]

        for url in urls:
            try:
                res = requests.get(url, headers=COMMON_HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code != 200 or not res.text.strip():
                    continue

                soup = BeautifulSoup(res.text, "html.parser")
                articles = soup.find_all("article")

                for art in articles:
                    link_elem = art.find("a")
                    if not link_elem:
                        continue

                    title = link_elem.get_text(strip=True)
                    href = link_elem.get("href", "")
                    job_url = f"https://www.shine.com{href}" if href.startswith("/") else href

                    # Extract company, experience, location from article text
                    text_parts = [p.strip() for p in art.get_text(separator=" | ", strip=True).split(" | ")]
                    
                    # Usually: [LogoCode, CompanyName, PostedTime, Badge, Title, Experience, Salary, Location, Skills...]
                    company = "Company on Shine"
                    location = "India"
                    experience = "0–2 Years"
                    posted_text = "1 day ago"

                    for idx, part in enumerate(text_parts):
                        if any(time_unit in part.lower() for time_unit in ["ago", "today", "yesterday", "day"]):
                            posted_text = part
                            if idx > 0 and len(text_parts[idx - 1]) > 1:
                                company = text_parts[idx - 1]
                        if any(yr in part.lower() for yr in ["yr", "year"]):
                            experience = part
                        if any(loc in part.lower() for loc in ["bangalore", "bengaluru", "hyderabad", "pune", "mumbai", "chennai", "delhi", "noida", "gurgaon"]):
                            location = part

                    job_id = href.split("/")[-1].split("?")[0] if "/" in href else href

                    if title and job_url:
                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": job_id,
                            "job_title": title,
                            "company": company,
                            "location": location,
                            "description": f"Shine India Job: {title} at {company}. Experience: {experience}. Location: {location}. Skills: Core Java / J2EE / Spring Boot.",
                            "job_url": job_url,
                            "experience": experience,
                            "employment_type": "Full-time",
                            "posted_at": posted_text,
                        })

            except Exception as e:
                logger.warning(f"Error querying Shine.com: {e}")
                continue

        logger.info(f"Shine connector fetched {len(raw_jobs)} candidate listings.")
        return raw_jobs

