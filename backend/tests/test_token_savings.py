"""
app/utils/md_optimizer.py
─────────────────────────
Post-processing pipeline that cleans any raw Markdown string into a
context-dense, token-efficient form suitable for pasting into LLM chat.

Rules applied (in order):
  1. Collapse consecutive blank lines → single blank line
  2. Strip trailing whitespace from every line
  3. Remove BOM / zero-width characters
  4. Normalise heading spacing (blank line before # headlines)
  5. Deduplicate horizontal rules
  6. Trim leading/trailing document whitespace
  7. Inject the structured metadata header
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from app.core.schemas import FileType, TokenMetrics
from app.utils.token_counter import format_token_report


# ── Regex patterns (compiled once) ────────────────────────────────────────────

_RE_MULTI_BLANK  = re.compile(r"\n{3,}")
_RE_TRAIL_SPACE  = re.compile(r"[ \t]+$", re.MULTILINE)
_RE_ZERO_WIDTH   = re.compile(r"[\u200b\u200c\u200d\ufeff\u00ad]")
_RE_HEADING_GAP  = re.compile(r"(?<!\n\n)(#{1,6} )", re.MULTILINE)
_RE_MULTI_HR     = re.compile(r"(\n---\n){2,}")
_RE_BLANK_TABLE  = re.compile(r"\|\s*\|(\s*\|)*\n")   # all-empty table row


def _collapse_blank_lines(text: str) -> str:
    return _RE_MULTI_BLANK.sub("\n\n", text)


def _strip_trailing_whitespace(text: str) -> str:
    return _RE_TRAIL_SPACE.sub("", text)


def _remove_zero_width(text: str) -> str:
    return _RE_ZERO_WIDTH.sub("", text)


def _fix_heading_spacing(text: str) -> str:
    """Ensure every heading is preceded by a blank line (improves LLM parsing)."""
    return _RE_HEADING_GAP.sub(r"\n\n\1", text)


def _dedup_horizontal_rules(text: str) -> str:
    return _RE_MULTI_HR.sub("\n---\n", text)


def _remove_blank_table_rows(text: str) -> str:
    return _RE_BLANK_TABLE.sub("", text)


def optimize(raw_markdown: str) -> str:
    """
    Apply the full optimization pipeline to *raw_markdown*.
    Returns cleaned, token-efficient Markdown.
    """
    text = raw_markdown
    text = _remove_zero_width(text)
    text = _strip_trailing_whitespace(text)
    text = _remove_blank_table_rows(text)
    text = _collapse_blank_lines(text)
    text = _fix_heading_spacing(text)
    text = _dedup_horizontal_rules(text)
    text = text.strip()
    # Final pass: strip trailing whitespace from each line (handles edge cases)
    text = "\n".join(line.rstrip() for line in text.splitlines())
    return text


def inject_metadata_header(
    markdown: str,
    *,
    filename: str,
    file_type: FileType,
    token_metrics: TokenMetrics,
    section_count: int = 0,
    table_count: int = 0,
) -> str:
    """
    Prepend a compact XML metadata block so LLMs get immediate document context
    without wasting attention on layout heuristics.

    The header uses XML-style tags because most frontier models parse them
    reliably. Keeping it under ~60 tokens so overhead is negligible.
    """
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    token_line = format_token_report(token_metrics)

    header = (
        f"<doc_meta>\n"
        f"  file: {filename}\n"
        f"  type: {file_type.value}\n"
        f"  processed: {now}\n"
        f"  {token_line}\n"
        f"  sections: {section_count} | tables: {table_count}\n"
        f"</doc_meta>\n\n"
    )

    return header + markdown


def count_sections(markdown: str) -> int:
    """Count Markdown headings (all levels) as a structural summary stat."""
    return len(re.findall(r"^#{1,6} ", markdown, re.MULTILINE))


def count_tables(markdown: str) -> int:
    """Count Markdown tables (by separator row pattern)."""
    return len(re.findall(r"^\|[-:| ]+\|$", markdown, re.MULTILINE))
