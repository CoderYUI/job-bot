"""
Main execution pipeline for Java Fresher Job Tracker.
Fetches LinkedIn jobs, checks Java + India + fresher/0-1/trainee/new-graduate criteria,
stores new listings in Supabase, and sends a simple email digest via Google Apps Script.
"""

import gc
import sys
import logging
from typing import List, Dict, Any

from scraper.config import validate_config
from scraper.filters import is_india_job, is_senior_position
from scraper.normalizer import normalize_job
from scraper.database import db
from scraper.email_service import send_new_jobs_email
from scraper.sources import LinkedInSource

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("job_tracker.main")


def run_pipeline() -> int:
    """Runs the LinkedIn job fetch, filter, store, and email cycle. Returns count of newly inserted jobs."""
    logger.info("Starting Java Fresher Job Tracker pipeline run...")

    is_valid, missing = validate_config()
    if not is_valid:
        logger.warning(f"Missing config keys: {', '.join(missing)}. Running with mock DB.")

    source = LinkedInSource()
    log_id = db.log_scraper_start(source.name)
    newly_saved_jobs: List[Dict[str, Any]] = []
    source_found = 0
    stats = {"stale": 0, "not_java": 0, "not_india": 0, "senior": 0, "not_fresher": 0}

    try:
        raw_jobs = source.fetch_jobs()
        source_found = len(raw_jobs)

        for raw_job in raw_jobs:
            job = normalize_job(raw_job)
            if not job:
                stats["stale"] += 1
                continue

            if not job.get("is_java_related"):
                stats["not_java"] += 1
                continue
            if not is_india_job(job.get("location", ""), job.get("job_title", ""), job.get("description", "")):
                stats["not_india"] += 1
                continue
            if is_senior_position(job.get("job_title", ""), job.get("experience", ""), job.get("description", "")):
                stats["senior"] += 1
                continue
            if not job.get("is_fresher_friendly"):
                stats["not_fresher"] += 1
                continue

            saved_job = db.insert_if_new(job)
            if saved_job:
                newly_saved_jobs.append(saved_job)

        db.log_scraper_finish(log_id=log_id, jobs_found=source_found, jobs_added=len(newly_saved_jobs), status="completed")
        logger.info(
            f"Completed LinkedIn: {source_found} new candidates -> {len(newly_saved_jobs)} inserted "
            f"(filtered: stale={stats['stale']}, not_java={stats['not_java']}, "
            f"not_india={stats['not_india']}, senior={stats['senior']}, not_fresher={stats['not_fresher']})."
        )

    except Exception as error:
        logger.exception(f"Pipeline error: {error}")
        db.log_scraper_finish(log_id=log_id, jobs_found=source_found, jobs_added=len(newly_saved_jobs), status="failed", error_message=str(error))

    if newly_saved_jobs:
        send_new_jobs_email(newly_saved_jobs)
    else:
        logger.info("No new qualifying jobs found. Skipping email.")

    gc.collect()
    return len(newly_saved_jobs)


def main():
    try:
        run_pipeline()
    except Exception as e:
        logger.critical(f"Unhandled error in pipeline: {e}", exc_info=True)
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
