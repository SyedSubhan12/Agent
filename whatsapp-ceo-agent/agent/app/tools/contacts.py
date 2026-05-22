import logging

logger = logging.getLogger(__name__)

# Sample contact database (replace with real CRM integration)
CONTACTS_DB = {
    "john@example.com": {"name": "John Investor", "company": "VC Firm", "vip": True},
    "jane@client.com": {"name": "Jane Client", "company": "Enterprise Corp", "vip": True},
    "+1234567890": {"name": "Bob Partner", "company": "Partner LLC", "vip": False},
}


async def lookup_contact(query: str) -> dict:
    """Look up a contact by name, email, or phone"""
    query_lower = query.lower().strip()

    # Direct lookup
    if query_lower in CONTACTS_DB:
        return {
            "status": "found",
            "contact": CONTACTS_DB[query_lower],
        }

    # Fuzzy search
    for key, contact in CONTACTS_DB.items():
        if query_lower in key.lower() or query_lower in contact["name"].lower():
            return {
                "status": "found",
                "contact": contact,
            }

    return {
        "status": "not_found",
        "message": f"Contact not found for: {query}",
    }
