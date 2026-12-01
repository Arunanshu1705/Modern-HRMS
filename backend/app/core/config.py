from datetime import time
from pathlib import Path
from typing import Optional

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
INSECURE_SECRET_KEY = "your-secret-key-change-this-in-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", case_sensitive=True, extra="ignore"
    )

    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/peoplehub"

    # JWT
    SECRET_KEY: str = INSECURE_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # OpenAI (optional - the assistant falls back to built-in rules without a key)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Application
    APP_NAME: str = "PeopleHub HRMS"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    FRONTEND_URL: str = "http://localhost:8501"
    PAYSLIP_DIR: Path = BACKEND_DIR / "payslips"
    CHROMA_DIR: Path = BACKEND_DIR / "chroma_data"  # search index, safe to delete

    # HR policy: a check-in at or after this time counts as late
    LATE_AFTER: time = time(9, 0)

    @field_validator("OPENAI_API_KEY")
    @classmethod
    def _ignore_placeholder_key(cls, value):
        """Treat a blank or template value as "not configured"."""
        if not value or not value.strip() or value.strip().startswith("your-"):
            return None
        return value.strip()

    @model_validator(mode="after")
    def _require_secret_key(self):
        """A guessable key would let anyone forge an admin token."""
        if not self.DEBUG and (self.SECRET_KEY == INSECURE_SECRET_KEY or len(self.SECRET_KEY) < 32):
            raise ValueError(
                "SECRET_KEY must be set to a random value of at least 32 characters. "
                "Run 'python setup_env.py' to create backend/.env."
            )
        return self


settings = Settings()
