/**
 * src/lib/api-client.ts
 * ─────────────────────
 * Typed API client for the ContextCrunch FastAPI backend.
 * All fetch calls live here — components never call fetch directly.
 */

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ── Types (mirror Python schemas) ─────────────────────────────────────────────

export type FileType =
  | "pdf" | "docx" | "xlsx" | "image" | "code" | "text" | "unknown";

export type TaskStatus =
  | "pending" | "processing" | "success" | "failure";

export interface TokenMetrics {
  encoding: string;
  raw_tokens: number;
  optimized_tokens: number;
  savings: number;
  savings_pct: number;
}

export interface ConversionResult {
  task_id?: string;
  filename: string;
  file_type: FileType;
  markdown: string;
  token_metrics: TokenMetrics;
  processing_time_ms: number;
}

export interface UploadResponse {
  task_id: string;
  filename: string;
  file_size_bytes: number;
  message: string;
}

export interface TaskStatusResponse {
  task_id: string;
  status: TaskStatus;
  result?: ConversionResult;
  error?: string;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string
  ) {
    super(`API error ${status}: ${detail}`);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {}
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

// ── API functions ─────────────────────────────────────────────────────────────

/**
 * Convert a small file synchronously (≤ 5 MB).
 * Returns the full ConversionResult immediately.
 */
export async function convertFileSync(
  file: File,
  onProgress?: (pct: number) => void
): Promise<ConversionResult> {
  const formData = new FormData();
  formData.append("file", file);

  onProgress?.(10);

  const res = await fetch(`${BASE_URL}/api/v1/convert`, {
    method: "POST",
    body: formData,
  });

  onProgress?.(90);
  const result = await handleResponse<ConversionResult>(res);
  onProgress?.(100);
  return result;
}

/**
 * Upload a large file for async processing.
 * Returns a task_id to poll with getTaskStatus().
 */
export async function uploadFileAsync(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${BASE_URL}/api/v1/upload`, {
    method: "POST",
    body: formData,
  });

  return handleResponse<UploadResponse>(res);
}

/**
 * Poll a Celery task for its result.
 */
export async function getTaskStatus(
  taskId: string
): Promise<TaskStatusResponse> {
  const res = await fetch(`${BASE_URL}/api/v1/status/${taskId}`);
  return handleResponse<TaskStatusResponse>(res);
}

/**
 * Check API health — used on app load to warn if backend is down.
 */
export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${BASE_URL}/api/health`, { cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  }
}

// ── Polling helper ────────────────────────────────────────────────────────────

/**
 * Poll getTaskStatus() every `intervalMs` until the task is done or fails.
 * Calls `onUpdate` with each status response.
 */
export async function pollUntilDone(
  taskId: string,
  onUpdate: (status: TaskStatusResponse) => void,
  intervalMs = 1500,
  timeoutMs = 120_000
): Promise<ConversionResult> {
  const deadline = Date.now() + timeoutMs;

  return new Promise((resolve, reject) => {
    const tick = async () => {
      if (Date.now() > deadline) {
        reject(new Error("Polling timed out after 2 minutes."));
        return;
      }

      try {
        const status = await getTaskStatus(taskId);
        onUpdate(status);

        if (status.status === "success" && status.result) {
          resolve(status.result);
          return;
        }
        if (status.status === "failure") {
          reject(new Error(status.error ?? "Conversion failed"));
          return;
        }
      } catch (err) {
        reject(err);
        return;
      }

      setTimeout(tick, intervalMs);
    };

    tick();
  });
}
