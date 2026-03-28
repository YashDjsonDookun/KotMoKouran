from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.core.db import init_db
from app.core.logging import setup_logging, get_logger

logger = get_logger("scheduler")


def fast_poll_job():
    from app.engine.pipeline import run_pipeline
    logger.info("fast_poll_triggered")
    run_pipeline("ceb")


def daily_archive_job():
    logger.info("daily_archive_triggered")


def daily_digest_job():
    logger.info("daily_digest_triggered")


def start_scheduler():
    setup_logging()
    init_db()

    settings = get_settings()
    scheduler = BlockingScheduler()

    scheduler.add_job(
        fast_poll_job,
        IntervalTrigger(minutes=settings.scheduler.fast_poll_minutes),
        id="fast_poll",
        name="Fast Poll - CEB Outages",
        max_instances=1,
    )

    scheduler.add_job(
        daily_archive_job,
        CronTrigger(hour=settings.scheduler.daily_hour, minute=settings.scheduler.daily_minute),
        id="daily_archive",
        name="Daily Archive & Compact",
        max_instances=1,
    )

    scheduler.add_job(
        daily_digest_job,
        CronTrigger(hour=settings.alerts.daily_digest_hour),
        id="daily_digest",
        name="Daily Digest",
        max_instances=1,
    )

    logger.info("scheduler_starting", jobs=len(scheduler.get_jobs()))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("scheduler_shutdown")


if __name__ == "__main__":
    start_scheduler()
