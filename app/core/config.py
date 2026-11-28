from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    # Security & Networking
    INTERNAL_API_KEY: str = Field(..., description="Shared secret for Spring Boot calls")
    SPRING_BOOT_URL: str = Field("http://localhost:8080")
    LOG_LEVEL: str = Field("INFO")

    # Groq AI Settings
    GROQ_API_KEY: str = Field(..., description="Groq API key")
    GROQ_MODEL: str = Field("openai/gpt-oss-120b")
    GROQ_TEMPERATURE: float = Field(0.4, ge=0.0, le=2.0)
    GROQ_MAX_OUTPUT_TOKENS: int = Field(2048, ge=256, le=8192)

    # Generation Limits
    DEFAULT_QUESTION_COUNT: int = Field(20, ge=1, le=50)
    MAX_QUESTION_COUNT: int = Field(50, ge=1, le=100)
    MAX_RESUME_CHARS: int = Field(6000, ge=500)

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()