import { ChevronRight, File, FileText, Loader2, RotateCcw } from "lucide-react";
import { Link } from "react-router-dom";

import type { DocumentProcessingStatus, DocumentRead } from "../../types/api";
import { formatBytes, formatTimestamp } from "../../utils/format";

interface DocumentCardProps {
  document: DocumentRead;
  onRetry?: (documentId: string) => void;
  retrying?: boolean;
}

export function DocumentCard({ document, onRetry, retrying = false }: DocumentCardProps) {
  const displayName =
    document.title?.trim() || document.filename?.trim() || "Untitled text";
  const status = document.processing_status ?? null;
  const passageCount =
    typeof document.source_metadata?.passage_count === "number"
      ? document.source_metadata.passage_count
      : null;
  const pageCount =
    typeof document.source_metadata?.page_count === "number"
      ? document.source_metadata.page_count
      : null;
  const chunkCount = document.chunk_count ?? passageCount;
  const embeddingCount = document.embedding_count;
  const searchable = document.searchable;
  const processing =
    status !== null && status !== "completed" && status !== "failed";
  const statusLabels: Record<DocumentProcessingStatus, string> = {
    uploaded: "Uploaded",
    extracting: "Extracting text",
    chunking: "Creating chunks",
    embedding: "Generating embeddings",
    indexing: "Indexing",
    completed: searchable
      ? "Ready for search"
      : document.embedding_model
        ? "Re-embedding required"
        : "Completion unverified",
    failed: "Failed",
  };
  const statusClass =
    searchable
      ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
      : status === "failed"
        ? "bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300"
        : "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300";

  return (
    <article className="rounded-2xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900/60">
      <Link to={`/documents/${document.id}`} className="group flex items-center justify-between gap-4">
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
                <span className="max-w-[220px] truncate">{document.filename}</span>
              )}
              <span>{formatBytes(document.file_size_bytes)}</span>
              {pageCount !== null && <span>{pageCount} pages</span>}
              {chunkCount !== null && <span>{chunkCount} chunks</span>}
              <span>{formatTimestamp(document.created_at)}</span>
            </div>
          </div>
        </div>
        <ChevronRight className="h-4 w-4 shrink-0 text-zinc-400 transition group-hover:translate-x-0.5 group-hover:text-zinc-700 dark:group-hover:text-zinc-200" />
      </Link>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-zinc-100 pt-3 dark:border-zinc-800">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className={`inline-flex items-center gap-1 rounded-full px-2 py-1 font-medium ${statusClass}`}>
            {processing && <Loader2 className="h-3 w-3 animate-spin" />}
            {status ? statusLabels[status] : "Status unavailable"}
          </span>
          <span className="text-zinc-500">
            {typeof chunkCount === "number" &&
            typeof embeddingCount === "number" &&
            typeof document.extracted_characters === "number"
              ? `${embeddingCount}/${chunkCount} embeddings · ${document.extracted_characters} extracted chars`
              : "Processing metrics unavailable"}
          </span>
          <span className="text-zinc-500">
            {searchable ? "Searchable" : "Not verified searchable"}
          </span>
        </div>
        {(status === "failed" || (status === "completed" && !searchable)) && onRetry && (
          <button
            type="button"
            disabled={retrying}
            onClick={() => onRetry(document.id)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-300 px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-100 disabled:opacity-50 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
          >
            {retrying ? <Loader2 className="h-3 w-3 animate-spin" /> : <RotateCcw className="h-3 w-3" />}
            {status === "completed" ? "Re-embed locally" : "Retry processing"}
          </button>
        )}
      </div>
      {document.processing_error && (
        <p className="mt-2 break-words text-xs text-red-700 dark:text-red-300">
          {document.processing_error}
        </p>
      )}
      {status === "completed" && !searchable && (
        <p className="mt-2 text-xs text-amber-800 dark:text-amber-300">
          This document is not searchable with the configured local embedding model. Reprocess it to create compatible embeddings.
        </p>
      )}
      {status === null && (
        <p className="mt-2 break-words text-xs text-amber-800 dark:text-amber-300">
          The API did not return processing status. Restart the backend from this worktree to verify searchability.
        </p>
      )}
      {passageCount !== null && passageCount !== document.chunk_count && (
        <p className="mt-1 text-xs text-zinc-500">{passageCount} stored passages</p>
      )}
    </article>
  );
}
