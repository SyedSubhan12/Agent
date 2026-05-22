import re
import logging
from app.config import settings

logger = logging.getLogger(__name__)

# VIP patterns to check
VIP_PATTERNS = [
    r"investor",
    r"board",
    r"series",
    r"funding",
    r"acquisition",
    r"legal",
    r"lawsuit",
    r"contract",
]

# Urgency patterns
URGENT_PATTERNS = [
    r"\b(urgent|urgency|urgently)\b",
    r"\b(asap|emergency|critical)\b",
    r"\b(immediately|right now|right away)\b",
    r"!\s*!",  # Double exclamation
]

# Financial patterns
FINANCIAL_PATTERNS = [
    r"\$\d{4,}",  # Dollar amounts over $1000
    r"\b(wire|transfer|payment)\b",
    r"\b(invoice|billing|budget)\b",
]

# In-memory VIP phone list (synced from admin API)
_vip_phones: set[str] = set()


def sync_vip_list(vip_phones: list[str]) -> None:
    """Update the VIP list from admin API or configuration."""
    global _vip_phones
    _vip_phones = set(vip_phones)
    logger.info({"vip_count": len(_vip_phones)}, "VIP list synced")


def is_vip(sender: str) -> bool:
    """Check if sender phone number is in VIP list."""
    # Normalize phone numbers for comparison (remove spaces, dashes, plus)
    def normalize(phone: str) -> str:
        return "".join(c for c in phone if c.isdigit())

    normalized_sender = normalize(sender)
    return any(normalize(vip) == normalized_sender for vip in _vip_phones)


def check_escalation(sender: str, message: str) -> dict:
    """Determine if message requires escalation"""
    reasons = []

    # Check VIP
    if is_vip(sender):
        reasons.append("VIP sender")

    # Check urgency
    message_lower = message.lower()
    for pattern in URGENT_PATTERNS:
        if re.search(pattern, message_lower):
            reasons.append("Urgent message detected")
            break

    # Check financial
    for pattern in FINANCIAL_PATTERNS:
        if re.search(pattern, message_lower):
            reasons.append("Financial matter detected")
            break

    # Check generic VIP patterns
    for pattern in VIP_PATTERNS:
        if re.search(pattern, message_lower):
            reasons.append("VIP-related topic")
            break

    return {
        "requires_escalation": len(reasons) > 0,
        "reasons": reasons,
    }
