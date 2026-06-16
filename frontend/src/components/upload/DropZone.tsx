"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, AlertCircle } from "lucide-react";
import { cn, formatBytes } from "@/lib/utils";

const ACCEPTED_TYPES = {
  "application/pdf": [".pdf"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
  "image/png": [".png"],
  "image/jpeg": [".jpg", ".jpeg"],
  "image/webp": [".webp"],
  "image/tiff": [".tiff", ".tif"],
  "text/plain": [".txt"],
  "text/x-python": [".py"],
  "text/javascript": [".js", ".ts"],
  "application/json": [".json"],
  "text/yaml": [".yaml", ".yml"],
};

const MAX_SIZE_MB = 50;

interface DropZoneProps {
  onFile: (file: File) => void;
  disabled?: boolean;
}

export function DropZone({ onFile, disabled }: DropZoneProps) {
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback(
    (accepted: File[], rejected: any[]) => {
      setError(null);
      if (rejected.length > 0) {
        const r = rejected[0];
        if (r.errors[0]?.code === "file-too-large") {
          setError(`File too large. Maximum size is ${MAX_SIZE_MB} MB.`);
        } else {
          setError(`Unsupported file type: ${r.file.name}`);
        }
        return;
      }
      if (accepted[0]) onFile(accepted[0]);
    },
    [onFile]
  );

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    maxSize: MAX_SIZE_MB * 1024 * 1024,
    multiple: false,
    disabled,
  });

  return (
    <div className="w-full">
      <div
        {...getRootProps()}
        className={cn(
          "relative flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-8 py-14 text-center transition-all duration-200 cursor-pointer select-none",
          isDragActive && !isDragReject && "border-green-400 bg-green-50 scale-[1.01]",
          isDragReject && "border-red-400 bg-red-50",
          !isDragActive && !disabled && "border-gray-200 bg-gray-50 hover:border-gray-300 hover:bg-gray-100",
          disabled && "cursor-not-allowed opacity-50 border-gray-100"
        )}
      >
        <input {...getInputProps()} />

        {/* Icon */}
        <div
          className={cn(
            "mb-4 flex h-14 w-14 items-center justify-center rounded-2xl transition-colors",
            isDragActive && !isDragReject ? "bg-green-100" : "bg-white border border-gray-200"
          )}
        >
          {isDragReject ? (
            <AlertCircle className="h-7 w-7 text-red-500" />
          ) : isDragActive ? (
            <Upload className="h-7 w-7 text-green-600 animate-bounce" />
          ) : (
            <FileText className="h-7 w-7 text-gray-400" />
          )}
        </div>

        {/* Text */}
        {isDragActive && !isDragReject ? (
          <p className="text-base font-semibold text-green-700">Drop to convert</p>
        ) : isDragReject ? (
          <p className="text-base font-semibold text-red-600">File type not supported</p>
        ) : (
          <>
            <p className="text-base font-semibold text-gray-700">
              Drop your file here,{" "}
              <span className="text-green-600 underline underline-offset-2">or browse</span>
            </p>
            <p className="mt-1.5 text-sm text-gray-400">
              PDF · DOCX · XLSX · Images · Code · Text — up to {MAX_SIZE_MB} MB
            </p>
          </>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-red-100 bg-red-50 px-3 py-2 text-sm text-red-600">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}
    </div>
  );
}
