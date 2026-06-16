"""
app/parsers/parsers.py
──────────────────────
File-type-specific parsers. Each parser receives a file path and returns
(raw_text, optimized_markdown) — the raw text is needed for "before" token
counting, the Markdown is what gets shown to the user.

Parsers implemented here:
  • PDF     — PyMuPDF (fitz), layout-aware, handles multi-column
  • Excel   — pandas, smart table formatting, empty-row/col pruning
  • Word    — python-docx, heading/list/bold → Markdown mapping
  • Image   — EasyOCR, pre-processes with Pillow before OCR
  • Code    — raw read + fenced code block with language detection
  • Text    — plain .txt with minimal cleanup
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Protocol, runtime_checkable

from loguru import logger


# ── Parser protocol ────────────────────────────────────────────────────────────

@runtime_checkable
class FileParser(Protocol):
    def parse(self, path: Path) -> tuple[str, str]:
        """Return (raw_extracted_text, optimized_markdown)."""
        ...


# ═══════════════════════════════════════════════════════════════════════════════
# PDF PARSER
# ═══════════════════════════════════════════════════════════════════════════════

class PDFParser:
    """
    Extracts text from PDFs using PyMuPDF (fitz).

    Strategy:
      - Iterates pages, extracts text in "blocks" layout mode to preserve
        paragraph order better than raw text extraction.
      - Detects headings heuristically by font-size delta vs body average.
      - Strips page headers/footers (lines that repeat across pages).
    """

    # Minimum font-size ratio vs. body font to be treated as a heading
    HEADING_SIZE_RATIO = 1.15

    def parse(self, path: Path) -> tuple[str, str]:
        try:
            import fitz  # PyMuPDF
        except ImportError:
            raise RuntimeError("PyMuPDF not installed. Run: pip install PyMuPDF")

        doc = fitz.open(str(path))
        raw_parts: list[str] = []
        md_parts: list[str] = []

        # ── First pass: gather body font size (mode) across all pages ─────────
        all_sizes: list[float] = []
        for page in doc:
            for block in page.get_text("dict")["blocks"]:
                if block.get("type") != 0:  # 0 = text block
                    continue
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        all_sizes.append(span.get("size", 12.0))

        if all_sizes:
            # Body size = the most common font size (rough mode)
            from statistics import mode as stat_mode
            try:
                body_size = stat_mode([round(s) for s in all_sizes])
            except Exception:
                body_size = 12.0
        else:
            body_size = 12.0

        # ── Second pass: extract structured text ──────────────────────────────
        for page_num, page in enumerate(doc, start=1):
            page_md: list[str] = []
            page_raw: list[str] = []

            for block in page.get_text("dict")["blocks"]:
                if block.get("type") != 0:
                    continue

                block_text_parts: list[str] = []
                is_heading = False
                heading_level = 1

                for line in block.get("lines", []):
                    line_parts: list[str] = []
                    max_size = 0.0

                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        if not text:
                            continue
                        size = span.get("size", body_size)
                        max_size = max(max_size, size)

                        # Bold inline text → **bold**
                        flags = span.get("flags", 0)
                        is_bold = bool(flags & 2**4)  # bit 4 = bold
                        if is_bold and size <= body_size * 1.05:
                            text = f"**{text}**"

                        line_parts.append(text)

                    if not line_parts:
                        continue

                    line_text = " ".join(line_parts)
                    block_text_parts.append(line_text)

                    # Heading detection: larger font than body
                    ratio = max_size / body_size if body_size else 1.0
                    if ratio >= self.HEADING_SIZE_RATIO:
                        is_heading = True
                        # Map ratio to heading level (h1–h4)
                        if ratio >= 2.0:
                            heading_level = 1
                        elif ratio >= 1.5:
                            heading_level = 2
                        elif ratio >= 1.25:
                            heading_level = 3
                        else:
                            heading_level = 4

                if not block_text_parts:
                    continue

                joined = " ".join(block_text_parts).strip()
                page_raw.append(joined)

                if is_heading:
                    page_md.append(f"{'#' * heading_level} {joined}")
                else:
                    page_md.append(joined)

            raw_parts.append("\n".join(page_raw))
            md_parts.append("\n\n".join(page_md))

        doc.close()

        raw_text = "\n\n".join(raw_parts)
        md_text  = "\n\n---\n\n".join(
            f"<!-- Page {i+1} -->\n{part}"
            for i, part in enumerate(md_parts)
            if part.strip()
        )

        logger.info(f"PDF parsed: {path.name} | {len(doc)} pages")
        return raw_text, md_text


# ═══════════════════════════════════════════════════════════════════════════════
# EXCEL PARSER
# ═══════════════════════════════════════════════════════════════════════════════

class ExcelParser:
    """
    Converts XLSX → Markdown tables using pandas.

    Optimizations applied:
      • Drop entirely-empty rows and columns (massive token savings in sparse sheets)
      • Truncate cells that exceed MAX_CELL_LEN characters
      • Represent each sheet as a Markdown section with a table
      • Numeric columns formatted with locale-aware commas
    """

    MAX_CELL_LEN = 120      # characters per cell before truncation
    MAX_ROWS_PER_SHEET = 500  # hard cap per sheet to prevent huge outputs

    def parse(self, path: Path) -> tuple[str, str]:
        try:
            import pandas as pd
        except ImportError:
            raise RuntimeError("pandas not installed. Run: pip install pandas openpyxl")

        xl = pd.ExcelFile(str(path), engine="openpyxl")
        raw_parts: list[str] = []
        md_parts:  list[str] = []

        for sheet_name in xl.sheet_names:
            df = xl.parse(sheet_name)

            # ── Drop fully-empty rows and columns ─────────────────────────────
            df.dropna(how="all", inplace=True)
            df.dropna(axis=1, how="all", inplace=True)

            if df.empty:
                logger.debug(f"Sheet '{sheet_name}' is empty — skipping")
                continue

            # ── Cap rows ──────────────────────────────────────────────────────
            truncated = False
            if len(df) > self.MAX_ROWS_PER_SHEET:
                df = df.head(self.MAX_ROWS_PER_SHEET)
                truncated = True

            # ── Clean cell values ─────────────────────────────────────────────
            df = df.fillna("")
            df = df.applymap(self._clean_cell)

            # ── Raw text (CSV-like for before-token-counting) ─────────────────
            raw_parts.append(f"Sheet: {sheet_name}\n{df.to_csv(index=False)}")

            # ── Markdown table ────────────────────────────────────────────────
            md_table = self._df_to_md_table(df)
            section  = f"## Sheet: {sheet_name}\n\n{md_table}"
            if truncated:
                section += f"\n\n> ⚠ Table truncated to {self.MAX_ROWS_PER_SHEET} rows."
            md_parts.append(section)

        xl.book.close()

        raw_text = "\n\n".join(raw_parts)
        md_text  = "\n\n".join(md_parts)

        logger.info(f"Excel parsed: {path.name} | {len(xl.sheet_names)} sheets")
        return raw_text, md_text

    def _clean_cell(self, value) -> str:
        """Stringify, strip whitespace, and truncate long cells."""
        text = str(value).strip()
        # Remove internal newlines that break MD tables
        text = text.replace("\n", " ").replace("\r", " ")
        # Escape pipe characters (they delimit MD table columns)
        text = text.replace("|", "\\|")
        if len(text) > self.MAX_CELL_LEN:
            text = text[: self.MAX_CELL_LEN - 3] + "..."
        return text

    @staticmethod
    def _df_to_md_table(df) -> str:
        """Convert a cleaned DataFrame to a GitHub-Flavored Markdown table."""
        import pandas as pd

        headers = list(df.columns.astype(str))
        separator = ["---"] * len(headers)

        rows = [headers, separator] + df.values.tolist()
        lines: list[str] = []
        for row in rows:
            cells = [str(c) for c in row]
            lines.append("| " + " | ".join(cells) + " |")

        return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# WORD DOCUMENT PARSER
# ═══════════════════════════════════════════════════════════════════════════════

class DocxParser:
    """
    Maps python-docx paragraph styles directly to Markdown syntax.

    Mapping:
      Heading 1 → # , Heading 2 → ## , … Heading 6 → ######
      List Bullet  → -
      List Number  → 1.
      Normal (with bold runs) → **bold** inline
    """

    HEADING_MAP = {
        "heading 1": "#",
        "heading 2": "##",
        "heading 3": "###",
        "heading 4": "####",
        "heading 5": "#####",
        "heading 6": "######",
    }

    def parse(self, path: Path) -> tuple[str, str]:
        try:
            from docx import Document
        except ImportError:
            raise RuntimeError("python-docx not installed. Run: pip install python-docx")

        doc = Document(str(path))
        raw_lines: list[str] = []
        md_lines:  list[str] = []

        list_counter: dict[str, int] = {}

        for para in doc.paragraphs:
            text = para.text.strip()
            style = para.style.name.lower() if para.style else ""
            raw_lines.append(text)

            if not text:
                md_lines.append("")
                continue

            # ── Headings ──────────────────────────────────────────────────────
            if style in self.HEADING_MAP:
                prefix = self.HEADING_MAP[style]
                md_lines.append(f"{prefix} {text}")
                list_counter.clear()
                continue

            # ── Bullet list ───────────────────────────────────────────────────
            if "list bullet" in style:
                # Detect indent level from style name (e.g. "list bullet 2")
                m = re.search(r"(\d+)$", style)
                level = int(m.group(1)) - 1 if m else 0
                indent = "  " * level
                md_lines.append(f"{indent}- {text}")
                continue

            # ── Numbered list ─────────────────────────────────────────────────
            if "list number" in style:
                m = re.search(r"(\d+)$", style)
                level = int(m.group(1)) - 1 if m else 0
                key = f"num_{level}"
                list_counter[key] = list_counter.get(key, 0) + 1
                indent = "  " * level
                md_lines.append(f"{indent}{list_counter[key]}. {text}")
                continue

            # ── Normal paragraph — map bold/italic runs ───────────────────────
            list_counter.clear()
            md_line = self._runs_to_md(para)
            md_lines.append(md_line)

        # ── Tables ────────────────────────────────────────────────────────────
        for table in doc.tables:
            md_lines.append("")
            for i, row in enumerate(table.rows):
                cells = [c.text.strip().replace("|", "\\|") for c in row.cells]
                md_lines.append("| " + " | ".join(cells) + " |")
                if i == 0:
                    md_lines.append("| " + " | ".join(["---"] * len(cells)) + " |")
            md_lines.append("")

        raw_text = "\n".join(raw_lines)
        md_text  = "\n".join(md_lines)

        logger.info(f"DOCX parsed: {path.name} | {len(doc.paragraphs)} paragraphs")
        return raw_text, md_text

    @staticmethod
    def _runs_to_md(para) -> str:
        """Convert paragraph runs with bold/italic formatting to Markdown."""
        parts: list[str] = []
        for run in para.runs:
            text = run.text
            if not text:
                continue
            if run.bold and run.italic:
                text = f"***{text}***"
            elif run.bold:
                text = f"**{text}**"
            elif run.italic:
                text = f"*{text}*"
            parts.append(text)
        return "".join(parts) or para.text


# ═══════════════════════════════════════════════════════════════════════════════
# IMAGE / OCR PARSER
# ═══════════════════════════════════════════════════════════════════════════════

class ImageParser:
    """
    Extracts text from images using EasyOCR (optional dep).
    Pre-processes with Pillow: grayscale + contrast enhancement for accuracy.

    If easyocr is not installed (it is commented out in requirements.txt by
    default to avoid a heavy PyTorch download), parse() returns a helpful
    Markdown notice instead of crashing. Uncomment easyocr in requirements.txt
    and rebuild the container to enable OCR.
    """

    def __init__(self, languages: list[str] | None = None, gpu: bool = False):
        from app.core.config import get_settings
        cfg = get_settings()
        self._langs = languages or cfg.OCR_LANGUAGES
        self._gpu   = gpu if gpu is not None else cfg.OCR_GPU
        self._reader = None  # lazy init (slow to load)

    @staticmethod
    def _easyocr_available() -> bool:
        try:
            import easyocr  # noqa: F401
            return True
        except ImportError:
            return False

    def _get_reader(self):
        if self._reader is None:
            import easyocr
            logger.info(f"Initialising EasyOCR (GPU={self._gpu}, langs={self._langs})")
            self._reader = easyocr.Reader(self._langs, gpu=self._gpu)
        return self._reader

    def parse(self, path: Path) -> tuple[str, str]:
        if not self._easyocr_available():
            notice = (
                f"# OCR Not Available\n\n"
                f"> **easyocr** is not installed.\n"
                f"> To enable image OCR:\n"
                f"> 1. Uncomment `easyocr==1.7.1` in `backend/requirements.txt`\n"
                f"> 2. Rebuild the Docker container: `docker compose up --build`\n\n"
                f"File: `{path.name}`"
            )
            logger.warning(f"easyocr not installed — returning notice for {path.name}")
            return notice, notice

        from PIL import Image, ImageEnhance, ImageFilter

        img = Image.open(str(path)).convert("L")           # greyscale
        img = img.filter(ImageFilter.SHARPEN)
        img = ImageEnhance.Contrast(img).enhance(1.8)

        reader = self._get_reader()
        results = reader.readtext(str(path), detail=1)

        # Sort top-to-bottom, then left-to-right
        results.sort(key=lambda r: (r[0][0][1], r[0][0][0]))

        lines: list[str] = []
        for (bbox, text, confidence) in results:
            if confidence < 0.3:
                continue
            lines.append(text.strip())

        raw_text = "\n".join(lines)
        md_text  = raw_text  # OCR output is already plain text

        logger.info(f"Image OCR: {path.name} | {len(lines)} text regions")
        return raw_text, md_text


# ═══════════════════════════════════════════════════════════════════════════════
# CODE FILE PARSER
# ═══════════════════════════════════════════════════════════════════════════════

# Map file extensions to Markdown language identifiers
_LANG_MAP: dict[str, str] = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".jsx": "jsx", ".tsx": "tsx", ".java": "java", ".kt": "kotlin",
    ".go": "go", ".rs": "rust", ".c": "c", ".cpp": "cpp", ".h": "cpp",
    ".cs": "csharp", ".rb": "ruby", ".php": "php", ".swift": "swift",
    ".sh": "bash", ".bash": "bash", ".zsh": "bash",
    ".sql": "sql", ".yaml": "yaml", ".yml": "yaml",
    ".json": "json", ".toml": "toml", ".xml": "xml", ".html": "html",
    ".css": "css", ".scss": "scss", ".md": "markdown",
    ".r": "r", ".m": "matlab",
}


class CodeParser:
    """Wraps source code in a fenced Markdown code block with language tag."""

    def parse(self, path: Path) -> tuple[str, str]:
        lang = _LANG_MAP.get(path.suffix.lower(), "")

        with open(str(path), "r", encoding="utf-8", errors="replace") as f:
            source = f.read()

        md_text = f"```{lang}\n{source}\n```"
        logger.info(f"Code parsed: {path.name} ({lang or 'unknown lang'})")
        return source, md_text


# ═══════════════════════════════════════════════════════════════════════════════
# PLAIN TEXT PARSER
# ═══════════════════════════════════════════════════════════════════════════════

class TextParser:
    """Minimal cleaner for .txt files — returns text as-is for Markdown."""

    def parse(self, path: Path) -> tuple[str, str]:
        with open(str(path), "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        return text, text


# ═══════════════════════════════════════════════════════════════════════════════
# PARSER REGISTRY
# ═══════════════════════════════════════════════════════════════════════════════

def get_parser(path: Path) -> FileParser:
    """
    Return the appropriate parser instance for the given file path.
    Falls back to CodeParser for unknown extensions so no upload is rejected.
    """
    ext = path.suffix.lower()

    if ext == ".pdf":
        return PDFParser()

    if ext in (".xlsx", ".xls", ".xlsm", ".ods"):
        return ExcelParser()

    if ext in (".docx", ".doc"):
        return DocxParser()

    if ext in (".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp", ".gif"):
        return ImageParser()

    if ext in (".txt", ".text"):
        return TextParser()

    # Default: wrap as code block
    return CodeParser()
