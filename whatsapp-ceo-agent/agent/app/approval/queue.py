"""Simple in-memory approval queue for shadow mode replies."""
import logging
from typing import Optional
from pydantic import BaseModel
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class PendingApproval(BaseModel):
    messageId: str
    to: str  # WhatsApp recipient
    reply: str  # Draft reply
    originalSender: str  # Original message sender
    createdAt: datetime
    status: str = "pending"  # pending, approved, rejected


class ApprovalQueue:
    """Thread-safe in-memory approval queue."""

    def __init__(self):
        self._queue: dict[str, PendingApproval] = {}

    def add(self, messageId: str, to: str, reply: str, originalSender: str) -> PendingApproval:
        """Add a pending approval to the queue."""
        approval = PendingApproval(
            messageId=messageId,
            to=to,
            reply=reply,
            originalSender=originalSender,
            createdAt=datetime.now(timezone.utc),
        )
        self._queue[messageId] = approval
        logger.info({"messageId": messageId, "to": to}, "Added to approval queue")
        return approval

    def get(self, messageId: str) -> Optional[PendingApproval]:
        """Get a pending approval by message ID."""
        return self._queue.get(messageId)

    def approve(self, messageId: str) -> Optional[PendingApproval]:
        """Mark an approval as approved."""
        item = self._queue.get(messageId)
        if not item:
            logger.warning({"messageId": messageId}, "Approval not found")
            return None
        item.status = "approved"
        logger.info({"messageId": messageId}, "Approval approved")
        return item

    def reject(self, messageId: str) -> Optional[PendingApproval]:
        """Mark an approval as rejected."""
        item = self._queue.get(messageId)
        if not item:
            logger.warning({"messageId": messageId}, "Approval not found")
            return None
        item.status = "rejected"
        logger.info({"messageId": messageId}, "Approval rejected")
        return item

    def list_pending(self) -> list[PendingApproval]:
        """List all pending approvals."""
        return [item for item in self._queue.values() if item.status == "pending"]

    def cleanup_old(self, max_age_hours: int = 24) -> int:
        """Remove old approvals (approved/rejected older than max_age_hours)."""
        now = datetime.now(timezone.utc)
        to_remove = [
            mid
            for mid, item in self._queue.items()
            if item.status != "pending"
            and (now - item.createdAt).total_seconds() > max_age_hours * 3600
        ]
        for mid in to_remove:
            del self._queue[mid]
        return len(to_remove)


# Global singleton
approval_queue = ApprovalQueue()
