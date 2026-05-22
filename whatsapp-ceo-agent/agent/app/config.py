from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Agent settings
    AGENT_MODE: str = "shadow"  # shadow or autonomous
    CEO_NAME: str = "CEO"
    COMPANY_NAME: str = "Company"
    CONFIDENCE_THRESHOLD: float = 0.7
    MAX_REPLY_LENGTH: int = 500
    LLM_PROVIDER: str = "routeway"  # routeway

    # Routeway (OpenAI-compatible)
    ROUTEWAY_API_KEY: str = ""
    ROUTEWAY_MODEL: str = ""
    ROUTEWAY_BASE_URL: str = "https://api.routeway.ai/v1"
    LLM_TEMPERATURE: float = 0.7
    LLM_TIMEOUT: int = 30  # seconds
    LLM_MAX_OUTPUT_TOKENS: int = 500

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # ChromaDB
    CHROMA_PATH: str = "./memory_db"
    MEMORY_CONTEXT_SIZE: int = 10

    # Escalation
    ESCALATION_TELEGRAM_BOT_TOKEN: str = ""
    ESCALATION_TELEGRAM_CHAT_ID: str = ""

    # Security
    AGENT_API_KEY: str = "change-this-to-a-secure-key"
    RATE_LIMIT_WINDOW: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 20

    # Google Calendar
    GOOGLE_CALENDAR_ENABLED: bool = False
    GOOGLE_SERVICE_ACCOUNT_JSON_PATH: str = "./credentials/google.json"
    GOOGLE_CALENDAR_ID: str = "primary"

    # Notion
    NOTION_API_KEY: str = ""
    NOTION_DATABASE_ID: str = ""

    class Config:
        # Support running from either project root or `agent/` directory.
        env_file = (".env", "../.env")
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
