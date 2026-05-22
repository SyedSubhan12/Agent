import httpx
import logging
from app.config import settings

logger = logging.getLogger(__name__)


async def notify_telegram(message: str) -> bool:
    """Send escalation notification via Telegram"""
    if not settings.ESCALATION_TELEGRAM_BOT_TOKEN or not settings.ESCALATION_TELEGRAM_CHAT_ID:
        return False

    text = f"🚨 *CEO Agent Escalation*\n\n{message}"

    try:
        url = f"https://api.telegram.org/bot{settings.ESCALATION_TELEGRAM_BOT_TOKEN}/sendMessage"
        async with httpx.AsyncClient() as client:
            await client.post(url, json={
                "chat_id": settings.ESCALATION_TELEGRAM_CHAT_ID,
                "text": text,
                "parse_mode": "Markdown",
            })
        return True
    except Exception as e:
        logger.error(f"Failed to send Telegram notification: {e}", exc_info=True)
        return False


async def notify_email(subject: str, body: str) -> bool:
    """Send escalation notification via email"""
    # TODO: Implement email notification
    logger.info(f"Email notification: {subject} - {body}")
    return False


async def send_escalation(sender: str, message: str, reasons: list[str]) -> None:
    """Send escalation through all configured channels"""
    notification_text = (
        f"Sender: {sender}\n"
        f"Message: {message[:200]}\n"
        f"Reasons: {', '.join(reasons)}"
    )

    if settings.ESCALATION_TELEGRAM_BOT_TOKEN:
        await notify_telegram(notification_text)
