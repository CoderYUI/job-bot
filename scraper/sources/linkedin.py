"""
LinkedIn guest job search connector (India, past 24 hours).
Uses the user's primary search filter plus focused fresher/0-1/trainee/new-graduate varieties,
and fetches real job descriptions so experienced roles are accurately filtered out.
"""

import re
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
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

# Focused past-24h India queries (primary user filter + fresher/entry-level variations)
SEARCH_QUERIES = [
    # Primary query: java, software engineering, backend (past 24h + salary/region filter)
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=java%2Csoftware%20engineering%2Cbackend&location=India&f_TPR=r86400&f_SAL=f_SA_id_227001%3A276001&start=0",
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=java%2Csoftware%20engineering%2Cbackend&location=India&f_TPR=r86400&f_SAL=f_SA_id_227001%3A276001&start=25",
    # Entry-level & fresher variations
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=java+fresher&location=India&f_TPR=r86400&f_E=1%2C2&start=0",
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=java+0-1+years&location=India&f_TPR=r86400&f_E=1%2C2&start=0",
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=java+trainee+OR+new+graduate&location=India&f_TPR=r86400&f_E=1%2C2&start=0",
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=junior+java+developer&location=India&f_TPR=r86400&f_E=1%2C2&start=0",
]

MAX_DETAIL_FETCHES = 30


def _extract_numeric_job_id(urn: str, job_url: str) -> str:
    """Extracts the numeric LinkedIn job ID from URN or job URL."""
    for value in (urn, job_url):
        match = re.search(r'(\d{6,})', value or "")
        if match:
            return match.group(1)
    return ""


def _fetch_job_details(session: requests.Session, job_id: str) -> Tuple[str, str]:
    """
    Fetches the actual job description and seniority label from LinkedIn's guest jobPosting endpoint.
    Returns (description_html_or_text, seniority_text).
    """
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
        detail_fetches = 0

        with requests.Session() as session:
            session.headers.update(COMMON_HEADERS)

            for url in SEARCH_QUERIES:
                try:
                    res = session.get(url, timeout=REQUEST_TIMEOUT)
                    if res.status_code != 200 or not res.text.strip():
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

                        # Skip obvious senior titles and jobs already saved in Supabase
                        if SENIOR_TITLE_PATTERN.search(title):
                            continue
                        if db.job_exists(self.name, job_url):
                            continue

                        job_id = _extract_numeric_job_id(card.get("data-entity-urn", ""), job_url)
                        description = ""
                        seniority = ""

                        if job_id and detail_fetches < MAX_DETAIL_FETCHES:
                            description, seniority = _fetch_job_details(session, job_id)
                            detail_fetches += 1
                            time.sleep(0.25)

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

        logger.info(f"LinkedIn fetched {len(raw_jobs)} new candidate listings ({detail_fetches} descriptions checked).")
        return raw_jobs
