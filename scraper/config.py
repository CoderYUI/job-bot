"""
Configuration module for the Java Job Tracker scraper.
Loads environment variables from .env or Render environment.
"""

import os
from typing import List, Tuple
from dotenv import load_dotenv

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Supabase Credentials
SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_SECRET_KEY: str = os.getenv("SUPABASE_SECRET_KEY", "").strip()

# Email Notifications (Gmail SMTP or HTTPS Webhook / API)
SENDER_EMAIL: str = os.getenv("SENDER_EMAIL", "").strip()
SENDER_APP_PASSWORD: str = os.getenv("SENDER_APP_PASSWORD", "").strip().replace(" ", "")
RECEIVER_EMAIL: str = os.getenv("RECEIVER_EMAIL", "").strip()

# HTTPS Email Delivery (Render Free Web Services block outbound SMTP ports 25, 465, 587; HTTPS port 443 is open)
GMAIL_WEBHOOK_URL: str = os.getenv("GMAIL_WEBHOOK_URL", "").strip()
RESEND_API_KEY: str = os.getenv("RESEND_API_KEY", "").strip()
RESEND_FROM_EMAIL: str = os.getenv("RESEND_FROM_EMAIL", "onboarding@resend.dev").strip()

# SMTP Configuration
SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))

# Scraper Settings
INCLUDE_INTERNSHIPS: bool = os.getenv("INCLUDE_INTERNSHIPS", "true").lower() in ("true", "1", "yes")
MAX_JOBS_PER_SOURCE: int = int(os.getenv("MAX_JOBS_PER_SOURCE", "50"))
REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "15"))
MAX_JOB_AGE_HOURS: int = int(os.getenv("MAX_JOB_AGE_HOURS", "48"))

# Optional Dashboard URL to embed in notification emails
DASHBOARD_URL: str = os.getenv("DASHBOARD_URL", "").strip()


def validate_config(require_email: bool = False) -> Tuple[bool, List[str]]:
    """
    Validates that critical environment variables are set.
    Returns (is_valid, missing_keys_list).
    """
    missing = []
    if not SUPABASE_URL:
        missing.append("SUPABASE_URL")
    if not SUPABASE_SECRET_KEY:
        missing.append("SUPABASE_SECRET_KEY")

    if require_email:
        if not RECEIVER_EMAIL:
            missing.append("RECEIVER_EMAIL")
        if not GMAIL_WEBHOOK_URL and not RESEND_API_KEY:
            if not SENDER_EMAIL:
                missing.append("SENDER_EMAIL (or GMAIL_WEBHOOK_URL / RESEND_API_KEY)")
            if not SENDER_APP_PASSWORD:
                missing.append("SENDER_APP_PASSWORD (or GMAIL_WEBHOOK_URL / RESEND_API_KEY)")

    return len(missing) == 0, missing

