from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.scheduler.briefing import morning_briefing, follow_up_check
import logging

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def setup_scheduler():
    """Configure all scheduled jobs"""

    # Morning briefing - every day at 9 AM
    scheduler.add_job(
        morning_briefing,
        "cron",
        hour=9,
        minute=0,
        id="morning_briefing",
        replace_existing=True,
    )

    # Follow-up check - every 4 hours
    scheduler.add_job(
        follow_up_check,
        "interval",
        hours=4,
        id="follow_up_check",
        replace_existing=True,
    )

    logger.info("Scheduler configured successfully")


def start_scheduler():
    """Start the scheduler"""
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started")


def stop_scheduler():
    """Stop the scheduler"""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Scheduler stopped")
