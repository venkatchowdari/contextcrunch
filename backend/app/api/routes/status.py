"""
app/api/routes/status.py
─────────────────────────
GET /api/v1/status/{task_id} — poll Celery task result from Redis backend.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from loguru import logger

from app.core.schemas import ConversionResult, TaskStatus, TaskStatusResponse

router = APIRouter()


@router.get(
    "/status/{task_id}",
    response_model=TaskStatusResponse,
    summary="Poll async conversion task status",
)
async def get_task_status(task_id: str) -> TaskStatusResponse:
    """
    Returns one of:
      - PENDING    → task accepted but not yet started
      - PROCESSING → Celery worker is actively converting
      - SUCCESS    → conversion complete, result included
      - FAILURE    → conversion failed, error message included
    """
    from app.services.celery_worker import celery_app

    try:
        async_result = celery_app.AsyncResult(task_id)
        celery_state = async_result.state
    except Exception as exc:
        logger.warning(f"Could not query task {task_id}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Task queue unavailable. Is Redis running?",
        )

    if celery_state == "PENDING":
        return TaskStatusResponse(task_id=task_id, status=TaskStatus.PENDING)

    if celery_state == "STARTED":
        return TaskStatusResponse(task_id=task_id, status=TaskStatus.PROCESSING)

    if celery_state == "SUCCESS":
        raw = async_result.result or {}
        try:
            result = ConversionResult(**raw)
        except Exception as exc:
            logger.error(f"Failed to deserialise task result for {task_id}: {exc}")
            return TaskStatusResponse(
                task_id=task_id,
                status=TaskStatus.FAILURE,
                error="Result deserialisation failed",
            )
        return TaskStatusResponse(
            task_id=task_id,
            status=TaskStatus.SUCCESS,
            result=result,
        )

    if celery_state == "FAILURE":
        error_str = str(async_result.result) if async_result.result else "Unknown error"
        return TaskStatusResponse(
            task_id=task_id,
            status=TaskStatus.FAILURE,
            error=error_str,
        )

    # RETRY / REVOKED / other states
    return TaskStatusResponse(task_id=task_id, status=TaskStatus.PENDING)
