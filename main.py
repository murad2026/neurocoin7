"""
NeuroCoin7 — main entry point.

Starts Flask app + APScheduler background jobs.
"""
import logging
import os

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

from web.app_factory import create_app
from core.scheduler import start_scheduler

app = create_app()

# Start background jobs (evaluation + adaptive learning)
start_scheduler()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=False)
