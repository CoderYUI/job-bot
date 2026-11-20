"""
Job normalization module.
Standardizes heterogeneous job records from different portals and ATS boards into
the canonical database schema format.
"""

import re
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from scraper.filters import (
    contains_java_in_description,
    is_india_job,
    is_senior_position,
    is_fresh_job,
    evaluate_fresher_eligibility,
    compute_relevance_score,
)
from scraper.config import INCLUDE_INTERNSHIPS, MAX_JOB_AGE_HOURS


def clean_html_text(text: Optional[str]) -> str:
    """Strips HTML tags, collapses excessive whitespace, and preserves line breaks."""
    if not text:
        return ""
    # If text contains HTML tags
    if "<" in text and ">" in text:
        soup = BeautifulSoup(text, "html.parser")
        text = soup.get_text(separator=" ")
    # Clean whitespace
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n\n', text)
    return text.strip()


def parse_timestamp(posted_at_raw: Any) -> Optional[str]:
    """
    Parses various date formats, relative strings (e.g., '2 days ago', '1 hour ago'),
    or ISO strings into standard ISO 8601 format with UTC timezone.
    """
    if not posted_at_raw:
        return None

    if isinstance(posted_at_raw, datetime):
        if posted_at_raw.tzinfo is None:
            posted_at_raw = posted_at_raw.replace(tzinfo=timezone.utc)
        return posted_at_raw.isoformat()

    text = str(posted_at_raw).strip()
    if not text:
        return None

    # Handle relative date strings
    now = datetime.now(timezone.utc)
    text_lower = text.lower()

    if "just posted" in text_lower or "today" in text_lower or "moments ago" in text_lower:
        return now.isoformat()
    if "yesterday" in text_lower:
        return (now - timedelta(days=1)).isoformat()

    hours_match = re.search(r'(\d+)\s*(?:hour|hr)s?\s*ago', text_lower)
    if hours_match:
        return (now - timedelta(hours=int(hours_match.group(1)))).isoformat()

    days_match = re.search(r'(\d+)\s*days?\s*ago', text_lower)
    if days_match:
        return (now - timedelta(days=int(days_match.group(1)))).isoformat()

    weeks_match = re.search(r'(\d+)\s*weeks?\s*ago', text_lower)
    if weeks_match:
        return (now - timedelta(weeks=int(weeks_match.group(1)))).isoformat()

    # Attempt general date parsing
    try:
        parsed = date_parser.parse(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.isoformat()
    except Exception:
        return None


def normalize_job(raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Normalizes a raw job dictionary into standard schema.
    Returns None if the job fails fundamental quality checks (missing title or url).
    """
    job_url = str(raw.get("job_url") or raw.get("url") or "").strip()
    title = str(raw.get("job_title") or raw.get("title") or "").strip()

    if not job_url or not title:
        return None

    source = str(raw.get("source", "Unknown")).strip()
    source_job_id = str(raw.get("source_job_id") or raw.get("id") or "").strip()
    company = str(raw.get("company", "Company")).strip()
    location = str(raw.get("location", "India")).strip()
    raw_desc = raw.get("description", "")
    description = clean_html_text(raw_desc)
    raw_exp = str(raw.get("experience", "")).strip()
    employment_type = str(raw.get("employment_type", "Full-time")).strip()
    posted_at = parse_timestamp(raw.get("posted_at"))
    now_iso = datetime.now(timezone.utc).isoformat()

    # Freshness Check: reject stale jobs posted older than MAX_JOB_AGE_HOURS
    if posted_at and not is_fresh_job(posted_at, MAX_JOB_AGE_HOURS):
        return None

    # Classification & Eligibility
    is_java, matched_skills = contains_java_in_description(title, description)
    is_fresher_friendly, exp_label = evaluate_fresher_eligibility(
        title=title,
        experience_text=raw_exp,
        description=description,
        include_internships=INCLUDE_INTERNSHIPS
    )

    relevance_score = compute_relevance_score(
        title=title,
        description=description,
        location=location,
        is_fresher_friendly=is_fresher_friendly,
        matched_skills=matched_skills
    )

    # If experience was empty, populate with computed label
    final_experience = raw_exp if raw_exp and raw_exp != "Not Specified" else exp_label

    return {
        "source": source,
        "source_job_id": source_job_id or None,
        "job_title": title,
        "company": company,
        "location": location,
        "description": description,
        "job_url": job_url,
        "experience": final_experience,
        "employment_type": employment_type,
        "posted_at": posted_at,
        "discovered_at": now_iso,
        "is_java_related": is_java,
        "is_fresher_friendly": is_fresher_friendly,
        "relevance_score": relevance_score,
    }

