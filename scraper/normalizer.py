"""
Job normalization module.
Standardizes raw job dictionaries into the database schema format.
"""

import re
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from scraper.filters import (
    contains_java_in_description,
    is_fresh_job,
    evaluate_fresher_eligibility,
)
from scraper.config import INCLUDE_INTERNSHIPS, MAX_JOB_AGE_HOURS


def clean_html_text(text: Optional[str]) -> str:
    """Strips HTML tags and collapses excessive whitespace."""
    if not text:
        return ""
    if "<" in text and ">" in text:
        text = BeautifulSoup(text, "html.parser").get_text(separator=" ")
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n\n', text)
    return text.strip()


def parse_timestamp(posted_at_raw: Any) -> Optional[str]:
    """Parses relative strings or ISO dates into UTC ISO 8601 format."""
    if not posted_at_raw:
        return None

    if isinstance(posted_at_raw, datetime):
        if posted_at_raw.tzinfo is None:
            posted_at_raw = posted_at_raw.replace(tzinfo=timezone.utc)
        return posted_at_raw.isoformat()

    text = str(posted_at_raw).strip()
    if not text:
        return None

    now = datetime.now(timezone.utc)
    text_lower = text.lower()

    if any(k in text_lower for k in ("just posted", "today", "moments ago")):
        return now.isoformat()
    if "yesterday" in text_lower:
        return (now - timedelta(days=1)).isoformat()

    for unit, pattern in (
        ("hours", r'(\d+)\s*(?:hour|hr)s?\s*ago'),
        ("days", r'(\d+)\s*days?\s*ago'),
        ("weeks", r'(\d+)\s*weeks?\s*ago'),
    ):
        match = re.search(pattern, text_lower)
        if match:
            return (now - timedelta(**{unit: int(match.group(1))})).isoformat()

    try:
        parsed = date_parser.parse(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.isoformat()
    except Exception:
        return None


def normalize_job(raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Normalizes a raw job record and checks freshness, Java skills, and fresher eligibility."""
    job_url = str(raw.get("job_url") or raw.get("url") or "").strip()
    title = str(raw.get("job_title") or raw.get("title") or "").strip()
    if not job_url or not title:
        return None

    posted_at = parse_timestamp(raw.get("posted_at"))
    if posted_at and not is_fresh_job(posted_at, MAX_JOB_AGE_HOURS):
        return None

    description = clean_html_text(raw.get("description", ""))
    raw_exp = str(raw.get("experience", "")).strip()

    is_java = contains_java_in_description(title, description)
    is_fresher_friendly, exp_label = evaluate_fresher_eligibility(
        title=title,
        experience_text=raw_exp,
        description=description,
        include_internships=INCLUDE_INTERNSHIPS,
    )

    final_experience = raw_exp if raw_exp and raw_exp != "Not Specified" else exp_label

    return {
        "source": str(raw.get("source", "LinkedIn")).strip(),
        "source_job_id": str(raw.get("source_job_id") or raw.get("id") or "").strip() or None,
        "job_title": title,
        "company": str(raw.get("company", "Company")).strip(),
        "location": str(raw.get("location", "India")).strip(),
        "description": description,
        "job_url": job_url,
        "experience": final_experience,
        "employment_type": str(raw.get("employment_type", "Full-time")).strip(),
        "posted_at": posted_at,
        "discovered_at": datetime.now(timezone.utc).isoformat(),
        "is_java_related": is_java,
        "is_fresher_friendly": is_fresher_friendly,
    }
