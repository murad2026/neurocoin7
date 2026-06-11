"""APScheduler setup — starts all background jobs."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

log = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def get_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = BackgroundScheduler(timezone="UTC")
    return _scheduler


def start_scheduler():
    scheduler = get_scheduler()
    if scheduler.running:
        return

    from core.ml_trainer import run_evaluation_cycle
    from app.adaptive_learning import AdaptiveLearningSystem

    # Evaluate open signals 5 min after each candle close (every hour at :05)
    scheduler.add_job(
        run_evaluation_cycle,
        CronTrigger(minute=5),
        id="evaluate_signals",
        replace_existing=True,
        misfire_grace_time=300,
    )

    # Adaptive learning every 6 hours
    scheduler.add_job(
        lambda: AdaptiveLearningSystem().run_adaptive_learning(),
        IntervalTrigger(hours=6),
        id="adaptive_learning",
        replace_existing=True,
        misfire_grace_time=600,
    )

    scheduler.start()
    log.info("APScheduler started with %d jobs", len(scheduler.get_jobs()))


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
