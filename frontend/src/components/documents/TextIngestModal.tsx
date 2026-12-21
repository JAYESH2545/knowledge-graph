import { useState, type FormEvent } from "react";
import { Loader2, X } from "lucide-react";

import { getFriendlyErrorMessage } from "../../services/apiClient";
import * as documentService from "../../services/documentService";
import type { DocumentIngestResponse } from "../../types/api";
import { getChunkConfigError } from "../../utils/documentValidation";
import { ErrorBanner } from "../common/ErrorBanner";

interface TextIngestModalProps {
  userId: string;
  open: boolean;
  onClose: () => void;
  onIngested: (result: DocumentIngestResponse) => void;
}

export function TextIngestModal({
  userId,
  open,
  onClose,
  onIngested,
}: TextIngestModalProps) {
  const [title, setTitle] = useState("");
  const [filename, setFilename] = useState("");
  const [text, setText] = useState("");
  const [chunkSize, setChunkSize] = useState("1000");
  const [chunkOverlap, setChunkOverlap] = useState("200");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    const parsedSize = Number(chunkSize);
    const parsedOverlap = Number(chunkOverlap);
    const chunkError = getChunkConfigError(chunkSize, chunkOverlap);
    if (chunkError) {
      setError(chunkError);
      setSubmitting(false);
      return;
    }

    try {
      const result = await documentService.ingestTextDocument({
        user_id: userId,
        text,
        title: title.trim() || null,
        filename: filename.trim() || null,
        chunk_size: parsedSize,
        chunk_overlap: parsedOverlap,
      });
      setTitle("");
      setFilename("");
      setText("");
      onIngested(result);
      onClose();
    } catch (err) {
      setError(getFriendlyErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="text-ingest-title"
        className="w-full max-w-xl rounded-2xl border border-zinc-200 bg-white p-5 shadow-2xl dark:border-zinc-800 dark:bg-zinc-900"
      >
        <div className="flex items-center justify-between border-b border-zinc-200 pb-3 dark:border-zinc-800">
          <h2
            id="text-ingest-title"
            className="text-base font-semibold text-zinc-900 dark:text-zinc-100"
          >
            Ingest Plain Text
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-zinc-500 hover:bg-zinc-100 dark:hover:bg-zinc-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
          {error && (
            <ErrorBanner message={error} onDismiss={() => setError(null)} />
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor="text-doc-title"
                className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                Title <span className="text-zinc-400">(optional)</span>
              </label>
              <input
                id="text-doc-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Architecture Notes"
                maxLength={255}
                className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
            <div>
              <label
                htmlFor="text-doc-filename"
                className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                Source label / filename{" "}
                <span className="text-zinc-400">(optional)</span>
              </label>
              <input
                id="text-doc-filename"
                type="text"
                value={filename}
                onChange={(e) => setFilename(e.target.value)}
                placeholder="notes.txt"
                maxLength={500}
                className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="text-doc-body"
              className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              Text content
            </label>
            <textarea
              id="text-doc-body"
              rows={7}
              required
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste or type raw text to normalize and chunk into passages..."
              className="w-full rounded-xl border border-zinc-300 bg-white p-3 text-sm text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label
                htmlFor="text-chunk-size"
                className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                Chunk size (chars)
              </label>
              <input
                id="text-chunk-size"
                type="number"
                min={1}
                value={chunkSize}
                onChange={(e) => setChunkSize(e.target.value)}
                className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-1.5 text-sm text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
            <div>
              <label
                htmlFor="text-chunk-overlap"
                className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                Chunk overlap (chars)
              </label>
              <input
                id="text-chunk-overlap"
                type="number"
                min={0}
                value={chunkOverlap}
                onChange={(e) => setChunkOverlap(e.target.value)}
                className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-1.5 text-sm text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-zinc-300 px-4 py-2 text-xs font-medium text-zinc-700 hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || !text.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-zinc-900 px-4 py-2 text-xs font-medium text-white hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-200"
            >
              {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Ingest Text
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
