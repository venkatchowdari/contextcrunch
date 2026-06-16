"use client";

import { useState, useCallback } from "react";
import { Zap, Github, AlertCircle } from "lucide-react";
import { DropZone } from "@/components/upload/DropZone";
import { ProgressBar } from "@/components/upload/ProgressBar";
import { ResultCard } from "@/components/output/ResultCard";
import {
  convertFileSync,
  uploadFileAsync,
  pollUntilDone,
  type ConversionResult,
  type TaskStatus,
} from "@/lib/api-client";
import { formatBytes } from "@/lib/utils";

// Files larger than this go through the async Celery queue
const SYNC_THRESHOLD_BYTES = 5 * 1024 * 1024;

type AppState =
  | { phase: "idle" }
  | { phase: "uploading"; file: File; progress: number }
  | { phase: "polling"; file: File; taskId: string; status: TaskStatus }
  | { phase: "done"; result: ConversionResult }
  | { phase: "error"; message: string };

export default function Home() {
  const [state, setState] = useState<AppState>({ phase: "idle" });

  const handleFile = useCallback(async (file: File) => {
    setState({ phase: "uploading", file, progress: 0 });

    try {
      if (file.size <= SYNC_THRESHOLD_BYTES) {
        // ── Synchronous path ─────────────────────────────────────────────────
        const result = await convertFileSync(file, (pct) =>
          setState((s) =>
            s.phase === "uploading" ? { ...s, progress: pct } : s
          )
        );
        setState({ phase: "done", result });
      } else {
        // ── Async path (Celery queue) ─────────────────────────────────────────
        setState((s) =>
          s.phase === "uploading" ? { ...s, progress: 30 } : s
        );
        const { task_id } = await uploadFileAsync(file);

        setState({ phase: "polling", file, taskId: task_id, status: "pending" });

        const result = await pollUntilDone(
          task_id,
          (statusRes) =>
            setState((s) =>
              s.phase === "polling"
                ? { ...s, status: statusRes.status }
                : s
            )
        );
        setState({ phase: "done", result });
      }
    } catch (err: any) {
      setState({
        phase: "error",
        message: err?.message ?? "An unexpected error occurred.",
      });
    }
  }, []);

  const reset = () => setState({ phase: "idle" });

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-50 to-white">
      {/* ── Nav ──────────────────────────────────────────────────────────── */}
      <header className="border-b border-gray-100 bg-white/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-green-500 to-emerald-600 shadow-sm">
              <Zap className="h-4 w-4 text-white" />
            </div>
            <span className="text-base font-bold text-gray-900 tracking-tight">
              ContextCrunch
            </span>
          </div>
          <a
            href="https://github.com/venkatchowdari/contextcrunch"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1.5 rounded-lg border border-gray-200 px-3 py-1.5 text-sm text-gray-500 transition hover:border-gray-300 hover:text-gray-700"
          >
            <Github className="h-4 w-4" />
            GitHub
          </a>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-10 space-y-10">
        {/* ── Hero ─────────────────────────────────────────────────────── */}
        {state.phase === "idle" && (
          <section className="text-center space-y-4 animate-fade-in">
            <div className="inline-flex items-center gap-2 rounded-full border border-green-100 bg-green-50 px-4 py-1.5 text-xs font-semibold text-green-700">
              <Zap className="h-3.5 w-3.5" /> Open-source · Self-hosted
            </div>
            <h1 className="text-4xl font-extrabold tracking-tight text-gray-900 sm:text-5xl">
              Your files.{" "}
              <span className="savings-text">Token-optimised.</span>
            </h1>
            <p className="mx-auto max-w-xl text-lg text-gray-500">
              Convert PDFs, Word docs, spreadsheets, images, and code into
              context-dense Markdown — slashing LLM token usage before you
              paste into ChatGPT, Claude, or Gemini.
            </p>

            {/* Feature pills */}
            <div className="flex flex-wrap justify-center gap-2 pt-1">
              {[
                "📄 PDF", "📝 DOCX", "📊 XLSX",
                "🖼 Images (OCR)", "💻 Code", "🔤 Plain Text",
              ].map((f) => (
                <span
                  key={f}
                  className="rounded-full border border-gray-200 bg-white px-3 py-1 text-xs text-gray-500 shadow-sm"
                >
                  {f}
                </span>
              ))}
            </div>
          </section>
        )}

        {/* ── Upload zone ──────────────────────────────────────────────── */}
        {(state.phase === "idle" || state.phase === "uploading") && (
          <section className="animate-fade-in">
            <DropZone
              onFile={handleFile}
              disabled={state.phase === "uploading"}
            />

            {state.phase === "uploading" && (
              <div className="mt-4 space-y-2">
                <div className="flex items-center justify-between text-xs text-gray-400">
                  <span className="truncate font-medium text-gray-600">
                    {state.file.name}
                  </span>
                  <span>{formatBytes(state.file.size)}</span>
                </div>
                <ProgressBar
                  value={state.progress}
                  label={
                    state.progress < 50
                      ? "Uploading…"
                      : "Parsing & optimising…"
                  }
                />
              </div>
            )}
          </section>
        )}

        {/* ── Polling state ─────────────────────────────────────────────── */}
        {state.phase === "polling" && (
          <section className="animate-fade-in rounded-2xl border border-gray-100 bg-white p-8 text-center shadow-sm space-y-4">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-green-50">
              <Zap className="h-7 w-7 text-green-500 animate-pulse-slow" />
            </div>
            <div>
              <p className="font-semibold text-gray-800">Processing in background</p>
              <p className="text-sm text-gray-400 mt-1 truncate">{state.file.name}</p>
            </div>
            <StatusPill status={state.status} />
            <p className="text-xs text-gray-300">Task ID: {state.taskId}</p>
          </section>
        )}

        {/* ── Error ────────────────────────────────────────────────────── */}
        {state.phase === "error" && (
          <section className="animate-fade-in">
            <div className="rounded-2xl border border-red-100 bg-red-50 p-6 text-center space-y-3">
              <AlertCircle className="mx-auto h-10 w-10 text-red-400" />
              <p className="font-semibold text-red-700">Conversion failed</p>
              <p className="text-sm text-red-500">{state.message}</p>
              <button
                onClick={reset}
                className="mt-2 rounded-lg bg-red-100 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-200 transition"
              >
                Try again
              </button>
            </div>
          </section>
        )}

        {/* ── Result ───────────────────────────────────────────────────── */}
        {state.phase === "done" && (
          <ResultCard result={state.result} onReset={reset} />
        )}

        {/* ── How it works (shown only on idle) ─────────────────────────── */}
        {state.phase === "idle" && (
          <section className="animate-fade-in">
            <h2 className="mb-5 text-center text-sm font-semibold uppercase tracking-widest text-gray-400">
              How it works
            </h2>
            <div className="grid gap-4 sm:grid-cols-3">
              {[
                {
                  step: "01",
                  title: "Upload any file",
                  desc: "Drop a PDF, Word doc, spreadsheet, image, or code file. Up to 50 MB.",
                },
                {
                  step: "02",
                  title: "Pipeline runs",
                  desc: "Parser extracts text, the optimizer strips bloat, tiktoken measures savings.",
                },
                {
                  step: "03",
                  title: "Copy & paste",
                  desc: "Get context-dense Markdown with a metadata header. Paste into any AI chat.",
                },
              ].map(({ step, title, desc }) => (
                <div
                  key={step}
                  className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm"
                >
                  <span className="text-xs font-bold text-green-500 tracking-widest">
                    {step}
                  </span>
                  <p className="mt-1 font-semibold text-gray-800">{title}</p>
                  <p className="mt-1 text-sm text-gray-400">{desc}</p>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>

      {/* ── Footer ──────────────────────────────────────────────────────── */}
      <footer className="border-t border-gray-100 py-6 text-center text-xs text-gray-300">
        ContextCrunch · Open-source · Self-hosted · No data leaves your machine
      </footer>
    </div>
  );
}

function StatusPill({ status }: { status: TaskStatus }) {
  const config: Record<TaskStatus, { label: string; color: string }> = {
    pending:    { label: "Queued",     color: "bg-amber-50 text-amber-600 border-amber-100" },
    processing: { label: "Processing", color: "bg-blue-50 text-blue-600 border-blue-100" },
    success:    { label: "Complete",   color: "bg-green-50 text-green-700 border-green-100" },
    failure:    { label: "Failed",     color: "bg-red-50 text-red-600 border-red-100" },
  };
  const { label, color } = config[status];
  return (
    <span className={`inline-flex items-center rounded-full border px-3 py-1 text-xs font-medium ${color}`}>
      {label}
    </span>
  );
}
