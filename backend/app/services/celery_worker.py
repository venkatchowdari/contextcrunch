"""
app/services/celery_worker.py
──────────────────────────────
Celery application and task definitions.

Start a worker:
    celery -A app.services.celery_worker worker --loglevel=info

Monitor tasks (Flower UI):
    celery -A app.services.celery_worker flower --port=5555
"""

from __future__ import annotations

from pathlib import Path

from celery import Celery
from loguru import logger

from app.core.config import get_settings

settings = get_settings()

# ── Celery application ─────────────────────────────────────────────────────────
celery_app = Celery(
    "contextcrunch",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    result_expires=3600,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    broker_connection_retry_on_startup=True,  # silence Celery 6.0 deprecation warning
)


# ── Tasks ──────────────────────────────────────────────────────────────────────

@celery_app.task(
    bind=True,
    name="contextcrunch.convert_file",
    max_retries=2,
    default_retry_delay=5,
)
def convert_file_task(self, file_path: str) -> dict:
    """
    Celery task: convert a file at *file_path* to optimised Markdown.

    IMPORTANT: parse fully before deleting the file.
    PyMuPDF and pandas keep the file handle open during parsing —
    deleting in a finally block causes "document closed" errors.
    """
    from app.services.conversion_service import convert_file

    path = Path(file_path)
    logger.info(f"Task {self.request.id}: processing {path.name}")

    # Step 1: parse (file must exist and remain open throughout)
    result = None
    error = None
    try:
        result = convert_file(path)
    except Exception as exc:
        logger.exception(f"Task {self.request.id} failed: {exc}")
        error = exc

    # Step 2: file fully read — safe to delete now
    if path.exists():
        try:
            path.unlink()
            logger.debug(f"Cleaned up {path}")
        except OSError as e:
            logger.warning(f"Could not delete temp file {path}: {e}")

    # Step 3: raise or return
    if error:
        raise self.retry(exc=error)

    return result.model_dump()
