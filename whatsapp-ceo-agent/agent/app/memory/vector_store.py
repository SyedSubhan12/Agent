import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Initialize ChromaDB client
client = chromadb.PersistentClient(
    path=settings.CHROMA_PATH,
    settings=ChromaSettings(anonymized_telemetry=False),
)

collection = client.get_or_create_collection(
    name="conversations",
    metadata={"hnsw:space": "cosine"},
)


def get_context(sender: str, n: int = 10) -> list[dict]:
    """Retrieve recent conversation context for a sender.

    Uses metadata-only query (no vector embedding) for fast retrieval.
    Returns the most recent N message pairs.
    """
    try:
        # Use get() with where filter instead of query() — no embedding needed
        results = collection.get(
            where={"sender": sender},
            include=["documents", "metadatas"],
            limit=n * 2,  # n pairs = 2n messages
        )

        if not results or not results.get("documents"):
            return []

        messages = []
        # Sort by timestamp if available, otherwise use order returned
        for doc, meta in zip(results["documents"], results["metadatas"]):
            messages.append({
                "role": meta.get("role", "user"),
                "content": doc,
            })

        # Return last n messages (most recent)
        return messages[-n:] if len(messages) > n else messages
    except Exception as e:
        logger.error(f"Failed to get context: {e}", exc_info=True)
        return []


def save_context(sender: str, user_msg: str, ai_reply: str) -> None:
    """Save conversation to memory"""
    try:
        ts = datetime.utcnow().isoformat()
        msg_id_user = f"{sender}-u-{ts}"
        msg_id_ai = f"{sender}-a-{ts}"

        collection.add(
            documents=[user_msg, ai_reply],
            metadatas=[
                {"sender": sender, "role": "user", "ts": ts},
                {"sender": sender, "role": "assistant", "ts": ts},
            ],
            ids=[msg_id_user, msg_id_ai],
        )
    except Exception as e:
        logger.error(f"Failed to save context: {e}", exc_info=True)


def clear_sender_memory(sender: str) -> int:
    """Clear all memory for a sender"""
    try:
        results = collection.get(where={"sender": sender})
        count = len(results.get("ids", []))
        collection.delete(where={"sender": sender})
        return count
    except Exception as e:
        logger.error(f"Failed to clear memory: {e}", exc_info=True)
        return 0
