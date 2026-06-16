"use client";

import { useState } from "react";
import { Copy, Check, Code2, Eye } from "lucide-react";
import { cn } from "@/lib/utils";

interface MarkdownOutputProps {
  markdown: string;
  className?: string;
}

type Tab = "raw" | "preview";

export function MarkdownOutput({ markdown, className }: MarkdownOutputProps) {
  const [tab, setTab] = useState<Tab>("raw");
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(markdown);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback for browsers that block clipboard
      const el = document.createElement("textarea");
      el.value = markdown;
      document.body.appendChild(el);
      el.select();
      document.execCommand("copy");
      document.body.removeChild(el);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className={cn("flex flex-col rounded-2xl border border-gray-100 bg-white shadow-sm", className)}>
      {/* Header bar */}
      <div className="flex items-center justify-between border-b border-gray-100 px-4 py-3">
        {/* Tab switcher */}
        <div className="flex gap-1 rounded-lg bg-gray-100 p-1">
          <TabBtn active={tab === "raw"} onClick={() => setTab("raw")} icon={<Code2 className="h-3.5 w-3.5" />} label="Raw Markdown" />
          <TabBtn active={tab === "preview"} onClick={() => setTab("preview")} icon={<Eye className="h-3.5 w-3.5" />} label="Preview" />
        </div>

        {/* Copy button */}
        <button
          onClick={handleCopy}
          className={cn(
            "flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-medium transition-all duration-150",
            copied
              ? "bg-green-50 text-green-700 border border-green-200"
              : "bg-gray-50 text-gray-600 border border-gray-200 hover:bg-gray-100 hover:text-gray-800"
          )}
        >
          {copied ? (
            <><Check className="h-3.5 w-3.5" /> Copied!</>
          ) : (
            <><Copy className="h-3.5 w-3.5" /> Copy All</>
          )}
        </button>
      </div>

      {/* Content area */}
      <div className="relative min-h-[320px] flex-1 overflow-auto">
        {tab === "raw" ? (
          <pre className="scrollbar-thin h-full p-4 font-mono text-[13px] leading-relaxed text-gray-700 whitespace-pre-wrap break-words">
            {markdown}
          </pre>
        ) : (
          <div
            className="scrollbar-thin prose prose-sm prose-gray max-w-none p-6"
            dangerouslySetInnerHTML={{ __html: renderMarkdown(markdown) }}
          />
        )}
      </div>

      {/* Footer: char count */}
      <div className="border-t border-gray-50 px-4 py-2 text-right text-[11px] text-gray-300">
        {markdown.length.toLocaleString()} characters
      </div>
    </div>
  );
}

function TabBtn({
  active,
  onClick,
  icon,
  label,
}: {
  active: boolean;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "flex items-center gap-1.5 rounded-md px-3 py-1 text-xs font-medium transition-all",
        active
          ? "bg-white text-gray-800 shadow-sm"
          : "text-gray-400 hover:text-gray-600"
      )}
    >
      {icon}
      {label}
    </button>
  );
}

/**
 * Minimal client-side Markdown → HTML renderer.
 * Handles headings, bold, italic, code blocks, inline code, lists, hr.
 * No heavy deps — keeps the bundle small.
 */
function renderMarkdown(md: string): string {
  let html = md
    // Escape HTML first
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")

    // Fenced code blocks  ```lang\ncode\n```
    .replace(
      /```(\w*)\n([\s\S]*?)```/g,
      (_m, lang, code) =>
        `<pre class="bg-gray-50 border border-gray-100 rounded-lg p-3 overflow-x-auto my-3"><code class="text-xs font-mono text-gray-700">${code.trimEnd()}</code></pre>`
    )

    // doc_meta block highlight
    .replace(
      /(&lt;doc_meta&gt;[\s\S]*?&lt;\/doc_meta&gt;)/g,
      '<pre class="bg-amber-50 border border-amber-100 rounded-lg p-3 text-xs font-mono text-amber-800 my-3 overflow-x-auto">$1</pre>'
    )

    // Headings
    .replace(/^###### (.+)$/gm, "<h6 class='text-xs font-bold mt-4 mb-1 text-gray-700'>$1</h6>")
    .replace(/^##### (.+)$/gm, "<h5 class='text-sm font-bold mt-4 mb-1 text-gray-700'>$1</h5>")
    .replace(/^#### (.+)$/gm, "<h4 class='text-sm font-bold mt-4 mb-1 text-gray-800'>$1</h4>")
    .replace(/^### (.+)$/gm, "<h3 class='text-base font-semibold mt-4 mb-1 text-gray-800'>$1</h3>")
    .replace(/^## (.+)$/gm, "<h2 class='text-lg font-semibold mt-5 mb-2 text-gray-900'>$1</h2>")
    .replace(/^# (.+)$/gm, "<h1 class='text-xl font-bold mt-6 mb-2 text-gray-900'>$1</h1>")

    // Bold + italic
    .replace(/\*\*\*(.+?)\*\*\*/g, "<strong><em>$1</em></strong>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")

    // Inline code
    .replace(/`([^`]+)`/g, "<code class='bg-gray-100 px-1 py-0.5 rounded text-xs font-mono text-rose-600'>$1</code>")

    // Horizontal rules
    .replace(/^---$/gm, "<hr class='my-4 border-gray-200' />")

    // Unordered lists
    .replace(/^- (.+)$/gm, "<li class='ml-4 list-disc text-gray-700'>$1</li>")

    // Ordered lists
    .replace(/^\d+\. (.+)$/gm, "<li class='ml-4 list-decimal text-gray-700'>$1</li>")

    // Markdown tables (basic)
    .replace(
      /(\|.+\|\n)((?:\|[-:]+)+\|\n)((?:\|.+\|\n?)+)/g,
      (_m, header, _sep, body) => {
        const thCells = header
          .split("|")
          .filter((c: string) => c.trim())
          .map((c: string) => `<th class='px-3 py-1.5 text-left text-xs font-semibold text-gray-600 border-b border-gray-200'>${c.trim()}</th>`)
          .join("");
        const rows = body.trim().split("\n").map((row: string) => {
          const tdCells = row
            .split("|")
            .filter((c: string) => c.trim())
            .map((c: string) => `<td class='px-3 py-1.5 text-xs text-gray-700 border-b border-gray-100'>${c.trim()}</td>`)
            .join("");
          return `<tr>${tdCells}</tr>`;
        }).join("");
        return `<div class='overflow-x-auto my-3'><table class='w-full border-collapse text-sm'><thead><tr>${thCells}</tr></thead><tbody>${rows}</tbody></table></div>`;
      }
    )

    // HTML comment passthrough (<!-- Page N -->)
    .replace(/&lt;!--(.*?)--&gt;/g, "<span class='text-[10px] text-gray-300'><!-- $1 --></span>")

    // Paragraphs — wrap lines with content not already in a block tag
    .replace(/^(?!<[hpliprct]).+/gm, (line) => `<p class='text-sm text-gray-700 my-1.5 leading-relaxed'>${line}</p>`)

    // Double blank lines → spacing
    .replace(/\n\n/g, "\n");

  return html;
}
