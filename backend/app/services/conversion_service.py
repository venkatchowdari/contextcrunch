"""
app/services/conversion_service.py
────────────────────────────────────
Orchestration layer: receives a file path, delegates to the right parser,
runs the Markdown optimizer, injects metadata, counts tokens, returns result.

Both the synchronous (direct response) and async (Celery task) paths call
this service — keeping the logic DRY.
"""

from __future__ import annotations

import time
from pathlib import Path

from loguru import logger

from app.core.schemas import ConversionResult, FileType
from app.parsers.parsers import get_parser
from app.utils.md_optimizer import (
    count_sections,
    count_tables,
    inject_metadata_header,
    optimize,
)
from app.utils.token_counter import build_token_metrics


# ── File-type detection ────────────────────────────────────────────────────────

_EXT_TO_TYPE: dict[str, FileType] = {
    ".pdf":  FileType.PDF,
    ".docx": FileType.DOCX,
    ".doc":  FileType.DOCX,
    ".xlsx": FileType.XLSX,
    ".xls":  FileType.XLSX,
    ".xlsm": FileType.XLSX,
    ".ods":  FileType.XLSX,
    ".png":  FileType.IMAGE,
    ".jpg":  FileType.IMAGE,
    ".jpeg": FileType.IMAGE,
    ".tiff": FileType.IMAGE,
    ".tif":  FileType.IMAGE,
    ".bmp":  FileType.IMAGE,
    ".webp": FileType.IMAGE,
    ".gif":  FileType.IMAGE,
    ".txt":  FileType.TEXT,
    ".text": FileType.TEXT,
}


def detect_file_type(path: Path) -> FileType:
    return _EXT_TO_TYPE.get(path.suffix.lower(), FileType.CODE)


# ── Main conversion entry point ────────────────────────────────────────────────

def convert_file(path: Path) -> ConversionResult:
    """
    Full conversion pipeline for a single file.

    Steps:
      1. Detect file type
      2. Parse → (raw_text, raw_markdown)
      3. Optimize Markdown (whitespace, headings, dedup)
      4. Count tokens: before (raw_text) vs after (optimized_markdown)
      5. Inject metadata header
      6. Build and return ConversionResult

    Raises:
      RuntimeError if a required library is not installed.
      ValueError   if the file is empty or unreadable.
    """
    t_start = time.perf_counter()

    file_type = detect_file_type(path)
    logger.info(f"Converting {path.name!r} as {file_type.value}")

    # ── Parse ─────────────────────────────────────────────────────────────────
    parser = get_parser(path)
    try:
        raw_text, raw_markdown = parser.parse(path)
    except Exception as exc:
        logger.exception(f"Parser failed for {path.name}: {exc}")
        raise RuntimeError(f"Parsing failed: {exc}") from exc

    if not raw_text.strip():
        raise ValueError(f"No content could be extracted from '{path.name}'")

    # ── Optimize ──────────────────────────────────────────────────────────────
    optimized_md = optimize(raw_markdown)

    # ── Token metrics (before = raw_text, after = optimized_md) ───────────────
    token_metrics = build_token_metrics(raw_text, optimized_md)

    # ── Structural summary stats ───────────────────────────────────────────────
    sections = count_sections(optimized_md)
    tables   = count_tables(optimized_md)

    # ── Inject metadata header ────────────────────────────────────────────────
    final_md = inject_metadata_header(
        optimized_md,
        filename=path.name,
        file_type=file_type,
        token_metrics=token_metrics,
        section_count=sections,
        table_count=tables,
    )

    elapsed_ms = (time.perf_counter() - t_start) * 1000
    logger.success(
        f"✔ {path.name} → {token_metrics.savings:,} tokens saved "
        f"({token_metrics.savings_pct}%) in {elapsed_ms:.0f} ms"
    )

    return ConversionResult(
        filename=path.name,
        file_type=file_type,
        markdown=final_md,
        token_metrics=token_metrics,
        processing_time_ms=round(elapsed_ms, 1),
    )
