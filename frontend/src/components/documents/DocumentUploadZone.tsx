import { useRef, useState, type ChangeEvent, type DragEvent } from "react";
import { Loader2, SlidersHorizontal, UploadCloud } from "lucide-react";

import { getFriendlyErrorMessage } from "../../services/apiClient";
import * as documentService from "../../services/documentService";
import type { DocumentIngestResponse } from "../../types/api";
import { getChunkConfigError, getDocumentFileError } from "../../utils/documentValidation";
import { ErrorBanner } from "../common/ErrorBanner";

interface DocumentUploadZoneProps {
  userId: string;
  onUploaded: (result: DocumentIngestResponse) => void;
}

export function DocumentUploadZone({
  userId,
  onUploaded,
}: DocumentUploadZoneProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<number>(0);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [noticeIsError, setNoticeIsError] = useState(false);
  const [showOptions, setShowOptions] = useState(false);
  const [title, setTitle] = useState("");
  const [chunkSize, setChunkSize] = useState("1000");
  const [chunkOverlap, setChunkOverlap] = useState("200");

  const processFile = async (file: File) => {
    setError(null);
    setNotice(null);
    const fileError = getDocumentFileError(file);
    const chunkError = getChunkConfigError(chunkSize, chunkOverlap);
    if (fileError || chunkError) {
      setError(fileError ?? chunkError);
      return;
    }

    setUploading(true);
    setProgress(0);
    const parsedSize = Number(chunkSize);
    const parsedOverlap = Number(chunkOverlap);

    try {
      const result = await documentService.uploadDocument({
        userId,
        file,
        title: title.trim() || undefined,
        chunkSize: parsedSize,
        chunkOverlap: parsedOverlap,
        onProgress: setProgress,
      });
      const { document } = result;
      const searchable =
        document.processing_status === "completed" &&
        typeof document.chunk_count === "number" &&
        document.chunk_count > 0 &&
        document.embedding_count === document.chunk_count;
      const status = document.processing_status ?? "unavailable";
      const metrics =
        typeof document.chunk_count === "number" &&
        typeof document.embedding_count === "number"
          ? `${document.chunk_count} chunks, ${document.embedding_count} embeddings`
          : "processing metrics unavailable";
      setNoticeIsError(!searchable);
      setNotice(
        result.duplicate
          ? searchable
            ? "This document already exists. Existing indexed content has been reused."
            : `This document already exists (status: ${status}); no duplicate processing was started. ${document.processing_error || "Use Retry processing in the library if it has failed."}`
          : searchable
            ? `Upload successful. Ready for search: ${metrics}.`
            : `Upload saved, but it is not searchable (status: ${status}). ${document.processing_error || metrics}`,
      );
      setTitle("");
      onUploaded(result);
    } catch (err) {
      setError(getFriendlyErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    if (uploading) return;
    const file = event.dataTransfer.files?.[0];
    if (file) {
      void processFile(file);
    }
  };

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) {
      void processFile(file);
    }
  };

  return (
    <div className="space-y-3">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!uploading) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`rounded-2xl border-2 border-dashed p-6 text-center transition ${
          dragging
            ? "border-emerald-500 bg-emerald-500/5"
            : "border-zinc-300 bg-zinc-50/70 hover:border-zinc-400 dark:border-zinc-700/80 dark:bg-zinc-900/40 dark:hover:border-zinc-600"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".txt,.pdf,.docx"
          onChange={handleFileChange}
          className="hidden"
          aria-hidden="true"
        />

        <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-zinc-200/70 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300">
          {uploading ? (
            <Loader2 className="h-5 w-5 animate-spin text-emerald-500" />
          ) : (
            <UploadCloud className="h-5 w-5" />
          )}
        </div>

        <h2 className="mt-3 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
          {uploading
            ? progress < 100
              ? `Uploading document (${progress}%)`
              : "Extracting, embedding, and indexing..."
            : "Drop TXT, PDF, or DOCX here"}
        </h2>
        <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
          Supported: TXT, PDF, DOCX (maximum 10 MiB). Files are extracted, chunked, and embedded locally before becoming searchable.
        </p>

        {uploading && (
          <div className="mx-auto mt-4 h-1.5 max-w-xs overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
            <div
              className="h-full bg-emerald-500 transition-[width] duration-150"
              style={{ width: `${progress}%` }}
            />
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
          <button
            type="button"
            disabled={uploading}
            onClick={() => fileInputRef.current?.click()}
            className="rounded-xl bg-zinc-900 px-4 py-2 text-xs font-medium text-white transition hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-200"
          >
            Choose File
          </button>
          <button
            type="button"
            onClick={() => setShowOptions((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-300 px-3 py-2 text-xs font-medium text-zinc-700 transition hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Chunk Options
          </button>
        </div>

        {showOptions && (
          <div className="mx-auto mt-4 grid max-w-lg grid-cols-1 gap-3 border-t border-zinc-200 pt-4 text-left sm:grid-cols-3 dark:border-zinc-800">
            <div>
              <label
                htmlFor="upload-title"
                className="mb-1 block text-[11px] font-medium text-zinc-600 dark:text-zinc-400"
              >
                Title (optional)
              </label>
              <input
                id="upload-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Defaults to filename"
                maxLength={255}
                className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
            <div>
              <label
                htmlFor="upload-chunk-size"
                className="mb-1 block text-[11px] font-medium text-zinc-600 dark:text-zinc-400"
              >
                Chunk size (chars)
              </label>
              <input
                id="upload-chunk-size"
                type="number"
                min={1}
                value={chunkSize}
                onChange={(e) => setChunkSize(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
            <div>
              <label
                htmlFor="upload-chunk-overlap"
                className="mb-1 block text-[11px] font-medium text-zinc-600 dark:text-zinc-400"
              >
                Overlap (chars)
              </label>
              <input
                id="upload-chunk-overlap"
                type="number"
                min={0}
                value={chunkOverlap}
                onChange={(e) => setChunkOverlap(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
          </div>
        )}
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {notice && (
        <p
          role="status"
          className={`rounded-xl px-3 py-2 text-xs ${
            noticeIsError
              ? "bg-amber-50 text-amber-900 dark:bg-amber-950/50 dark:text-amber-200"
              : "bg-emerald-50 text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300"
          }`}
        >
          {notice}
        </p>
      )}
    </div>
  );
}
