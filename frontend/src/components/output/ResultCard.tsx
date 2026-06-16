"use client";

import { Download, Clock, FileText } from "lucide-react";
import type { ConversionResult } from "@/lib/api-client";
import { TokenSavingsBadge } from "@/components/ui/TokenSavingsBadge";
import { FileTypeBadge } from "@/components/ui/FileTypeBadge";
import { MarkdownOutput } from "./MarkdownOutput";

interface ResultCardProps {
  result: ConversionResult;
  onReset: () => void;
}

export function ResultCard({ result, onReset }: ResultCardProps) {
  const { filename, file_type, markdown, token_metrics, processing_time_ms } = result;

  const handleDownload = () => {
    const blob = new Blob([markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename.replace(/\.[^.]+$/, "") + ".md";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="animate-slide-up space-y-5">
      {/* ── Top meta bar ───────────────────────────────────────────────── */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-100 bg-white px-5 py-4 shadow-sm">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gray-50 border border-gray-100">
            <FileText className="h-4 w-4 text-gray-400" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-gray-800">{filename}</p>
            <div className="mt-0.5 flex items-center gap-2">
              <FileTypeBadge type={file_type} />
              <span className="flex items-center gap-1 text-[11px] text-gray-400">
                <Clock className="h-3 w-3" />
                {processing_time_ms < 1000
                  ? `${processing_time_ms.toFixed(0)} ms`
                  : `${(processing_time_ms / 1000).toFixed(1)} s`}
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={handleDownload}
            className="flex items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-sm font-medium text-gray-600 transition hover:border-gray-300 hover:bg-gray-50"
          >
            <Download className="h-4 w-4" />
            Download .md
          </button>
          <button
            onClick={onReset}
            className="rounded-lg bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-500 transition hover:bg-gray-200 hover:text-gray-700"
          >
            New file
          </button>
        </div>
      </div>

      {/* ── Main two-column layout ─────────────────────────────────────── */}
      <div className="grid gap-5 lg:grid-cols-[1fr_280px]">
        {/* Markdown output */}
        <MarkdownOutput markdown={markdown} className="min-h-[500px]" />

        {/* Sidebar: token stats */}
        <div className="space-y-4">
          <TokenSavingsBadge metrics={token_metrics} />

          {/* Tips */}
          <div className="rounded-xl border border-gray-100 bg-gray-50 p-4 text-xs text-gray-500 space-y-2">
            <p className="font-semibold text-gray-600 uppercase tracking-widest text-[10px] mb-2">Tips</p>
            <p>📋 Click <strong>Copy All</strong> and paste directly into ChatGPT, Claude, or Gemini.</p>
            <p>🔍 The <code className="bg-white px-1 rounded font-mono">&lt;doc_meta&gt;</code> header gives the LLM instant context about your file.</p>
            <p>📉 Fewer tokens = lower cost and faster responses on pay-per-token APIs.</p>
          </div>
        </div>
      </div>
    </div>
  );
}
