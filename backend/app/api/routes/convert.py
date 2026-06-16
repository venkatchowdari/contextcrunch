"""
app/api/routes/convert.py
──────────────────────────
POST /api/v1/convert    — synchronous (small files, ≤ 5 MB, inline result)
POST /api/v1/upload     — asynchronous (any size, returns task_id)
"""

from __future__ import annotations

import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status
from loguru import logger

from app.core.config import get_settings
from app.core.schemas import ConversionResult, UploadResponse

settings = get_settings()
router = APIRouter()

# Synchronous threshold: files under this size are processed inline
SYNC_SIZE_THRESHOLD = 5 * 1024 * 1024  # 5 MB

# Allowed extensions
ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".xlsm", ".ods",
    ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp", ".gif",
    ".txt", ".py", ".js", ".ts", ".java", ".go", ".rs", ".c", ".cpp",
    ".cs", ".rb", ".php", ".swift", ".sh", ".sql", ".yaml", ".yml",
    ".json", ".toml", ".xml", ".html", ".css", ".md",
}


async def _save_upload(file: UploadFile) -> Path:
    """Save an uploaded file to the temp upload directory, return its path."""
    suffix = Path(file.filename or "upload").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type '{suffix}' is not supported.",
        )

    unique_name = f"{uuid.uuid4().hex}{suffix}"
    dest = settings.UPLOAD_DIR / unique_name

    async with aiofiles.open(dest, "wb") as f:
        total = 0
        while chunk := await file.read(1024 * 256):  # 256 KB chunks
            total += len(chunk)
            if total > settings.max_upload_bytes:
                dest.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.",
                )
            await f.write(chunk)

    logger.info(f"Saved upload: {file.filename!r} → {dest} ({total:,} bytes)")
    return dest


# ── Synchronous convert ────────────────────────────────────────────────────────

@router.post(
    "/convert",
    response_model=ConversionResult,
    summary="Convert file to Markdown (synchronous)",
)
async def convert_sync(
    file: UploadFile = File(...),
    use_async: bool = Query(False),
) -> ConversionResult:
    dest = await _save_upload(file)

    file_size = dest.stat().st_size
    if use_async or file_size > SYNC_SIZE_THRESHOLD:
        dest.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_202_ACCEPTED,
            detail={
                "message": "File is large — use POST /upload for async processing.",
                "threshold_mb": SYNC_SIZE_THRESHOLD // (1024 * 1024),
            },
        )

    from app.services.conversion_service import convert_file

    # ── CRITICAL: parse FIRST, delete AFTER ──────────────────────────────────
    # Do NOT use try/finally with dest.unlink() wrapping convert_file().
    # PyMuPDF (and pandas) hold the file open during parsing — deleting it
    # mid-read raises "document closed" / PermissionError on Windows.
    # Pattern: capture result → delete → return.
    result = None
    error = None
    try:
        result = convert_file(dest)
    except (RuntimeError, ValueError) as exc:
        error = str(exc)
    except Exception as exc:
        logger.exception(f"Unexpected error converting {dest.name}")
        error = f"Internal error: {exc}"

    # File is fully read at this point — safe to delete
    dest.unlink(missing_ok=True)

    if error:
        raise HTTPException(status_code=422, detail=error)

    return result


# ── Asynchronous upload ────────────────────────────────────────────────────────

@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload file for async Markdown conversion",
)
async def upload_async(
    file: UploadFile = File(...),
) -> UploadResponse:
    dest = await _save_upload(file)
    file_size = dest.stat().st_size

    from app.services.celery_worker import convert_file_task

    task = convert_file_task.delay(str(dest))
    logger.info(f"Queued task {task.id} for {file.filename!r}")

    return UploadResponse(
        task_id=task.id,
        filename=file.filename or dest.name,
        file_size_bytes=file_size,
    )
