"""
app/core/config.py
──────────────────
Central configuration loaded from environment variables / .env file.
All subsystems import from here — no raw os.getenv() calls elsewhere.
"""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── App ───────────────────────────────────────────────────────────────────
    APP_NAME: str = "ContextCrunch"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # ── CORS ─────────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # ── Upload limits ─────────────────────────────────────────────────────────
    MAX_UPLOAD_SIZE_MB: int = 50
    UPLOAD_DIR: Path = Path("/tmp/contextcrunch/uploads")
    OUTPUT_DIR: Path = Path("/tmp/contextcrunch/outputs")

    # ── Redis / Celery ────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # ── Token counting ────────────────────────────────────────────────────────
    # Model encoding used by tiktoken. cl100k_base covers GPT-4 / Claude / etc.
    TIKTOKEN_ENCODING: str = "cl100k_base"

    # ── OCR ──────────────────────────────────────────────────────────────────
    OCR_LANGUAGES: list[str] = ["en"]
    OCR_GPU: bool = False  # set True if CUDA is available

    # ── Logging ───────────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def ensure_dirs(self) -> None:
        """Create upload/output directories on startup."""
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Cached singleton — import this everywhere, not Settings()."""
    settings = Settings()
    settings.ensure_dirs()
    return settings
