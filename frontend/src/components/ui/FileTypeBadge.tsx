import { cn } from "@/lib/utils";
import type { FileType } from "@/lib/api-client";

const TYPE_CONFIG: Record<
  FileType,
  { label: string; color: string }
> = {
  pdf:     { label: "PDF",     color: "bg-red-50 text-red-700 border-red-100" },
  docx:    { label: "Word",    color: "bg-blue-50 text-blue-700 border-blue-100" },
  xlsx:    { label: "Excel",   color: "bg-green-50 text-green-700 border-green-100" },
  image:   { label: "Image",   color: "bg-purple-50 text-purple-700 border-purple-100" },
  code:    { label: "Code",    color: "bg-amber-50 text-amber-700 border-amber-100" },
  text:    { label: "Text",    color: "bg-gray-50 text-gray-700 border-gray-100" },
  unknown: { label: "Unknown", color: "bg-gray-50 text-gray-500 border-gray-100" },
};

export function FileTypeBadge({
  type,
  className,
}: {
  type: FileType;
  className?: string;
}) {
  const { label, color } = TYPE_CONFIG[type] ?? TYPE_CONFIG.unknown;
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium",
        color,
        className
      )}
    >
      {label}
    </span>
  );
}
