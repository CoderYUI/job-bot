"""
Email notification service using Google Apps Script (HTTPS Webhook).
Sends a single simple HTML digest when newly discovered Java fresher jobs are added.
Skips sending if 0 new jobs were inserted.
"""

import html
import logging
import requests
from typing import List, Dict, Any

from scraper.config import GMAIL_WEBHOOK_URL, RECEIVER_EMAIL, DASHBOARD_URL
from scraper.database import db

logger = logging.getLogger("job_tracker.email")


def generate_email_html(jobs: List[Dict[str, Any]]) -> str:
    """Generates a simple, clean HTML email listing newly found jobs."""
    items_html = []

    for job in jobs:
        title = html.escape(job.get("job_title", "Java Developer"))
        company = html.escape(job.get("company", "Company"))
        location = html.escape(job.get("location", "India"))
        experience = html.escape(job.get("experience", "Fresher / 0-1 Years"))
        job_url = html.escape(job.get("job_url", "#"), quote=True)

        items_html.append(
            f"""
            <li style="margin-bottom:14px;padding-bottom:12px;border-bottom:1px solid #e5e7eb;">
                <strong>{title}</strong><br>
                <span style="color:#4b5563;font-size:14px;">{company} · {location} · {experience}</span><br>
                <a href="{job_url}" target="_blank" style="color:#2563eb;font-size:14px;">Apply on LinkedIn &rarr;</a>
            </li>
            """
        )

    dashboard_link = ""
    if DASHBOARD_URL:
        safe_url = html.escape(DASHBOARD_URL, quote=True)
        dashboard_link = f'<p style="margin-top:16px;"><a href="{safe_url}" target="_blank">Open Job Dashboard &rarr;</a></p>'

    count = len(jobs)
    return f"""
    <html>
      <body style="font-family:Arial,sans-serif;color:#111827;line-height:1.5;max-width:600px;margin:0 auto;padding:16px;">
        <h2 style="margin-bottom:6px;">Java Fresher Jobs ({count} New)</h2>
        <p style="color:#6b7280;margin-top:0;">Filtered for Java + Fresher / 0-1 Yrs / Trainee / New Graduate in India.</p>
        <ul style="list-style:none;padding:0;margin:16px 0;">
          {''.join(items_html)}
        </ul>
        {dashboard_link}
      </body>
    </html>
    """


def send_new_jobs_email(new_jobs: List[Dict[str, Any]]) -> bool:
    """Sends a consolidated email via Google Apps Script Webhook if new_jobs is non-empty."""
    if not new_jobs:
        logger.info("No new jobs to notify. Skipping email.")
        return False

    if not GMAIL_WEBHOOK_URL or not RECEIVER_EMAIL:
        logger.warning("GMAIL_WEBHOOK_URL or RECEIVER_EMAIL is missing. Skipping email.")
        return False

    jobs_count = len(new_jobs)
    subject = f"[Java Jobs] {jobs_count} New Fresher Job{'s' if jobs_count > 1 else ''} Found"
    payload = {
        "to": RECEIVER_EMAIL,
        "subject": subject,
        "html": generate_email_html(new_jobs),
    }

    try:
        resp = requests.post(
            GMAIL_WEBHOOK_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30,
            allow_redirects=True,
        )
        if resp.status_code in (200, 201, 302):
            logger.info(f"Delivered email digest for {jobs_count} jobs to {RECEIVER_EMAIL}.")
            for job in new_jobs:
                if job.get("id"):
                    db.log_email_attempt(job_id=job["id"], recipient_email=RECEIVER_EMAIL, status="sent")
            return True

        error_msg = f"Apps Script Webhook returned HTTP {resp.status_code}: {resp.text[:200]}"
    except Exception as e:
        error_msg = str(e)

    logger.error(f"Failed to send email via Apps Script Webhook: {error_msg}")
    for job in new_jobs:
        if job.get("id"):
            db.log_email_attempt(
                job_id=job["id"],
                recipient_email=RECEIVER_EMAIL,
                status="failed",
                error_message=error_msg,
            )
    return False
