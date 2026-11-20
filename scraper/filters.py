"""
Filtering and classification rules for Java fresher job aggregation in India.
Applies:
  1. Strict Java ecosystem keyword verification.
  2. Pan-India location & India-remote verification covering all Indian cities & states.
  3. Fresher/entry-level qualification and strict senior / mid-level (SDE-2, etc.) rejection.
  4. Freshness verification (only jobs posted recently / max 24-48 hours old).
  5. 0-100 Relevance scoring.
"""

import re
from datetime import datetime, timezone
from typing import Tuple, List, Optional
from dateutil import parser as date_parser

# Compiled regex patterns for Java detection
# Matches 'java' with word boundary, but not 'javascript' or 'java script'
JAVA_WORD_PATTERN = re.compile(r'\bjava\b', re.IGNORECASE)
JAVASCRIPT_PATTERN = re.compile(r'\bjava\s*script\b', re.IGNORECASE)

# Core Java Frameworks and Ecosystem Keywords
JAVA_FRAMEWORKS = [
    r'\bcore\s*java\b',
    r'\bspring\s*boot\b',
    r'\bspringboot\b',
    r'\bspring\s*mvc\b',
    r'\bspring\s*framework\b',
    r'\bspring\s*data\b',
    r'\bhibernate\b',
    r'\bjpa\b',
    r'\bjdbc\b',
    r'\bmicroservices?\b',
    r'\bj2ee\b',
    r'\bjvm\b',
    r'\bmaven\b',
    r'\bgradle\b',
    r'\bjunit\b',
    r'\bmockito\b',
    r'\bstruts\b',
    r'\bservlets?\b',
    r'\bjsp\b',
    r'\brest\s*apis?\b',
    r'\brestful\b'
]
JAVA_FRAMEWORKS_PATTERN = re.compile('|'.join(JAVA_FRAMEWORKS), re.IGNORECASE)

# Senior / Mid-level role keywords in Title (Strictly reject SDE-2, Level 2, Senior, Lead, etc.)
SENIOR_TITLE_PATTERN = re.compile(
    r'\b(senior|sr\.?|lead|principal|architect|staff|manager|director|head\s+of|vp|vice\s+president|tech\s+lead|team\s+lead|expert|consultant\s+ii|consultant\s+iii|specialist|sde\s*[-_]?\s*(?:2|ii|3|iii|4|iv)|engineer\s*[-_]?\s*(?:2|ii|3|iii|4|iv)|developer\s*[-_]?\s*(?:2|ii|3|iii|4|iv)|level\s*[-_]?\s*(?:2|ii|3|iii)|mid\s*level|mid-level|intermediate)\b',
    re.IGNORECASE
)

# Reject specialized non-Java domain roles if Java is only a secondary tool (e.g. Machine Learning, QA, DevOps)
NON_JAVA_SPECIALIZATION_PATTERN = re.compile(
    r'\b(machine\s*learning|data\s*scientist|data\s*science|deep\s*learning|nlp|computer\s*vision|devops|sre|site\s*reliability|cloud\s*engineer|qa\s*engineer|test\s*automation|frontend\s*developer|react\s*developer|angular\s*developer|ios\s*developer|flutter\s*developer)\b',
    re.IGNORECASE
)

# Fresher / Entry-level positive title indicators
FRESHER_TITLE_PATTERN = re.compile(
    r'\b(fresher|entry\s*level|junior|jr\.?|trainee|graduate|associate|intern|internship|apprentice|sde\s*[-_]?\s*(?:1|i\b)|software\s*engineer\s*[-_]?\s*(?:1|i\b)|engineer\s*[-_]?\s*(?:1|i\b)|developer\s*[-_]?\s*(?:1|i\b))\b',
    re.IGNORECASE
)

# Rejection of explicit senior years of experience in text (e.g. 3+ years, 4-7 yrs, 5 years)
SENIOR_YEARS_PATTERN = re.compile(
    r'\b([3-9]|\d{2,})\s*(?:\+|-|to)\s*(?:\d+)?\s*(?:years?|yrs?)(?:\s+of\s+experience)?\b',
    re.IGNORECASE
)

# Explicit fresher years patterns (e.g. 0-1 years, 0-2 years, 0 to 2 yrs, freshers welcome)
FRESHER_EXP_PATTERN = re.compile(
    r'\b(0\s*(?:-|to)\s*[12]\s*(?:years?|yrs?)|0\s*(?:years?|yrs?)|freshers?\s*welcome|no\s*experience\s*(?:required)?|batch\s*(?:202[3-7])|campus\s*(?:hiring|placement))\b',
    re.IGNORECASE
)

# Comprehensive Indian Cities, States, Regions and Metros
INDIAN_LOCATIONS = [
    # Metros & Major Tech Hubs
    r'\bindia\b',
    r'\bbengaluru\b',
    r'\bbangalore\b',
    r'\bpune\b',
    r'\bhyderabad\b',
    r'\bsecunderabad\b',
    r'\bgurugram\b',
    r'\bgurgaon\b',
    r'\bnoida\b',
    r'\bgreater\s*noida\b',
    r'\bdelhi\b',
    r'\bnew\s*delhi\b',
    r'\bdelhi\s*ncr\b',
    r'\bchennai\b',
    r'\bmumbai\b',
    r'\bnavi\s*mumbai\b',
    r'\bthane\b',
    r'\bkolkata\b',
    r'\bahmedabad\b',
    r'\bgandhinagar\b',
    r'\bsurat\b',
    r'\bvadodara\b',
    r'\bbaroda\b',
    r'\btrivandrum\b',
    r'\bthiruvananthapuram\b',
    r'\bkochi\b',
    r'\bcochin\b',
    r'\bcalicut\b',
    r'\bkozhikode\b',
    r'\bchandigarh\b',
    r'\bmohali\b',
    r'\bpanchkula\b',
    r'\bcoimbatore\b',
    r'\bmadurai\b',
    r'\btrichy\b',
    r'\bindore\b',
    r'\bbhopal\b',
    r'\bjaipur\b',
    r'\bjodhpur\b',
    r'\bmysore\b',
    r'\bmysuru\b',
    r'\bhubli\b',
    r'\bmangalore\b',
    r'\bmangaluru\b',
    r'\bbhubaneswar\b',
    r'\brourkela\b',
    r'\bnagpur\b',
    r'\bnashik\b',
    r'\baurangabad\b',
    r'\bvisakhapatnam\b',
    r'\bvizag\b',
    r'\bvijayawada\b',
    r'\bguntur\b',
    r'\blucknow\b',
    r'\bkanpur\b',
    r'\bagra\b',
    r'\bvaranasi\b',
    r'\bpatna\b',
    r'\branchi\b',
    r'\bjamshedpur\b',
    r'\bguwahati\b',
    r'\bdehradun\b',
    r'\braipur\b',
    # Indian States & UTs
    r'\bkarnataka\b',
    r'\bmaharashtra\b',
    r'\btelangana\b',
    r'\btamil\s*nadu\b',
    r'\bharyana\b',
    r'\buttar\s*pradesh\b',
    r'\bwest\s*bengal\b',
    r'\bgujarat\b',
    r'\bkerala\b',
    r'\brajasthan\b',
    r'\bmadhya\s*pradesh\b',
    r'\bandhra\s*pradesh\b',
    r'\bpunjab\b',
    r'\bodisha\b',
    r'\borissa\b',
    r'\bbihar\b',
    r'\bjharkhand\b',
    r'\bassam\b',
    r'\bgoa\b',
    r'\bchandigarh\b',
    r'\buttarakhand\b',
    r'\bhimachal\s*pradesh\b',
    r'\bpan\s*india\b'
]
INDIAN_LOCATIONS_PATTERN = re.compile('|'.join(INDIAN_LOCATIONS), re.IGNORECASE)

# Remote in India patterns
REMOTE_INDIA_PATTERN = re.compile(
    r'\b(remote\s*[-–(]?\s*india|india\s*[-–(]?\s*remote|work\s*from\s*home\s*[-–(]?\s*india|remote\s*in\s*india|pan\s*india\s*remote|anywhere\s*in\s*india|wfh\s*[-–(]?\s*india)\b',
    re.IGNORECASE
)

# Foreign locations that should be rejected unless India is also explicitly specified
FOREIGN_LOCATIONS = re.compile(
    r'\b(united\s*states|usa|us\b|canada|united\s*kingdom|uk\b|london|germany|berlin|singapore|australia|sydney|melbourne|netherlands|amsterdam|france|paris|switzerland|poland|dubai|ireland|dublin|japan|tokyo|brazil|mexico|israel)\b',
    re.IGNORECASE
)


def contains_java_in_description(title: str, description: str) -> Tuple[bool, List[str]]:
    """
    Checks if Java or its core framework ecosystem is present in description or title.
    Safely avoids matching 'JavaScript' unless bona fide Java or Java frameworks are present.
    Also rejects roles whose primary title is non-Java (like Machine Learning or DevOps) unless title explicitly states Java.
    Returns (is_java, matched_keywords).
    """
    title_lower = title.lower()
    combined_text = f"{title} {description}".lower()
    matched = []

    # If title is explicitly Machine Learning / Data Science / DevOps / QA without Java in title
    if NON_JAVA_SPECIALIZATION_PATTERN.search(title_lower):
        if not ("java" in title_lower or "spring" in title_lower):
            return False, []

    # Check for direct framework matches (Spring Boot, Hibernate, JPA, etc.)
    framework_matches = JAVA_FRAMEWORKS_PATTERN.findall(combined_text)
    if framework_matches:
        matched.extend(list(set(framework_matches)))

    # Check for Java keyword without javascript confusion
    has_java_word = bool(JAVA_WORD_PATTERN.search(combined_text))
    if has_java_word:
        cleaned_text = JAVASCRIPT_PATTERN.sub('', combined_text)
        if JAVA_WORD_PATTERN.search(cleaned_text):
            matched.append("Java")

    is_java = len(matched) > 0
    return is_java, matched


def is_india_job(location: str, title: str = "", description: str = "") -> bool:
    """
    Determines if the job is located in India or is an India-remote position.
    Checks all major Indian cities, states, and remote keywords.
    Rejects foreign-only jobs.
    """
    loc_text = f"{location} {title}".lower()

    # Explicit India remote
    if REMOTE_INDIA_PATTERN.search(loc_text) or REMOTE_INDIA_PATTERN.search(description):
        return True

    # Check if foreign location is explicitly mentioned in location string
    if FOREIGN_LOCATIONS.search(location):
        # Only accept if India is also specifically listed (e.g. "San Jose, US; Bengaluru, India")
        if not INDIAN_LOCATIONS_PATTERN.search(location):
            return False

    # Check Indian cities/states/country in location field
    if INDIAN_LOCATIONS_PATTERN.search(location):
        return True

    # If location says 'Remote', 'Work from home', or is empty, check description for India
    if any(k in location.lower() for k in ['remote', 'wfh', 'work from home', 'anywhere']) or not location.strip():
        if REMOTE_INDIA_PATTERN.search(description) or INDIAN_LOCATIONS_PATTERN.search(description):
            return True

    return False


def is_senior_position(title: str, experience_text: str = "", description: str = "") -> bool:
    """
    Rejects positions that require senior experience (> 2 years), SDE-2/Level 2 roles,
    or have senior titles.
    """
    # 1. Check title for senior / mid-level designations (SDE II, Senior, Lead, etc.)
    if SENIOR_TITLE_PATTERN.search(title):
        return True

    # 2. Check experience text if provided
    combined_exp = f"{experience_text} {description[:800]}".lower()
    senior_years_match = SENIOR_YEARS_PATTERN.search(combined_exp)
    if senior_years_match:
        # If it explicitly says '3+ years', '4-6 years', reject
        if not FRESHER_EXP_PATTERN.search(combined_exp):
            return True

    return False


def is_fresh_job(posted_at: Optional[str], max_age_hours: int = 48) -> bool:
    """
    Ensures that the job was posted within max_age_hours (default 48 hours / 1-2 days).
    Rejects older stale listings.
    """
    if not posted_at:
        # If source didn't provide a date, allow it if it's from a live 24h query
        return True

    try:
        dt = date_parser.parse(posted_at)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        diff = now - dt

        # If future date due to minor clock skew, accept
        if diff.total_seconds() < 0:
            return True

        # Check if age in hours is within allowable threshold
        age_hours = diff.total_seconds() / 3600.0
        return age_hours <= max_age_hours
    except Exception:
        return True


def evaluate_fresher_eligibility(
    title: str,
    experience_text: str = "",
    description: str = "",
    include_internships: bool = True
) -> Tuple[bool, str]:
    """
    Determines whether a role is friendly for freshers (0-2 years, trainees, graduates, interns).
    Returns (is_fresher_friendly, standardized_experience_label).
    """
    combined = f"{title} {experience_text} {description[:800]}".lower()

    # Reject if it's an internship and internships are disabled
    is_intern = bool(re.search(r'\b(intern|internship)\b', combined))
    if is_intern:
        if not include_internships:
            return False, "Internship (Excluded)"
        return True, "Internship"

    # Positive fresher title indicators
    if FRESHER_TITLE_PATTERN.search(title):
        if "trainee" in title.lower() or "graduate" in title.lower():
            return True, "Graduate / Trainee"
        if "junior" in title.lower() or "jr" in title.lower() or "associate" in title.lower():
            return True, "0–2 Years (Junior / Associate)"
        return True, "Fresher / Entry Level"

    # Explicit 0-1 or 0-2 years in description or experience text
    if FRESHER_EXP_PATTERN.search(combined):
        return True, "0–2 Years (Entry Level)"

    # If experience is unspecified but title is general entry software engineer
    return False, experience_text.strip() or "0–2 Years"


def compute_relevance_score(
    title: str,
    description: str,
    location: str,
    is_fresher_friendly: bool,
    matched_skills: List[str]
) -> int:
    """
    Calculates a relevance score from 0 to 100 based on job attributes.
    """
    score = 0
    title_lower = title.lower()
    desc_lower = description.lower()

    # 1. Fresher / Junior title (+25)
    if FRESHER_TITLE_PATTERN.search(title_lower):
        score += 25
    elif is_fresher_friendly:
        score += 15

    # 2. Java / Spring in Title (+25)
    if "java" in title_lower:
        score += 20
    if "spring" in title_lower or "backend" in title_lower:
        score += 10

    # 3. Core Frameworks in Description (+20)
    has_spring = any("spring" in s.lower() for s in matched_skills)
    has_hibernate = any("hibernate" in s.lower() or "jpa" in s.lower() for s in matched_skills)
    has_microservices = any("microservices" in s.lower() for s in matched_skills)

    if has_spring:
        score += 10
    if has_hibernate:
        score += 5
    if has_microservices:
        score += 5

    # 4. Verified Prime Tech Hub in India (+10)
    prime_cities = ["bengaluru", "bangalore", "pune", "hyderabad", "gurugram", "gurgaon", "noida", "chennai", "mumbai"]
    if any(city in location.lower() for city in prime_cities) or "remote" in location.lower():
        score += 10

    # 5. Database & API skills mentioned (+10)
    if re.search(r'\b(sql|mysql|postgresql|oracle|mongodb)\b', desc_lower):
        score += 5
    if re.search(r'\b(rest|restful|api)\b', desc_lower):
        score += 5

    # Clamp between 10 and 100
    return max(10, min(100, score))
