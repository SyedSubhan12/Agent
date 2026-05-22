import logging
from app.config import settings

logger = logging.getLogger(__name__)


async def create_task(
    title: str,
    due_date: str | None = None,
    priority: str = "medium",
) -> dict:
    """Create a task in Notion or task manager"""
    if not settings.NOTION_API_KEY:
        return {
            "status": "simulated",
            "message": f"Task manager disabled - would create: {title}",
        }

    # TODO: Implement Notion API
    logger.info(f"Creating task: {title} with priority {priority}")

    return {
        "status": "success",
        "title": title,
        "due_date": due_date,
        "priority": priority,
        "message": f"Task '{title}' created with {priority} priority",
    }
