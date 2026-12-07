"""
Unified Web Server for Java Fresher Job Tracker.
- Serves the static frontend (HTML/CSS/JS) at '/'
- Triggers the scraper pipeline at '/cron'
Designed for Render Free Web Service + cron-job.org (100% Free, Zero Payment Info).
"""

import gc
import os
import sys
import json
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("job_tracker.server")

PORT = int(os.getenv("PORT", "8000"))
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")

# Lock to prevent overlapping scrape runs if cron pings rapidly
scrape_lock = threading.Lock()


class UnifiedHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Serve files directly from frontend/ directory
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def do_GET(self):
        # 1. Cron Trigger Endpoint
        if self.path.startswith("/cron"):
            logger.info("Received /cron trigger from external scheduler...")

            # Run in thread or lock to avoid concurrent runs
            if scrape_lock.locked():
                self.send_response(429)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "already_running"}).encode("utf-8"))
                return

            def execute_job():
                with scrape_lock:
                    try:
                        from scraper.main import run_pipeline
                        added = run_pipeline()
                        logger.info(f"Cron execution finished. Added {added} new jobs.")
                    except Exception as e:
                        logger.error(f"Error executing scraper via /cron: {e}")
                    finally:
                        gc.collect()

            # Run pipeline asynchronously so HTTP response returns immediately without timing out!
            threading.Thread(target=execute_job, daemon=True).start()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "success",
                "message": "Scraper pipeline triggered in background."
            }).encode("utf-8"))
            return

        # 2. Health check endpoint
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"healthy"}')
            return

        # 3. Static frontend files (index.html, style.css, script.js, config.js)
        return super().do_GET()


def run_server():
    server_address = ("", PORT)
    httpd = ThreadingHTTPServer(server_address, UnifiedHandler)
    logger.info(f"🚀 Java Job Tracker Unified Server running on port {PORT}...")
    logger.info(f"📁 Serving frontend from: {FRONTEND_DIR}")
    logger.info("⏱️  Cron endpoint available at: /cron")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server shutting down.")
        httpd.server_close()


if __name__ == "__main__":
    run_server()

