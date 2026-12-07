"""
Filtering and classification rules for Java fresher job aggregation in India.
Enforces:
  1. Java ecosystem present in title or job description (excluding JavaScript-only).
  2. India or India-remote location.
  3. Rejects senior / experienced roles (3+ years, SDE-2, Senior, Lead, Mid-Senior, etc.).
  4. Requires fresher / 0-1 / 0-2 / trainee / new graduate / entry-level signal.
  5. Freshness check (max 24-48 hours old).
"""

import re
from datetime import datetime, timezone
from typing import Tuple, Optional
from dateutil import parser as date_parser

JAVA_WORD_PATTERN = re.compile(r'\bjava\b', re.IGNORECASE)
JAVASCRIPT_PATTERN = re.compile(r'\bjava\s*script\b', re.IGNORECASE)

JAVA_FRAMEWORKS_PATTERN = re.compile(
    r'\b(core\s*java|spring\s*boot|springboot|spring\s*mvc|spring\s*framework|spring\s*data|'
    r'hibernate|jpa|jdbc|microservices?|j2ee|jvm|maven|gradle|junit|mockito|struts|servlets?|jsp)\b',
    re.IGNORECASE,
)

# Reject senior / mid-level titles
SENIOR_TITLE_PATTERN = re.compile(
    r'\b(senior|sr\.?|lead|principal|architect|staff|manager|director|head\s+of|vp|vice\s+president|'
    r'tech\s+lead|team\s+lead|expert|specialist|mid\s*level|mid-level|intermediate|'
    r'sde\s*[-_]?\s*(?:2|ii|3|iii|4|iv)|engineer\s*[-_]?\s*(?:2|ii|3|iii|4|iv)|'
    r'developer\s*[-_]?\s*(?:2|ii|3|iii|4|iv)|level\s*[-_]?\s*(?:2|ii|3|iii))\b',
    re.IGNORECASE,
)

# Reject non-Java domains unless Java/Spring is explicitly in the title
NON_JAVA_SPECIALIZATION_PATTERN = re.compile(
    r'\b(machine\s*learning|data\s*scientist|data\s*science|deep\s*learning|nlp|computer\s*vision|'
    r'devops|sre|site\s*reliability|cloud\s*engineer|qa\s*engineer|test\s*automation|'
    r'frontend\s*developer|react\s*developer|angular\s*developer|ios\s*developer|flutter\s*developer)\b',
    re.IGNORECASE,
)

# Reject explicit 3+ / 4-7 / 5+ years of experience (does NOT match "0-2", "0-3", or "20 years old company")
SENIOR_YEARS_PATTERN = re.compile(
    r'(?<!0-)(?<!0 - )(?<!0 to )(?<!1-)(?<!1 - )(?<!1 to )'
    r'\b(?:[3-9]|\d{2,})\s*\+\s*(?:years?|yrs?)\b|'
    r'\b(?:[3-9]|\d{2,})\s*(?:-|–|to)\s*(?:\d+)\s*(?:years?|yrs?)\b|'
    r'\b(?:minimum|at\s+least|min\.?)\s*(?:[3-9]|\d{2,})\s*(?:years?|yrs?)\b|'
    r'\b2\s*\+\s*(?:years?|yrs?)\b',
    re.IGNORECASE,
)

# Positive fresher / entry-level keywords in title or description
FRESHER_TITLE_PATTERN = re.compile(
    r'\b(fresher|entry\s*level|entry-level|junior|jr\.?|trainee|new\s*grad(?:uate)?|'
    r'graduate|associate|intern|internship|apprentice|'
    r'sde\s*[-_]?\s*(?:1|i\b)|software\s*engineer\s*[-_]?\s*(?:1|i\b)|'
    r'engineer\s*[-_]?\s*(?:1|i\b)|developer\s*[-_]?\s*(?:1|i\b))\b',
    re.IGNORECASE,
)

FRESHER_DESC_PATTERN = re.compile(
    r'\b(fresher|freshers|0\s*(?:-|–|to)\s*[12]\s*(?:years?|yrs?)?|0\s*(?:years?|yrs?)|'
    r'0\s*(?:-|–|to)\s*3\s*(?:years?|yrs?)|1\s*(?:year|yr)\s*(?:of\s+)?(?:exp|experience)?|'
    r'trainee|new\s*grad(?:uate)?|recent\s*grad(?:uate)?|graduate\s*(?:engineer|trainee)|'
    r'entry\s*level|entry-level|junior|associate|no\s*experience\s*(?:required)?|'
    r'batch\s*(?:202[4-7])|campus\s*(?:hiring|placement)|intern|internship)\b',
    re.IGNORECASE,
)

INDIAN_LOCATIONS_PATTERN = re.compile(
    r'\b(india|bengaluru|bangalore|pune|hyderabad|secunderabad|gurugram|gurgaon|noida|greater\s*noida|'
    r'delhi|new\s*delhi|delhi\s*ncr|chennai|mumbai|navi\s*mumbai|thane|kolkata|ahmedabad|gandhinagar|'
    r'surat|vadodara|trivandrum|thiruvananthapuram|kochi|cochin|chandigarh|mohali|panchkula|'
    r'coimbatore|indore|bhopal|jaipur|mysore|mysuru|mangalore|mangaluru|bhubaneswar|nagpur|nashik|'
    r'visakhapatnam|vizag|vijayawada|lucknow|kanpur|patna|ranchi|guwahati|dehradun|raipur|'
    r'karnataka|maharashtra|telangana|tamil\s*nadu|haryana|uttar\s*pradesh|west\s*bengal|gujarat|'
    r'kerala|rajasthan|madhya\s*pradesh|andhra\s*pradesh|punjab|odisha|bihar|jharkhand|goa|pan\s*india)\b',
    re.IGNORECASE,
)

REMOTE_INDIA_PATTERN = re.compile(
    r'\b(remote\s*[-–(]?\s*india|india\s*[-–(]?\s*remote|work\s*from\s*home\s*[-–(]?\s*india|'
    r'remote\s*in\s*india|pan\s*india\s*remote|anywhere\s*in\s*india|wfh\s*[-–(]?\s*india)\b',
    re.IGNORECASE,
)

FOREIGN_LOCATIONS_PATTERN = re.compile(
    r'\b(united\s*states|usa|us\b|canada|united\s*kingdom|uk\b|london|germany|berlin|singapore|'
    r'australia|sydney|melbourne|netherlands|amsterdam|france|paris|switzerland|poland|dubai|'
    r'ireland|dublin|japan|tokyo|brazil|mexico|israel)\b',
    re.IGNORECASE,
)


def contains_java_in_description(title: str, description: str) -> bool:
    """Returns True if Java or core Java frameworks appear in title or description (excluding JS-only)."""
    title_lower = title.lower()
    if NON_JAVA_SPECIALIZATION_PATTERN.search(title_lower):
        if not ("java" in title_lower or "spring" in title_lower):
            return False

    combined = f"{title} {description}"
    if JAVA_FRAMEWORKS_PATTERN.search(combined):
        return True

    cleaned = JAVASCRIPT_PATTERN.sub("", combined)
    return bool(JAVA_WORD_PATTERN.search(cleaned))


def is_india_job(location: str, title: str = "", description: str = "") -> bool:
    """Returns True if job is in India or India-remote."""
    loc_text = f"{location} {title}"
    if REMOTE_INDIA_PATTERN.search(loc_text) or REMOTE_INDIA_PATTERN.search(description):
        return True

    if FOREIGN_LOCATIONS_PATTERN.search(location) and not INDIAN_LOCATIONS_PATTERN.search(location):
        return False

    if INDIAN_LOCATIONS_PATTERN.search(location):
        return True

    if any(k in location.lower() for k in ("remote", "wfh", "work from home", "anywhere")) or not location.strip():
        return bool(REMOTE_INDIA_PATTERN.search(description) or INDIAN_LOCATIONS_PATTERN.search(description))

    return False


def is_senior_position(title: str, experience_text: str = "", description: str = "") -> bool:
    """Returns True if title or description clearly indicates an experienced/senior role."""
    if SENIOR_TITLE_PATTERN.search(title):
        return True

    combined = f"{title} {description}".lower()
    has_fresher_signal = bool(FRESHER_TITLE_PATTERN.search(title) or FRESHER_DESC_PATTERN.search(combined))

    # If LinkedIn marked it Mid-Senior level but description has no fresher signal, reject it
    if "mid-senior" in experience_text.lower() and not has_fresher_signal:
        return True

    # Reject explicit 3+ / 3-5 years requirements unless overridden by explicit fresher/0-1 wording
    if SENIOR_YEARS_PATTERN.search(description) and not has_fresher_signal:
        return True

    return False


def is_fresh_job(posted_at: Optional[str], max_age_hours: int = 48) -> bool:
    """Ensures the job was posted within max_age_hours."""
    if not posted_at:
        return True

    try:
        dt = date_parser.parse(posted_at)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_hours = (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
        return age_hours <= max_age_hours
    except Exception:
        return True


def evaluate_fresher_eligibility(
    title: str,
    experience_text: str = "",
    description: str = "",
    include_internships: bool = True,
) -> Tuple[bool, str]:
    """
    Requires fresher / 0-1 / 0-2 / trainee / new graduate / entry-level signal
    in title, experience label, or job description.
    """
    combined = f"{title} {experience_text} {description}".lower()

    if re.search(r'\b(intern|internship)\b', combined):
        if not include_internships:
            return False, "Internship (Excluded)"
        return True, "Internship"

    if FRESHER_TITLE_PATTERN.search(title):
        if "trainee" in title.lower() or "graduate" in title.lower():
            return True, "Graduate / Trainee"
        return True, "Fresher / 0-1 Years"

    if FRESHER_DESC_PATTERN.search(combined):
        return True, "Fresher / 0-1 Years"

    return False, experience_text.strip() or "Experienced"
