"""
Configuration module for the Java Job Tracker scraper.
Loads environment variables from .env or container environment.
"""

import os
from typing import List, Tuple

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Supabase Credentials
SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_SECRET_KEY: str = os.getenv("SUPABASE_SECRET_KEY", "").strip()

# Email Notifications (Google Apps Script HTTPS Webhook)
GMAIL_WEBHOOK_URL: str = os.getenv("GMAIL_WEBHOOK_URL", "").strip()
RECEIVER_EMAIL: str = os.getenv("RECEIVER_EMAIL", "").strip()

# Scraper Settings
INCLUDE_INTERNSHIPS: bool = os.getenv("INCLUDE_INTERNSHIPS", "true").lower() in ("true", "1", "yes")
REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "15"))
MAX_JOB_AGE_HOURS: int = int(os.getenv("MAX_JOB_AGE_HOURS", "24"))

# Optional Dashboard URL to include in email alerts
DASHBOARD_URL: str = os.getenv("DASHBOARD_URL", "").strip()


def validate_config(require_email: bool = False) -> Tuple[bool, List[str]]:
    """Validates required environment variables. Returns (is_valid, missing_keys)."""
    missing = []
    if not SUPABASE_URL:
        missing.append("SUPABASE_URL")
    if not SUPABASE_SECRET_KEY:
        missing.append("SUPABASE_SECRET_KEY")

    if require_email:
        if not GMAIL_WEBHOOK_URL:
            missing.append("GMAIL_WEBHOOK_URL")
        if not RECEIVER_EMAIL:
            missing.append("RECEIVER_EMAIL")

    return len(missing) == 0, missing
