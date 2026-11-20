"""
Main execution pipeline for Java Fresher Job Tracker.
Executes automated discovery, normalization, filtering, database persistence,
and email notification. Designed for execution via Render Cron (e.g. every 3 minutes).
"""

import sys
import logging
from typing import List, Dict, Any

from scraper.config import validate_config
from scraper.filters import (
    contains_java_in_description,
    is_india_job,
    is_senior_position,
)
from scraper.normalizer import normalize_job
from scraper.database import db
from scraper.email_service import send_new_jobs_email
from scraper.sources import (
    LinkedInSource,
    ShineSource,
    GreenhouseSource,
    LeverSource,
    JobicySource,
    RemotiveSource,
    AshbySource,
    CompanyCareersSource,
    WellfoundSource,
    HiringCafeSource,
    IndeedSource,
    NaukriSource,
)

# Configure structured console logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("job_tracker.main")


def run_pipeline() -> int:
    """
    Coordinates the complete job aggregation cycle across all configured sources.
    Returns the count of newly inserted jobs.
    """
    logger.info("==================================================")
    logger.info("🚀 Starting Java Fresher Job Tracker pipeline run")
    logger.info("==================================================")

    # Validate environment setup
    is_valid, missing = validate_config()
    if not is_valid:
        logger.warning(f"Note: Missing configuration keys: {', '.join(missing)}.")
        logger.warning("Pipeline will run with fallback/mock mode where database is unconfigured.")

    # Prioritized Source Connectors
    sources = [
        LinkedInSource(),
        ShineSource(),
        GreenhouseSource(),
        LeverSource(),
        JobicySource(),
        RemotiveSource(),
        AshbySource(),
        CompanyCareersSource(),
        HiringCafeSource(),
        WellfoundSource(),
        IndeedSource(),
        NaukriSource(),
    ]

    total_scanned = 0
    total_added = 0
    newly_saved_jobs: List[Dict[str, Any]] = []

    for source in sources:
        source_name = getattr(source, "name", source.__class__.__name__)
        logger.info(f"--- Fetching from source: {source_name} ---")
        log_id = db.log_scraper_start(source_name)
        source_found = 0
        source_added = 0

        try:
            # 1. Fetch raw listings from this independent source
            raw_jobs = source.fetch_jobs()
            source_found = len(raw_jobs)
            total_scanned += source_found

            for raw_job in raw_jobs:
                # 2. Standardize raw job data
                job = normalize_job(raw_job)
                if not job:
                    continue

                # 3. Apply Filters
                # Filter A: Must be Java related in description or title
                if not job.get("is_java_related"):
                    continue

                # Filter B: Must be located in India or India-remote
                if not is_india_job(
                    location=job.get("location", ""),
                    title=job.get("job_title", ""),
                    description=job.get("description", "")
                ):
                    continue

                # Filter C: Reject senior roles (> 2 yrs experience or senior title)
                if is_senior_position(
                    title=job.get("job_title", ""),
                    experience_text=job.get("experience", ""),
                    description=job.get("description", "")
                ):
                    continue

                # 4. Insert into Supabase if unique
                saved_job = db.insert_if_new(job)
                if saved_job:
                    source_added += 1
                    newly_saved_jobs.append(saved_job)

            # Record source metrics
            db.log_scraper_finish(
                log_id=log_id,
                jobs_found=source_found,
                jobs_added=source_added,
                status="completed"
            )
            total_added += source_added
            logger.info(f"Completed {source_name}: {source_found} found, {source_added} newly inserted.")

        except Exception as error:
            logger.exception(f"Source '{source_name}' encountered an error: {error}")
            db.log_scraper_finish(
                log_id=log_id,
                jobs_found=source_found,
                jobs_added=source_added,
                status="failed",
                error_message=str(error)
            )
            # Continue pipeline - one source failure never halts others
            continue

    logger.info("==================================================")
    logger.info(f"Pipeline run summary: {total_scanned} listings evaluated across all sources.")
    logger.info(f"Newly inserted qualifying jobs: {total_added}")
    logger.info("==================================================")

    # 5. Email Notifications: ONLY send if new jobs were actually discovered & inserted
    if newly_saved_jobs:
        logger.info(f"Delivering consolidated email alert for {len(newly_saved_jobs)} newly added jobs...")
        send_new_jobs_email(newly_saved_jobs)
    else:
        logger.info("ℹ️ No new jobs discovered in this execution cycle. Skipping email notification.")

    return total_added


def main():
    try:
        run_pipeline()
    except Exception as e:
        logger.critical(f"Critical unhandled error in scraper pipeline: {e}", exc_info=True)
    finally:
        logger.info("Pipeline execution finished cleanly. Ready for next scheduled cron cycle.")
        sys.exit(0)


if __name__ == "__main__":
    main()

