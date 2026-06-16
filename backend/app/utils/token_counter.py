"""
app/utils/token_counter.py
──────────────────────────
Token counting utilities using tiktoken.

Provides the core "before vs after" metric that proves ContextCrunch's value:
how many tokens did we SAVE the user before they paste into ChatGPT / Claude?
"""

from __future__ import annotations

from functools import lru_cache

import tiktoken
from loguru import logger

from app.core.config import get_settings
from app.core.schemas import TokenMetrics

settings = get_settings()


@lru_cache(maxsize=4)
def _get_encoder(encoding_name: str) -> "tiktoken.Encoding | None":
    """
    Cache encoder instances — loading is expensive (~50 ms first call).
    Returns None if tiktoken BPE file cannot be downloaded (offline/firewalled),
    in which case count_tokens() falls back to a character-based estimate.
    """
    try:
        return tiktoken.get_encoding(encoding_name)
    except Exception as exc:
        logger.warning(
            f"tiktoken encoder '{encoding_name}' unavailable ({type(exc).__name__}). "
            "Falling back to character-based token estimate (~4 chars/token). "
            "On your machine this will use the real encoder once BPE file is downloaded."
        )
        return None


def count_tokens(text: str, encoding: str | None = None) -> int:
    """
    Count tokens in *text* using tiktoken when available.
    Falls back to len(text) // 4 (rough GPT-family average) if tiktoken
    cannot download its BPE file (e.g. in offline/sandboxed environments).
    """
    enc = _get_encoder(encoding or settings.TIKTOKEN_ENCODING)
    if enc is not None:
        return len(enc.encode(text))
    # Fallback: ~4 characters per token is a reasonable approximation
    return max(1, len(text) // 4)


def build_token_metrics(
    raw_text: str,
    optimized_markdown: str,
    encoding: str | None = None,
) -> TokenMetrics:
    """
    Compare token counts between raw extracted text and the optimised Markdown.

    Example output
    ──────────────
    raw_tokens      : 4 812
    optimized_tokens: 3 107
    savings         : 1 705  (-35.4 %)

    This is displayed in the UI as proof of efficiency.
    """
    enc_name = encoding or settings.TIKTOKEN_ENCODING
    raw_count = count_tokens(raw_text, enc_name)
    opt_count = count_tokens(optimized_markdown, enc_name)
    saved = raw_count - opt_count
    pct = round((saved / raw_count * 100) if raw_count > 0 else 0.0, 1)

    logger.debug(
        f"Token metrics | raw={raw_count:,}  optimized={opt_count:,}  "
        f"saved={saved:,} ({pct}%)"
    )

    return TokenMetrics(
        encoding=enc_name,
        raw_tokens=raw_count,
        optimized_tokens=opt_count,
        savings=saved,
        savings_pct=pct,
    )


def format_token_report(metrics: TokenMetrics) -> str:
    """
    Human-readable report injected into the Markdown metadata header.

    Example:
        tokens_raw: 4812 | tokens_optimized: 3107 | saved: 1705 (-35.4%)
    """
    return (
        f"tokens_raw: {metrics.raw_tokens:,} | "
        f"tokens_optimized: {metrics.optimized_tokens:,} | "
        f"saved: {metrics.savings:,} ({metrics.savings_pct}%)"
    )
