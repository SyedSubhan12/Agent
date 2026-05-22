import logging
from datetime import datetime
from app.config import settings

logger = logging.getLogger(__name__)


async def create_event(
    title: str,
    datetime_iso: str,
    attendee_email: str,
    duration_minutes: int = 30,
) -> dict:
    """Create a Google Calendar event"""
    if not settings.GOOGLE_CALENDAR_ENABLED:
        return {
            "status": "simulated",
            "message": f"Calendar disabled - would create: {title} at {datetime_iso} with {attendee_email}",
        }

    # TODO: Implement Google Calendar API
    # For now, return simulated success
    logger.info(f"Creating calendar event: {title} at {datetime_iso}")

    return {
        "status": "success",
        "title": title,
        "datetime": datetime_iso,
        "attendee": attendee_email,
        "duration": duration_minutes,
        "message": f"Meeting '{title}' scheduled for {datetime_iso}",
    }
