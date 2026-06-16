# ⚡ ContextCrunch

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://docs.docker.com/compose/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Contributor Covenant](https://img.shields.io/badge/Contributor%20Covenant-2.1-4baaaa.svg)](CODE_OF_CONDUCT.md)

> **Self-hosted, open-source file → token-optimised Markdown converter.**
> Upload any document. Get back context-dense Markdown that slashes LLM
> token usage before you paste into ChatGPT, Claude, or Gemini.

---

## 📌 Table of Contents

- [What is ContextCrunch?](#-what-is-contextcrunch)
- [The Problem It Solves](#-the-problem-it-solves)
- [Live Demo](#-live-demo)
- [Features](#-features)
- [How It Works](#-how-it-works)
- [System Architecture](#-system-architecture)
- [Project Structure](#-project-structure)
- [Tech Stack](#-tech-stack)
- [Quick Start — Docker](#-quick-start--docker-recommended)
- [Quick Start — Manual](#-quick-start--manual-local)
- [API Reference](#-api-reference)
- [Configuration](#-configuration)
- [Token Savings — How We Measure](#-token-savings--how-we-measure)
- [Supported File Types](#-supported-file-types)
- [Screenshots](#-screenshots)
- [Running Tests](#-running-tests)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🧠 What is ContextCrunch?

ContextCrunch is a **self-hosted web application** that converts files of various
formats into highly optimised, context-dense Markdown — specifically engineered
for use with Large Language Models (LLMs).

When you paste a raw PDF export or copy-paste from Word into ChatGPT, you waste
hundreds of tokens on redundant whitespace, repeated headers, layout artefacts,
and unstructured text that the LLM has to decode before it can reason about your
actual content. ContextCrunch eliminates all of that automatically.

Built with a **FastAPI** backend, **Next.js 14** frontend, and an optional
**Celery + Redis** async task queue for large files. Runs entirely on your
machine — zero data leaves your environment.

---

## 🔥 The Problem It Solves

### Without ContextCrunch

```
User pastes raw PDF text into ChatGPT →

"                                          "
"   ANNUAL REPORT 2024                    "
"                                          "
"                                          "
"   Executive Summary                      "
"                                          "
"   Our  company  has  performed          "
"   exceptionally  well  in  fiscal       "
"   year  2024.  Revenue  has             "
...
```

**Result:** 4,812 tokens. LLM wastes attention on whitespace and layout noise.

### With ContextCrunch

```markdown
<doc_meta>
  file: annual_report_2024.pdf
  type: pdf
  tokens_raw: 4,812 | tokens_optimized: 3,107 | saved: 1,705 (35.4%)
  sections: 6 | tables: 2
</doc_meta>

## Executive Summary

Our company performed exceptionally well in fiscal year 2024. Revenue increased substantially.

## Key Metrics

| Metric | Value |
|---|---|
| Total Revenue | $4,200,000 |
| Net Profit | $840,000 |
...
```

**Result:** 3,107 tokens. **35.4% fewer tokens.** LLM reads structure instantly.

---

## 🎬 Live Demo

> Self-hosted only — no public demo instance to protect user privacy.
> Run it locally in under 2 minutes with Docker: [Quick Start](#-quick-start--docker-recommended)

---

## ✨ Features

### File Parsing

| Format | Parser | What It Does |
|---|---|---|
| **PDF** | PyMuPDF (fitz) | Layout-aware extraction; detects headings by font-size ratio; preserves bold inline text |
| **Word (.docx)** | python-docx | Maps Heading 1–6 styles → `#` to `######`; bold/italic runs → `**text**`/`*text*`; bullet and numbered lists → Markdown lists |
| **Excel (.xlsx)** | pandas + openpyxl | Converts each sheet to a Markdown table; prunes empty rows/columns; truncates oversized cells; caps at 500 rows/sheet |
| **Images (OCR)** | EasyOCR + Pillow | Greyscale + contrast pre-processing before OCR; sorts text regions top-to-bottom; filters low-confidence results |
| **Code files** | Built-in | Wraps in fenced code blocks with auto-detected language tag (40+ extensions) |
| **Plain text** | Built-in | Minimal cleanup pass |

### Markdown Optimisation Pipeline

Every parser output passes through a 7-step cleaning pipeline before delivery:

1. **Remove zero-width characters** — BOM, zero-width spaces, soft hyphens
2. **Strip trailing whitespace** — every line cleaned
3. **Prune blank table rows** — empty `| | |` rows removed from Excel output
4. **Collapse blank lines** — 3+ consecutive blank lines → 1
5. **Fix heading spacing** — blank line enforced before every `#` heading
6. **Deduplicate horizontal rules** — repeated `---` separators collapsed
7. **Trim document edges** — leading/trailing whitespace removed

### Metadata Header

Every output starts with a compact XML block:

```xml
<doc_meta>
  file: report.pdf
  type: pdf
  processed: 2026-06-08T01:05:52Z
  tokens_raw: 4,812 | tokens_optimized: 3,107 | saved: 1,705 (35.4%)
  sections: 6 | tables: 2
</doc_meta>
```

This gives the LLM immediate document context without wasting attention on
layout heuristics — it knows the file name, type, structure, and token budget
before reading a single line of content.

### Token Counting

Uses **tiktoken** with `cl100k_base` encoding (the same encoding used by
GPT-4, Claude, and Gemini family models). Every conversion shows:
- Raw token count (before optimisation)
- Optimised token count (after)
- Tokens saved
- Percentage reduction

### Async Queue

Files over 5 MB are automatically routed through the **Celery + Redis** async
queue. The API returns a `task_id` immediately and the frontend polls
`GET /api/v1/status/{task_id}` every 1.5 seconds until the result is ready.

### UI

- Drag-and-drop file upload with MIME type validation
- Live progress bar during conversion
- Raw Markdown / rendered Preview tab switcher
- One-click **Copy All** button (pastes directly into any AI chat)
- **Download .md** button
- Before/after token savings bar chart
- File type badge, processing time, character count

---

## ⚙️ How It Works

### Synchronous flow (files ≤ 5 MB)

```
Browser
  │
  └─ POST /api/v1/convert (multipart form)
          │
          ▼
    FastAPI saves file to /tmp/contextcrunch/uploads/
          │
          ▼
    get_parser(path) → correct parser for file type
          │
          ▼
    parser.parse(path) → (raw_text, raw_markdown)
          │
          ▼
    md_optimizer.optimize(raw_markdown) → optimized_markdown
          │
          ▼
    build_token_metrics(raw_text, optimized_markdown)
          │
          ▼
    inject_metadata_header(optimized_markdown, metrics, ...)
          │
          ▼
    File deleted from disk
          │
          ▼
    JSON response → ConversionResult
          │
          ▼
    Next.js renders result + token savings badge
```

### Asynchronous flow (files > 5 MB)

```
Browser
  │
  └─ POST /api/v1/upload (multipart form)
          │
          ▼
    FastAPI saves file → enqueues Celery task → returns {task_id}
          │
          ▼
    Celery worker picks up task from Redis queue
          │
          ▼
    Same parse → optimize → count → header pipeline
          │
          ▼
    Result stored in Redis (TTL: 1 hour)
          │
  Browser polls GET /api/v1/status/{task_id} every 1.5s
          │
          ▼
    Status: pending → processing → success (result included)
```

---

## 🏗 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Browser (Next.js 14)                      │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────────────┐  │
│  │  DropZone  │  │ MarkdownOut  │  │  TokenSavingsBadge  │  │
│  │  Progress  │  │ put (tabs)   │  │  FileTypeBadge      │  │
│  └─────┬──────┘  └──────┬───────┘  └─────────────────────┘  │
└────────┼────────────────┼────────────────────────────────────┘
         │ POST /api/v1/  │ GET /api/v1/
         │ convert|upload │ status/{id}
┌────────▼────────────────▼────────────────────────────────────┐
│              FastAPI  (port 8000)                            │
│  ┌──────────────┐  ┌─────────────┐  ┌────────────────────┐  │
│  │ /convert     │  │ /upload     │  │ /health  /health/  │  │
│  │ (sync ≤5MB)  │  │ (async)     │  │           ready    │  │
│  └──────┬───────┘  └──────┬──────┘  └────────────────────┘  │
│         │                 │                                   │
│  ┌──────▼─────────────────▼──────────────────────────────┐   │
│  │              conversion_service.py                     │   │
│  │   parse() → optimize() → count_tokens() → metadata()  │   │
│  └──────┬────────────────────────────────────────────────┘   │
│         │                                                      │
│  ┌──────▼──────────────────────────────────────────────────┐  │
│  │                    parsers.py                            │  │
│  │  PDFParser │ DocxParser │ ExcelParser │ ImageParser │    │  │
│  │  CodeParser │ TextParser │ get_parser() registry         │  │
│  └─────────────────────────────────────────────────────────┘  │
└──────────────────────────┬───────────────────────────────────┘
                           │ .delay(file_path)
┌──────────────────────────▼───────────────────────────────────┐
│           Celery Worker + Redis (ports 6379 / 5555)          │
│   convert_file_task → same pipeline → result in Redis TTL 1h │
└──────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
contextcrunch/
│
├── backend/                          # Python / FastAPI
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py                   # FastAPI entry point, CORS, lifespan
│       │
│       ├── core/
│       │   ├── config.py             # pydantic-settings singleton (get_settings)
│       │   └── schemas.py            # Pydantic models: ConversionResult, TokenMetrics, ...
│       │
│       ├── api/
│       │   └── routes/
│       │       ├── convert.py        # POST /convert (sync) + POST /upload (async)
│       │       ├── status.py         # GET  /status/{task_id}
│       │       └── health.py         # GET  /health  + /health/ready
│       │
│       ├── parsers/
│       │   └── parsers.py            # PDFParser, DocxParser, ExcelParser,
│       │                             # ImageParser, CodeParser, TextParser,
│       │                             # get_parser() registry
│       │
│       ├── services/
│       │   ├── conversion_service.py # Orchestrator: parse→optimize→count→header
│       │   └── celery_worker.py      # Celery app + convert_file_task
│       │
│       ├── utils/
│       │   ├── md_optimizer.py       # 7-step Markdown cleanup + metadata injection
│       │   └── token_counter.py      # tiktoken before/after + graceful fallback
│       │
│       └── tests/
│           └── test_token_savings.py # pytest suite
│
├── frontend/                         # TypeScript / Next.js 14
│   ├── Dockerfile
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── src/
│       ├── app/
│       │   ├── layout.tsx            # Root layout + font
│       │   ├── globals.css           # Tailwind + custom utilities
│       │   ├── page.tsx              # Main UI (state machine)
│       │   └── api/
│       │       ├── convert/route.ts  # Next.js proxy → FastAPI /convert
│       │       ├── upload/route.ts   # Next.js proxy → FastAPI /upload
│       │       └── status/
│       │           └── [taskId]/
│       │               └── route.ts  # Next.js proxy → FastAPI /status
│       │
│       ├── components/
│       │   ├── upload/
│       │   │   ├── DropZone.tsx      # Drag-and-drop with MIME + size validation
│       │   │   └── ProgressBar.tsx   # Animated progress + indeterminate spinner
│       │   ├── output/
│       │   │   ├── MarkdownOutput.tsx # Raw/Preview tabs + Copy button
│       │   │   └── ResultCard.tsx     # Result wrapper with download + reset
│       │   └── ui/
│       │       ├── TokenSavingsBadge.tsx # Before/after token bar chart
│       │       └── FileTypeBadge.tsx     # Coloured file-type pill
│       │
│       └── lib/
│           ├── api-client.ts         # Typed fetch: convertFileSync, uploadFileAsync, pollUntilDone
│           └── utils.ts              # cn(), formatBytes(), formatNumber()
│
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   └── feature_request.md
│   └── PULL_REQUEST_TEMPLATE/
│       └── pull_request_template.md
│
├── docker-compose.yml                # All 5 services wired together
├── .gitignore
├── LICENSE                           # MIT
├── README.md
├── CONTRIBUTING.md
└── CODE_OF_CONDUCT.md
```

---

## 🛠 Tech Stack

### Backend

| Technology | Version | Purpose |
|---|---|---|
| **Python** | 3.11+ | Core runtime |
| **FastAPI** | 0.111 | Async web framework, OpenAPI docs |
| **Uvicorn** | 0.30 | ASGI server with hot-reload |
| **Celery** | 5.4 | Distributed async task queue |
| **Redis** | 7 | Celery broker + result backend |
| **PyMuPDF (fitz)** | 1.24 | PDF parsing with layout awareness |
| **python-docx** | 1.1 | Word document parsing |
| **pandas** | 2.2 | Excel parsing + table generation |
| **openpyxl** | 3.1 | pandas Excel backend |
| **EasyOCR** | 1.7 | Image OCR (optional) |
| **Pillow** | 10.4 | Image pre-processing for OCR |
| **tiktoken** | 0.7 | Token counting (cl100k_base) |
| **pydantic-settings** | 2.3 | Environment-based configuration |
| **loguru** | 0.7 | Structured logging |
| **Flower** | 2.0 | Celery task monitoring UI |

### Frontend

| Technology | Version | Purpose |
|---|---|---|
| **Next.js** | 14.2 | React framework, App Router |
| **React** | 18.3 | UI library |
| **TypeScript** | 5.5 | Type safety |
| **Tailwind CSS** | 3.4 | Utility-first styling |
| **Radix UI** | — | Accessible headless components |
| **react-dropzone** | 14.2 | Drag-and-drop file upload |
| **lucide-react** | 0.395 | Icon set |

### Infrastructure

| Technology | Purpose |
|---|---|
| **Docker Compose** | Orchestrates all 5 services locally |
| **Redis 7** | Message broker + result storage |
| **Flower** | Real-time Celery task monitoring |

---

## 🚀 Quick Start — Docker (Recommended)

The fastest way to run everything. Requires Docker Desktop.

```bash
# 1. Clone the repository
git clone https://github.com/venkatchowdari/contextcrunch.git
cd contextcrunch

# 2. Start all services
docker compose up --build
```

Wait for all containers to report healthy (about 60–90 seconds on first build).

```
✔ Container contextcrunch-redis     Healthy
✔ Container contextcrunch-api       Started
✔ Container contextcrunch-worker    Started
✔ Container contextcrunch-flower    Started
✔ Container contextcrunch-frontend  Started
```

Open your browser:

| Service | URL |
|---|---|
| **App** | http://localhost:3000 |
| **API Swagger Docs** | http://localhost:8000/api/docs |
| **API Redoc** | http://localhost:8000/api/redoc |
| **Celery Monitor (Flower)** | http://localhost:5555 |

To stop all containers:

```bash
docker compose down
```

To stop and remove volumes (full reset):

```bash
docker compose down -v
```

---

## 💻 Quick Start — Manual (Local)

For faster development iteration, especially on backend-only changes.

### Prerequisites

- Python 3.11+
- Node.js 20+
- Redis (for async queue — optional)

### 1. Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate       # Windows Git Bash: source .venv/Scripts/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Defaults work out of the box — no changes needed for local dev

# Start the API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API is live at **http://localhost:8000**
Interactive docs at **http://localhost:8000/api/docs**

### 2. Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend is live at **http://localhost:3000**

### 3. (Optional) Async Queue

For large file support, open two more terminals:

```bash
# Terminal 3: Redis
redis-server

# Terminal 4: Celery worker
cd backend
source .venv/bin/activate
celery -A app.services.celery_worker worker --loglevel=info

# Terminal 5 (optional): Flower monitoring
celery -A app.services.celery_worker flower --port=5555
```

---

## 📡 API Reference

Full interactive docs available at **http://localhost:8000/api/docs**

### Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Liveness probe — returns `{"status": "ok"}` |
| `GET` | `/api/health/ready` | Readiness probe — checks Redis connection |
| `POST` | `/api/v1/convert` | Synchronous convert (≤5 MB, immediate result) |
| `POST` | `/api/v1/upload` | Async upload (any size, returns task_id) |
| `GET` | `/api/v1/status/{task_id}` | Poll Celery task result |

### POST /api/v1/convert

Converts a file synchronously. Best for files under 5 MB.

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/convert \
  -F "file=@report.pdf"
```

**Response:**
```json
{
  "filename": "report.pdf",
  "file_type": "pdf",
  "markdown": "<doc_meta>\n  file: report.pdf\n  ...\n</doc_meta>\n\n## Executive Summary\n\n...",
  "token_metrics": {
    "encoding": "cl100k_base",
    "raw_tokens": 4812,
    "optimized_tokens": 3107,
    "savings": 1705,
    "savings_pct": 35.4
  },
  "processing_time_ms": 843.2
}
```

### POST /api/v1/upload

Uploads a large file for async processing via Celery.

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@large_document.pdf"
```

**Response (202 Accepted):**
```json
{
  "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "filename": "large_document.pdf",
  "file_size_bytes": 15728640,
  "message": "File accepted. Poll /api/v1/status/{task_id} for result."
}
```

### GET /api/v1/status/{task_id}

Poll for async task result.

**Response (while processing):**
```json
{
  "task_id": "a1b2c3d4-...",
  "status": "processing",
  "result": null,
  "error": null
}
```

**Response (complete):**
```json
{
  "task_id": "a1b2c3d4-...",
  "status": "success",
  "result": { ... ConversionResult ... },
  "error": null
}
```

**Task status values:** `pending` → `processing` → `success` | `failure`

---

## ⚙️ Configuration

All configuration is managed via environment variables in `backend/.env`.
Copy `backend/.env.example` to `backend/.env` to get started.

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `ContextCrunch` | Application name |
| `DEBUG` | `false` | Enable FastAPI debug mode and auto-reload |
| `MAX_UPLOAD_SIZE_MB` | `50` | Maximum file upload size in megabytes |
| `UPLOAD_DIR` | `/tmp/contextcrunch/uploads` | Temporary upload directory |
| `OUTPUT_DIR` | `/tmp/contextcrunch/outputs` | Temporary output directory |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Celery broker URL |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/1` | Celery result backend URL |
| `TIKTOKEN_ENCODING` | `cl100k_base` | Token encoding (covers GPT-4, Claude, Gemini) |
| `OCR_LANGUAGES` | `["en"]` | EasyOCR language codes |
| `OCR_GPU` | `false` | Set `true` if CUDA is available for faster OCR |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `ALLOWED_ORIGINS` | `["http://localhost:3000"]` | CORS allowed origins |

### Enabling OCR (Optional)

EasyOCR is disabled by default because it requires PyTorch (~800 MB). To enable:

```txt
# backend/requirements.txt — uncomment this line:
easyocr==1.7.1
```

Then rebuild:
```bash
docker compose up --build
```

---

## 📊 Token Savings — How We Measure

Token savings are calculated using **tiktoken** with the `cl100k_base` encoding,
which is the same tokeniser used by GPT-4, GPT-4o, and is compatible with
Claude and Gemini models.

**Before:** Token count of the raw extracted text (what you'd get from a naive
copy-paste of the file content, with all whitespace and layout noise intact).

**After:** Token count of the final optimised Markdown output, including the
`<doc_meta>` header.

**Typical savings by file type:**

| File Type | Typical Savings | Why |
|---|---|---|
| PDFs with heavy layout | 25–45% | Page headers/footers, column spacing, repeated logos removed |
| Word documents | 15–30% | Style names, formatting artefacts, revision marks stripped |
| Excel spreadsheets | 30–60% | Empty rows/columns, cell padding, redundant separators removed |
| Scanned images (OCR) | 10–20% | Low-confidence OCR noise filtered |
| Code files | 5–10% | Mostly preserved as-is; gains come from fenced block structure |

---

## 📂 Supported File Types

| Category | Extensions |
|---|---|
| **Documents** | `.pdf`, `.docx`, `.doc` |
| **Spreadsheets** | `.xlsx`, `.xls`, `.xlsm`, `.ods` |
| **Images (OCR)** | `.png`, `.jpg`, `.jpeg`, `.tiff`, `.tif`, `.bmp`, `.webp`, `.gif` |
| **Web** | `.html`, `.css` |
| **Data** | `.json`, `.yaml`, `.yml`, `.toml`, `.xml` |
| **Code** | `.py`, `.js`, `.ts`, `.jsx`, `.tsx`, `.java`, `.kt`, `.go`, `.rs`, `.c`, `.cpp`, `.cs`, `.rb`, `.php`, `.swift`, `.sh`, `.sql`, `.r`, `.m` |
| **Text** | `.txt`, `.md` |

Files with unrecognised extensions are treated as plain code and wrapped in a
fenced Markdown block.

---

## 🖼 Screenshots

### Upload Screen
Drop any supported file or click to browse. Shows file type support and size limit.

### Processing
Live progress bar with stage labels ("Uploading…" → "Parsing & optimising…").

### Result — Raw Markdown Tab
Full optimised Markdown with the `<doc_meta>` header, displayed in a monospace
editor with a one-click Copy All button.

### Result — Preview Tab
Rendered Markdown with proper heading hierarchy, tables, code blocks with
syntax highlighting, and inline formatting.

### Token Savings Badge
Side panel shows raw vs. optimised token counts with a gradient progress bar
and percentage reduction.

---

## 🧪 Running Tests

```bash
cd backend
source .venv/bin/activate

# Install test dependencies
pip install pytest

# Run the full suite
pytest tests/ -v
```

### What the tests cover

| Test Class | What It Validates |
|---|---|
| `TestMdOptimizer` | Blank line collapse, trailing whitespace removal, content preservation |
| `TestTokenCounter` | Non-zero token counts, metrics structure, savings are positive |
| `TestTokenSavings` | Core assertion: optimised Markdown uses fewer tokens than raw |
| `TestMetadataInjection` | `<doc_meta>` header at position 0, filename included, token line present |
| `TestParsers` | Registry dispatch for all 6 types, code block fencing, text roundtrip |

### Expected output

```
tests/test_token_savings.py::TestMdOptimizer::test_collapse_blank_lines        PASSED
tests/test_token_savings.py::TestMdOptimizer::test_strip_trailing_whitespace   PASSED
tests/test_token_savings.py::TestMdOptimizer::test_content_preserved           PASSED
tests/test_token_savings.py::TestTokenCounter::test_count_tokens_nonzero       PASSED
tests/test_token_savings.py::TestTokenCounter::test_token_metrics_structure    PASSED
tests/test_token_savings.py::TestTokenCounter::test_optimization_saves_tokens  PASSED
tests/test_token_savings.py::TestTokenCounter::test_savings_percentage_...     PASSED
tests/test_token_savings.py::TestMetadataInjection::test_header_injected       PASSED
tests/test_token_savings.py::TestParsers::test_code_parser_returns_fenced_...  PASSED
tests/test_token_savings.py::TestParsers::test_text_parser_roundtrip           PASSED
tests/test_token_savings.py::TestParsers::test_get_parser_dispatch             PASSED

11 passed in 0.84s
```

---

## 🗺 Roadmap

### v0.2 — Planned

- [ ] **PowerPoint (.pptx)** parser using `python-pptx`
- [ ] **URL ingestion** — paste a URL, scrape and convert the page
- [ ] **Batch upload** — convert multiple files in one request, get a zip of `.md` files
- [ ] **Conversion history** — recent conversions stored in browser localStorage
- [ ] **Dark mode** for the frontend

### v0.3 — Planned

- [ ] **Surya OCR** integration — higher accuracy than EasyOCR, especially for multi-language
- [ ] **Marker PDF** integration — GPU-accelerated, best-in-class PDF → Markdown
- [ ] **Table of contents extraction** from DOCX and PDF bookmarks
- [ ] **GitHub Actions CI** — automated test + lint on every PR

### Future

- [ ] One-click deploy to Railway / Render / Fly.io
- [ ] REST API authentication (API keys)
- [ ] Webhook callback for async completions (no polling needed)
- [ ] CLI tool — `contextcrunch convert report.pdf`

---

## 🤝 Contributing

Contributions of all kinds are welcome — bug fixes, new parsers, documentation
improvements, UI enhancements, or test coverage.

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for the full guide including:
- Development setup
- Branch and commit message conventions
- How to add a new file parser (step-by-step)
- Code style (black, ruff, ESLint)
- Pull request process

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md) Code of
Conduct. By participating you agree to uphold its standards.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE)
file for full details.

```
MIT License — Copyright (c) 2026 Venkat Chowdary Maridi

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software...
```

---

## 👤 Author

**Venkat Chowdary Maridi**

- GitHub: [@venkatchowdari](https://github.com/venkatchowdari)
- LinkedIn: [venkat-chowdary-maridi](https://linkedin.com/in/venkat-chowdary-maridi-6b763a26a)
- Portfolio: [venkatchowdari.github.io/portfolio](https://venkatchowdari.github.io/portfolio)

---

## ⭐ Support

If ContextCrunch saves you tokens (and money), consider giving it a ⭐ on
GitHub — it helps others discover the project.

Found a bug? [Open an issue](https://github.com/venkatchowdari/contextcrunch/issues/new?template=bug_report.md).
Have an idea? [Request a feature](https://github.com/venkatchowdari/contextcrunch/issues/new?template=feature_request.md).

---

*No data leaves your machine. No accounts. No telemetry. Just clean Markdown.*
