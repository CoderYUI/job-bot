"""
Continuous background runner for Java Fresher Job Tracker.
Runs the job aggregation pipeline in a continuous loop every N minutes.
Useful for local execution or running as a free persistent background task.
"""

import time
import sys
import logging
from scraper.main import run_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("job_tracker.worker")

INTERVAL_SECONDS = 180  # 3 minutes


def start_worker(interval: int = INTERVAL_SECONDS):
    logger.info(f"Starting continuous job tracker worker (Interval: {interval} seconds)...")
    try:
        while True:
            logger.info("Executing scheduled scraper cycle...")
            try:
                run_pipeline()
            except Exception as e:
                logger.error(f"Error during execution cycle: {e}", exc_info=True)

            logger.info(f"Sleeping for {interval} seconds until next execution cycle...")
            time.sleep(interval)
    except KeyboardInterrupt:
        logger.info("Worker stopped by user.")
        sys.exit(0)


if __name__ == "__main__":
    start_worker()

