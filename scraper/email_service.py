"""
Email notification service supporting:
1. Google Apps Script Webhook (Port 443 HTTPS - recommended for Render Free tier to bypass SMTP port blocks)
2. Resend API (Port 443 HTTPS)
3. Direct Gmail SMTP (Port 587 / 465)

Sends consolidated digest alerts for newly discovered Java fresher jobs.
Respects:
  - If no new jobs are discovered, NO email is sent.
  - Groups all newly inserted jobs in a single elegant HTML email digest per run.
  - Logs successful sends and failures in the Supabase email_logs table.
"""

import smtplib
import socket
import logging
import requests
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Dict, Any

from scraper.config import (
    SENDER_EMAIL,
    SENDER_APP_PASSWORD,
    RECEIVER_EMAIL,
    SMTP_HOST,
    SMTP_PORT,
    DASHBOARD_URL,
    GMAIL_WEBHOOK_URL,
    RESEND_API_KEY,
    RESEND_FROM_EMAIL,
)
from scraper.database import db

logger = logging.getLogger("job_tracker.email")


def generate_email_html(jobs: List[Dict[str, Any]]) -> str:
    """Generates a responsive, modern HTML email digest with job cards."""
    jobs_count = len(jobs)
    job_cards_html = ""

    for job in jobs:
        title = job.get("job_title", "Java Developer")
        company = job.get("company", "Company")
        location = job.get("location", "India")
        source = job.get("source", "Web")
        experience = job.get("experience", "Fresher / 0-2 Years")
        job_url = job.get("job_url", "#")
        relevance = job.get("relevance_score", 0)
        desc = job.get("description", "")
        # Clean preview excerpt
        desc_preview = (desc[:240] + "...") if len(desc) > 240 else (desc or "No description preview available.")

        # Tag pills
        is_fresher = job.get("is_fresher_friendly", False)
        fresher_badge = '<span style="background-color:#e0f2fe;color:#0369a1;padding:3px 8px;border-radius:12px;font-size:11px;font-weight:600;margin-right:6px;">Fresher Friendly</span>' if is_fresher else ''
        source_badge = f'<span style="background-color:#f1f5f9;color:#475569;padding:3px 8px;border-radius:12px;font-size:11px;font-weight:600;margin-right:6px;">{source}</span>'

        job_cards_html += f"""
        <div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:8px;padding:20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,0.05);">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;">
                <h3 style="margin:0 0 4px 0;font-size:18px;color:#0f172a;font-weight:700;">{title}</h3>
            </div>
            <div style="font-size:14px;color:#334155;font-weight:600;margin-bottom:10px;">
                🏢 {company} &nbsp;·&nbsp; 📍 {location} &nbsp;·&nbsp; ⏳ {experience}
            </div>
            <div style="margin-bottom:12px;">
                {fresher_badge}
                {source_badge}
                <span style="background-color:#f0fdf4;color:#166534;padding:3px 8px;border-radius:12px;font-size:11px;font-weight:600;">Match Score: {relevance}%</span>
            </div>
            <p style="color:#64748b;font-size:13px;line-height:1.5;margin:0 0 16px 0;">
                {desc_preview}
            </p>
            <a href="{job_url}" target="_blank" style="display:inline-block;background:#2563eb;color:#ffffff;text-decoration:none;font-size:13px;font-weight:600;padding:8px 18px;border-radius:6px;">
                Apply Now ↗
            </a>
        </div>
        """

    dashboard_button = ""
    if DASHBOARD_URL:
        dashboard_button = f"""
        <div style="text-align:center;margin-top:24px;">
            <a href="{DASHBOARD_URL}" style="display:inline-block;background:#0f172a;color:#ffffff;text-decoration:none;font-size:14px;font-weight:600;padding:10px 24px;border-radius:6px;">
                View All Stored Jobs on Dashboard ↗
            </a>
        </div>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;background:#f8fafc;margin:0;padding:24px;color:#1e293b;">
        <div style="max-width:680px;margin:0 auto;">
            <!-- Header -->
            <div style="background:linear-gradient(135deg, #1e293b 0%, #0f172a 100%);color:#ffffff;padding:24px 28px;border-radius:10px;margin-bottom:20px;text-align:center;">
                <h1 style="margin:0 0 6px 0;font-size:22px;letter-spacing:-0.5px;">☕ Java Fresher Job Tracker</h1>
                <p style="margin:0;font-size:14px;color:#94a3b8;">
                    Found <strong>{jobs_count} new</strong> Java fresher position{'s' if jobs_count > 1 else ''} in India
                </p>
            </div>

            <!-- Job Cards Container -->
            <div>
                {job_cards_html}
            </div>

            {dashboard_button}

            <!-- Footer -->
            <div style="margin-top:32px;text-align:center;font-size:12px;color:#94a3b8;border-top:1px solid #e2e8f0;padding-top:16px;">
                Automated update from your Java Job Tracker.<br>
                Filtered for: Core Java / Spring Boot · Freshers & 0-2 Yrs · India Locations
            </div>
        </div>
    </body>
    </html>
    """


def get_resilient_smtp_connection():
    """
    Establishes an SMTP connection compatible with cloud providers (like Render)
    that block port 465 or have IPv6 routing issues.
    Tries Port 587 (STARTTLS) first, then Port 465 (SSL), with IPv4 fallback.
    """
    # Priority order: 587 (STARTTLS) first for Render compatibility, then 465 (SSL)
    ports = [587, 465] if SMTP_PORT in (465, 587) else [SMTP_PORT, 587, 465]
    last_exception = None

    for port in ports:
        try:
            logger.info(f"Connecting to SMTP server {SMTP_HOST}:{port}...")
            if port == 465:
                server = smtplib.SMTP_SSL(SMTP_HOST, port, timeout=20)
            else:
                server = smtplib.SMTP(SMTP_HOST, port, timeout=20)
                server.ehlo()
                server.starttls()
                server.ehlo()
            return server
        except Exception as e:
            logger.warning(f"Connection to {SMTP_HOST}:{port} failed: {e}. Trying next option...")
            last_exception = e

    # Fallback: force IPv4 address resolution (fixes [Errno 101] Network unreachable on Linux containers)
    try:
        logger.info("Attempting IPv4 resolution fallback for SMTP...")
        addr_info = socket.getaddrinfo(SMTP_HOST, 587, socket.AF_INET, socket.SOCK_STREAM)
        if addr_info:
            ipv4_ip = addr_info[0][4][0]
            logger.info(f"Connecting directly to IPv4: {ipv4_ip}:587...")
            server = smtplib.SMTP(ipv4_ip, 587, timeout=20)
            server.ehlo()
            server.starttls()
            server.ehlo()
            return server
    except Exception as e:
        last_exception = e

    if last_exception:
        raise last_exception
    raise RuntimeError("Unable to establish SMTP connection.")


def send_new_jobs_email(new_jobs: List[Dict[str, Any]]) -> bool:
    """
    Sends a single consolidated email alert containing all newly discovered jobs.
    If new_jobs is empty, does nothing and returns False.
    Tries in priority order:
      1. Google Apps Script Webhook (Port 443 HTTPS - ideal for Render Free tier)
      2. Resend API (Port 443 HTTPS)
      3. Direct Gmail SMTP (Port 587/465)
    Records email_logs entries for each job in Supabase.
    """
    if not new_jobs:
        logger.info("No new jobs to notify. Skipping email transmission.")
        return False

    if not RECEIVER_EMAIL:
        logger.warning("RECEIVER_EMAIL is not configured. Skipping email.")
        return False

    jobs_count = len(new_jobs)
    subject = f"🔔 [Java Jobs] {jobs_count} New Java Fresher Job{'s' if jobs_count > 1 else ''} Discovered"
    html_content = generate_email_html(new_jobs)

    # -------------------------------------------------------------
    # Method 1: Google Apps Script Webhook (HTTPS Port 443)
    # Render Free tier allows all outbound HTTPS traffic!
    # Sends directly through the user's Gmail without SMTP restrictions.
    # -------------------------------------------------------------
    if GMAIL_WEBHOOK_URL:
        try:
            logger.info("Attempting email dispatch via Google Apps Script HTTPS Webhook (Port 443)...")
            payload = {
                "to": RECEIVER_EMAIL,
                "subject": subject,
                "html": html_content,
            }
            resp = requests.post(
                GMAIL_WEBHOOK_URL,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30,
                allow_redirects=True,
            )
            if resp.status_code in (200, 201, 302):
                logger.info(f"Successfully delivered email digest for {jobs_count} jobs via Google Apps Script to {RECEIVER_EMAIL}!")
                for job in new_jobs:
                    job_id = job.get("id")
                    if job_id:
                        db.log_email_attempt(job_id=job_id, recipient_email=RECEIVER_EMAIL, status="sent")
                return True
            else:
                logger.warning(f"Google Apps Script Webhook returned HTTP {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            logger.warning(f"Google Apps Script Webhook error: {e}. Trying fallback methods...")

    # -------------------------------------------------------------
    # Method 2: Resend API (HTTPS Port 443)
    # -------------------------------------------------------------
    if RESEND_API_KEY:
        try:
            logger.info("Attempting email dispatch via Resend HTTPS API (Port 443)...")
            headers = {
                "Authorization": f"Bearer {RESEND_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "from": RESEND_FROM_EMAIL,
                "to": [RECEIVER_EMAIL],
                "subject": subject,
                "html": html_content,
            }
            resp = requests.post("https://api.resend.com/emails", json=payload, headers=headers, timeout=30)
            if resp.status_code in (200, 201):
                logger.info(f"Successfully delivered email digest for {jobs_count} jobs via Resend to {RECEIVER_EMAIL}!")
                for job in new_jobs:
                    job_id = job.get("id")
                    if job_id:
                        db.log_email_attempt(job_id=job_id, recipient_email=RECEIVER_EMAIL, status="sent")
                return True
            else:
                logger.warning(f"Resend API returned HTTP {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            logger.warning(f"Resend API error: {e}. Trying fallback methods...")

    # -------------------------------------------------------------
    # Method 3: Direct Gmail SMTP (Port 587 / 465)
    # Note: Render Free Web Services block outbound raw SMTP sockets.
    # This works in local environments, CI/CD, or servers where SMTP is open.
    # -------------------------------------------------------------
    if SENDER_EMAIL and SENDER_APP_PASSWORD:
        try:
            logger.info(f"Attempting email dispatch via SMTP ({SMTP_HOST}:{SMTP_PORT})...")
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"Java Job Tracker <{SENDER_EMAIL}>"
            msg["To"] = RECEIVER_EMAIL
            msg.attach(MIMEText(html_content, "html"))

            server = get_resilient_smtp_connection()
            server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
            server.sendmail(SENDER_EMAIL, [RECEIVER_EMAIL], msg.as_string())
            server.quit()
            logger.info(f"Successfully delivered email digest for {jobs_count} jobs via SMTP to {RECEIVER_EMAIL}!")

            for job in new_jobs:
                job_id = job.get("id")
                if job_id:
                    db.log_email_attempt(job_id=job_id, recipient_email=RECEIVER_EMAIL, status="sent")
            return True

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Direct SMTP connection failed: {error_msg}")

    # If all configured transports failed
    failure_msg = (
        "Email delivery failed: Render Free blocks raw SMTP ports 25, 465, and 587. "
        "To receive email alerts on Render Free, configure GMAIL_WEBHOOK_URL (Google Apps Script HTTPS) "
        "or RESEND_API_KEY (Resend API HTTPS)."
    )
    logger.error(failure_msg)
    for job in new_jobs:
        job_id = job.get("id")
        if job_id:
            db.log_email_attempt(
                job_id=job_id,
                recipient_email=RECEIVER_EMAIL,
                status="failed",
                error_message=failure_msg,
            )
    return False
