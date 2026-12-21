import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Loader2 } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { ErrorBanner } from "../components/common/ErrorBanner";
import { PassageCard } from "../components/documents/PassageCard";
import { useApp } from "../contexts/AppContext";
import { getFriendlyErrorMessage } from "../services/apiClient";
import * as documentService from "../services/documentService";
import type { DocumentProcessingStatus } from "../types/api";
import type { DocumentRead, PassageRead } from "../types/api";

const PROCESSING_STATUSES = new Set<DocumentProcessingStatus>([
  "uploaded",
  "extracting",
  "chunking",
  "embedding",
  "indexing",
]);

export function DocumentDetailPage() {
  const { documentId } = useParams();
  const { user } = useApp();
  const [document, setDocument] = useState<DocumentRead | null>(null);
  const [passages, setPassages] = useState<PassageRead[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const loadSequence = useRef(0);

  const loadDocument = useCallback(async () => {
    const requestSequence = ++loadSequence.current;
    if (!user || !documentId) return;
    setLoading(true);
    setError(null);
    try {
      const [documentResult, passagesResult] = await Promise.all([
        documentService.getDocument(user.id, documentId),
        documentService.listDocumentPassages(user.id, documentId, {
          limit: 500,
          offset: 0,
        }),
      ]);
      if (requestSequence === loadSequence.current) {
        setDocument(documentResult);
        setPassages(passagesResult.items);
        setTotal(passagesResult.total);
      }
    } catch (loadError) {
      if (requestSequence === loadSequence.current) {
        setError(getFriendlyErrorMessage(loadError));
      }
    } finally {
      if (requestSequence === loadSequence.current) {
        setLoading(false);
      }
    }
  }, [documentId, user]);

  useEffect(() => {
    void loadDocument();
  }, [loadDocument]);

  useEffect(() => {
    if (
      !user ||
      !documentId ||
      !document?.processing_status ||
      !PROCESSING_STATUSES.has(document.processing_status)
    ) {
      return;
    }

    let cancelled = false;
    let timeoutId: number;
    const refreshStatus = async () => {
      try {
        const updated = await documentService.getDocumentStatus(user.id, documentId);
        if (cancelled) return;
        if (
          updated.processing_status &&
          !PROCESSING_STATUSES.has(updated.processing_status)
        ) {
          const passagesResult = await documentService.listDocumentPassages(
            user.id,
            documentId,
            { limit: 500, offset: 0 },
          );
          if (cancelled) return;
          setPassages(passagesResult.items);
          setTotal(passagesResult.total);
        }
        setDocument(updated);
        if (
          updated.processing_status &&
          PROCESSING_STATUSES.has(updated.processing_status)
        ) {
          timeoutId = window.setTimeout(() => void refreshStatus(), 1000);
        }
      } catch (statusError) {
        if (!cancelled) setError(getFriendlyErrorMessage(statusError));
      }
    };

    timeoutId = window.setTimeout(() => void refreshStatus(), 1000);
    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [document?.processing_status, documentId, user]);

  return (
    <section className="h-full overflow-y-auto bg-zinc-50 px-4 py-6 sm:px-8 dark:bg-zinc-900">
      <div className="mx-auto max-w-4xl">
        <Link
          to="/documents"
          className="mb-5 inline-flex items-center gap-2 text-sm text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
        >
          <ArrowLeft className="h-4 w-4" />
          Document library
        </Link>
        {error ? (
          <ErrorBanner message={error} onRetry={() => void loadDocument()} />
        ) : loading ? (
          <div className="flex items-center gap-2 py-12 text-sm text-zinc-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            Loading document passages...
          </div>
        ) : document ? (
          <>
            <header className="mb-6">
              <p className="text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
                {document.source_type} · {total} chunks · {document.processing_status ?? "status unavailable"}
              </p>
              <h1 className="mt-1 text-xl font-semibold text-zinc-900 dark:text-zinc-100">
                {document.title || document.filename || "Untitled document"}
              </h1>
              {document.filename && (
                <p className="mt-1 text-sm text-zinc-500">{document.filename}</p>
              )}
              <p className="mt-2 text-xs text-zinc-500">
                {document.processing_status === "completed" &&
                typeof document.chunk_count === "number" &&
                document.chunk_count > 0 &&
                document.embedding_count === document.chunk_count
                  ? `Searchable · ${document.embedding_count}/${document.chunk_count} embeddings · ${document.extracted_characters ?? 0} extracted characters`
                  : `Not verified searchable · ${document.embedding_count ?? 0}/${document.chunk_count ?? total} embeddings`}
              </p>
              {document.processing_error && (
                <p className="mt-2 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-800 dark:bg-red-950/50 dark:text-red-300">
                  {document.processing_error}
                </p>
              )}
              {!document.processing_status && (
                <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:bg-amber-950/50 dark:text-amber-300">
                  The API did not return processing status. Restart the backend from this worktree to verify searchability.
                </p>
              )}
            </header>
            {passages.length ? (
              <div className="space-y-3">
                {passages.map((passage) => (
                  <PassageCard key={passage.id} passage={passage} />
                ))}
              </div>
            ) : (
              <p className="rounded-xl border border-zinc-200 bg-white p-4 text-sm text-zinc-500 dark:border-zinc-800 dark:bg-zinc-900">
                No passages are available for this document.
              </p>
            )}
          </>
        ) : null}
      </div>
    </section>
  );
}
