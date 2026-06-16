"""
app/core/schemas.py
───────────────────
All Pydantic models shared across routes and services.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ── Enums ─────────────────────────────────────────────────────────────────────

class FileType(str, Enum):
    PDF   = "pdf"
    DOCX  = "docx"
    XLSX  = "xlsx"
    IMAGE = "image"
    CODE  = "code"
    TEXT  = "text"
    UNKNOWN = "unknown"


class TaskStatus(str, Enum):
    PENDING    = "pending"
    PROCESSING = "processing"
    SUCCESS    = "success"
    FAILURE    = "failure"


# ── Token metrics ──────────────────────────────────────────────────────────────

class TokenMetrics(BaseModel):
    """Before/after token counts produced by tiktoken."""
    encoding: str = Field(..., description="Tiktoken encoding name")
    raw_tokens: int = Field(..., ge=0, description="Tokens in raw extracted text")
    optimized_tokens: int = Field(..., ge=0, description="Tokens in final Markdown")
    savings: int = Field(..., description="raw_tokens - optimized_tokens")
    savings_pct: float = Field(..., description="Percentage reduction")


# ── Conversion result ─────────────────────────────────────────────────────────

class ConversionResult(BaseModel):
    """Returned synchronously for small files or polled for async tasks."""
    task_id: Optional[str] = None
    filename: str
    file_type: FileType
    markdown: str = Field(..., description="Optimised Markdown output")
    token_metrics: TokenMetrics
    processing_time_ms: float


# ── Task status (async path) ──────────────────────────────────────────────────

class TaskStatusResponse(BaseModel):
    task_id: str
    status: TaskStatus
    result: Optional[ConversionResult] = None
    error: Optional[str] = None


# ── Upload response (immediate) ───────────────────────────────────────────────

class UploadResponse(BaseModel):
    """Returned immediately after a file upload when using the async queue."""
    task_id: str
    filename: str
    file_size_bytes: int
    message: str = "File accepted. Poll /api/v1/status/{task_id} for result."
