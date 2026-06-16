"use client";

import { cn, formatNumber } from "@/lib/utils";
import type { TokenMetrics } from "@/lib/api-client";

interface TokenSavingsBadgeProps {
  metrics: TokenMetrics;
  className?: string;
}

export function TokenSavingsBadge({ metrics, className }: TokenSavingsBadgeProps) {
  const { raw_tokens, optimized_tokens, savings, savings_pct } = metrics;

  return (
    <div className={cn("rounded-xl border border-gray-100 bg-gray-50 p-4", className)}>
      <p className="mb-3 text-xs font-semibold uppercase tracking-widest text-gray-400">
        Token Analysis
      </p>

      <div className="grid grid-cols-3 gap-3 mb-4">
        <Stat label="Before" value={formatNumber(raw_tokens)} muted />
        <Stat label="After" value={formatNumber(optimized_tokens)} />
        <Stat
          label="Saved"
          value={`${formatNumber(savings)}`}
          sub={`${savings_pct}%`}
          highlight
        />
      </div>

      {/* Progress bar */}
      <div className="relative h-2 rounded-full bg-gray-200 overflow-hidden">
        <div
          className="h-full rounded-full bg-gradient-to-r from-green-500 to-emerald-400 transition-all duration-700"
          style={{ width: `${Math.max(savings_pct, 2)}%` }}
        />
      </div>
      <div className="mt-1.5 flex justify-between text-[11px] text-gray-400">
        <span>0%</span>
        <span className="font-medium text-green-600">{savings_pct}% reduction</span>
        <span>100%</span>
      </div>

      <p className="mt-3 text-[11px] text-gray-400">
        Encoding: <code className="font-mono">{metrics.encoding}</code>
      </p>
    </div>
  );
}

function Stat({
  label,
  value,
  sub,
  muted,
  highlight,
}: {
  label: string;
  value: string;
  sub?: string;
  muted?: boolean;
  highlight?: boolean;
}) {
  return (
    <div className="text-center">
      <p className="text-[11px] text-gray-400 mb-0.5">{label}</p>
      <p
        className={cn(
          "text-lg font-bold leading-none",
          muted && "text-gray-400 line-through",
          highlight && "savings-text",
          !muted && !highlight && "text-gray-800"
        )}
      >
        {value}
      </p>
      {sub && (
        <p className="mt-0.5 text-[11px] font-semibold text-green-600">{sub}</p>
      )}
    </div>
  );
}
