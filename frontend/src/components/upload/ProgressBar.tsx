"use client";

import { cn } from "@/lib/utils";
import { Loader2 } from "lucide-react";

interface ProgressBarProps {
  /** 0–100 */
  value: number;
  label?: string;
  className?: string;
}

export function ProgressBar({ value, label, className }: ProgressBarProps) {
  const clamped = Math.min(100, Math.max(0, value));

  return (
    <div className={cn("w-full space-y-2", className)}>
      {/* Label row */}
      <div className="flex items-center justify-between text-sm">
        <span className="flex items-center gap-2 font-medium text-gray-600">
          <Loader2 className="h-3.5 w-3.5 animate-spin text-green-500" />
          {label ?? "Processing…"}
        </span>
        <span className="tabular-nums text-gray-400">{clamped}%</span>
      </div>

      {/* Track */}
      <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
        <div
          className="h-full rounded-full bg-gradient-to-r from-green-500 to-emerald-400 transition-all duration-300 ease-out"
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}

/** Indeterminate spinner for when we don't have a % yet */
export function Spinner({ label = "Processing…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 text-sm text-gray-500">
      <Loader2 className="h-4 w-4 animate-spin text-green-500" />
      <span>{label}</span>
    </div>
  );
}
