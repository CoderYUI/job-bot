"""
LinkedIn guest job search connector (India, past 24 hours).
Combines the user's primary search query with proven entry-level India queries,
and fetches real job descriptions when available to filter out experienced roles.
"""

import re
import time
import logging
from typing import List, Dict, Any, Tuple
import requests
from bs4 import BeautifulSoup

from scraper.config import REQUEST_TIMEOUT
from scraper.database import db
from scraper.filters import SENIOR_TITLE_PATTERN

logger = logging.getLogger("job_tracker.sources.linkedin")

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Tuple: (search_url, is_entry_level_query)
SEARCH_QUERIES = [
    # User's primary query (java, software engineering, backend, past 24h)
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=java%2Csoftware%20engineering%2Cbackend&location=India&f_TPR=r86400&f_SAL=f_SA_id_227001%3A276001&start=0", False),
    # Proven high-yield India entry-level & fresher queries (f_E=1,2 -> Internship + Entry level)
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=India&f_TPR=r86400&f_E=1%2C2&start=0", True),
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Developer&location=India&f_TPR=r86400&f_E=1%2C2&start=25", True),
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Backend+Developer&location=India&f_TPR=r86400&f_E=1%2C2&start=0", True),
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Software+Engineer+Java&location=India&f_TPR=r86400&f_E=1%2C2&start=0", True),
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Fresher&location=India&f_TPR=r86400&start=0", True),
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Junior+Java+Developer&location=India&f_TPR=r86400&start=0", True),
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Java+Trainee&location=India&f_TPR=r86400&start=0", True),
    ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=Associate+Software+Engineer+Java&location=India&f_TPR=r86400&start=0", True),
]

MAX_DETAIL_FETCHES = 35


def _extract_numeric_job_id(urn: str, job_url: str) -> str:
    """Extracts the numeric LinkedIn job ID from URN or job URL."""
    for value in (urn, job_url):
        match = re.search(r'(\d{6,})', value or "")
        if match:
            return match.group(1)
    return ""


def _fetch_job_details(session: requests.Session, job_id: str) -> Tuple[str, str]:
    """Fetches real job description and seniority criteria from LinkedIn's guest jobPosting endpoint."""
    if not job_id:
        return "", ""

    detail_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
    try:
        res = session.get(detail_url, timeout=REQUEST_TIMEOUT)
        if res.status_code != 200 or not res.text.strip():
            return "", ""

        soup = BeautifulSoup(res.text, "html.parser")
        desc_tag = soup.find("div", class_="show-more-less-html__markup")
        description = desc_tag.get_text(separator=" ", strip=True) if desc_tag else ""

        seniority = ""
        for item in soup.find_all("li", class_="description__job-criteria-item"):
            header = item.find("h3")
            val = item.find("span", class_="description__job-criteria-text")
            if header and val and "seniority" in header.get_text(strip=True).lower():
                seniority = val.get_text(strip=True)
                break

        return description, seniority
    except Exception as e:
        logger.debug(f"Could not fetch details for LinkedIn job {job_id}: {e}")
        return "", ""


class LinkedInSource:
    name = "LinkedIn"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs: List[Dict[str, Any]] = []
        seen_urls = set()
        total_cards = 0
        skipped_existing = 0
        skipped_senior_title = 0
        detail_fetches = 0

        with requests.Session() as session:
            session.headers.update(COMMON_HEADERS)

            for url, is_entry_query in SEARCH_QUERIES:
                try:
                    res = session.get(url, timeout=REQUEST_TIMEOUT)
                    if res.status_code != 200 or not res.text.strip():
                        logger.debug(f"LinkedIn search returned HTTP {res.status_code} for {url}")
                        continue

                    soup = BeautifulSoup(res.text, "html.parser")
                    cards = soup.find_all("div", class_="base-card") or soup.find_all("li")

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
                        total_cards += 1

                        if SENIOR_TITLE_PATTERN.search(title):
                            skipped_senior_title += 1
                            continue
                        if db.job_exists(self.name, job_url):
                            skipped_existing += 1
                            continue

                        job_id = _extract_numeric_job_id(card.get("data-entity-urn", ""), job_url)
                        description = ""
                        seniority = ""

                        if job_id and detail_fetches < MAX_DETAIL_FETCHES:
                            description, seniority = _fetch_job_details(session, job_id)
                            detail_fetches += 1
                            time.sleep(0.25)

                        # Fallback if detail fetch was empty/rate-limited on entry-level queries
                        if not description and is_entry_query:
                            description = f"LinkedIn entry-level Java search result: {title} at {company} in {location}."
                            if not seniority:
                                seniority = "Entry level"

                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": job_id or job_url,
                            "job_title": title,
                            "company": company,
                            "location": location,
                            "description": description,
                            "job_url": job_url,
                            "experience": seniority,
                            "employment_type": "Full-time",
                            "posted_at": posted_at,
                        })

                except Exception as e:
                    logger.warning(f"Error querying LinkedIn search: {e}")

        logger.info(
            f"LinkedIn scanned {total_cards} unique cards -> "
            f"{skipped_existing} already in DB, {skipped_senior_title} senior titles skipped, "
            f"{len(raw_jobs)} new candidates ({detail_fetches} descriptions checked)."
        )
        return raw_jobs
