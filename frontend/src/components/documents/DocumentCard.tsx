import { ChevronRight, File, FileText } from "lucide-react";
import { Link } from "react-router-dom";

import type { DocumentRead } from "../../types/api";
import { formatBytes, formatTimestamp } from "../../utils/format";

interface DocumentCardProps {
  document: DocumentRead;
}

export function DocumentCard({ document }: DocumentCardProps) {
  const displayName =
    document.title?.trim() || document.filename?.trim() || "Untitled text";
  const passageCount =
    typeof document.source_metadata?.passage_count === "number"
      ? document.source_metadata.passage_count
      : null;
  const pageCount =
    typeof document.source_metadata?.page_count === "number"
      ? document.source_metadata.page_count
      : null;

  return (
    <Link
      to={`/documents/${document.id}`}
      className="group flex items-center justify-between gap-4 rounded-2xl border border-zinc-200 bg-white p-4 transition hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900/60 dark:hover:border-zinc-700 dark:hover:bg-zinc-800/60"
    >
      <div className="flex min-w-0 items-start gap-3">
        <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-100 text-zinc-600 group-hover:text-emerald-500 dark:bg-zinc-800 dark:text-zinc-400">
          {document.source_type === "pdf" ? (
            <File className="h-4.5 w-4.5" />
          ) : (
            <FileText className="h-4.5 w-4.5" />
          )}
        </div>

        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="truncate text-sm font-semibold text-zinc-900 dark:text-zinc-100">
              {displayName}
            </h3>
            <span className="rounded-md border border-zinc-200 bg-zinc-100 px-1.5 py-0.5 text-[10px] font-semibold tracking-wide text-zinc-600 uppercase dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-300">
              {document.source_type}
            </span>
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-zinc-500 dark:text-zinc-400">
            {document.filename && (
              <span className="truncate max-w-[220px]">{document.filename}</span>
            )}
            <span>{formatBytes(document.file_size_bytes)}</span>
            {pageCount !== null && <span>{pageCount} pages</span>}
            {passageCount !== null && <span>{passageCount} passages</span>}
            <span>{formatTimestamp(document.created_at)}</span>
          </div>
        </div>
      </div>

      <ChevronRight className="h-4 w-4 shrink-0 text-zinc-400 transition group-hover:translate-x-0.5 group-hover:text-zinc-700 dark:group-hover:text-zinc-200" />
    </Link>
  );
}
