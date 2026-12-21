import { useCallback, useEffect, useRef, useState } from "react";
import { FileText, Loader2, Plus } from "lucide-react";

import { DocumentCard } from "../components/documents/DocumentCard";
import { DocumentUploadZone } from "../components/documents/DocumentUploadZone";
import { TextIngestModal } from "../components/documents/TextIngestModal";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { useApp } from "../contexts/AppContext";
import { getFriendlyErrorMessage } from "../services/apiClient";
import * as documentService from "../services/documentService";
import type { DocumentRead } from "../types/api";

const PAGE_SIZE = 50;
const PROCESSING_STATUSES = new Set([
  "uploaded",
  "extracting",
  "chunking",
  "embedding",
  "indexing",
]);

export function DocumentsPage() {
  const { user, refreshDocumentsCount } = useApp();
  const [documents, setDocuments] = useState<DocumentRead[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [textModalOpen, setTextModalOpen] = useState(false);
  const [retryingId, setRetryingId] = useState<string | null>(null);
  const loadSequence = useRef(0);
  const activeUserId = useRef(user?.id);
  activeUserId.current = user?.id;

  const loadDocuments = useCallback(async () => {
    const requestSequence = ++loadSequence.current;
    if (!user) return;
    setLoading(true);
    setError(null);
    try {
      const result = await documentService.listDocuments(user.id, {
        limit: PAGE_SIZE,
        offset,
      });
      if (requestSequence === loadSequence.current) {
        setDocuments(result.items);
        setTotal(result.total);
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
  }, [offset, user]);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  useEffect(() => {
    if (
      !user ||
      !documents.some((document) =>
        PROCESSING_STATUSES.has(document.processing_status ?? ""),
      )
    ) {
      return;
    }

    let cancelled = false;
    let timeoutId: number;
    const refreshStatus = async () => {
      try {
        const result = await documentService.listDocuments(user.id, {
          limit: PAGE_SIZE,
          offset,
        });
        if (cancelled) return;
        if (activeUserId.current !== user.id) return;
        setDocuments(result.items);
        setTotal(result.total);
        if (
          result.items.some((document) =>
            PROCESSING_STATUSES.has(document.processing_status ?? ""),
          )
        ) {
          timeoutId = window.setTimeout(() => void refreshStatus(), 1000);
        }
      } catch (refreshError) {
        if (!cancelled) setError(getFriendlyErrorMessage(refreshError));
      }
    };

    timeoutId = window.setTimeout(() => void refreshStatus(), 1000);
    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [documents, offset, user]);

  const handleIngested = async (_result: { document: DocumentRead }) => {
    setOffset(0);
    if (!user) return;
    const requestSequence = ++loadSequence.current;
    const requestUserId = user.id;
    try {
      const refreshed = await documentService.listDocuments(requestUserId, {
        limit: PAGE_SIZE,
        offset: 0,
      });
      if (
        requestSequence !== loadSequence.current ||
        activeUserId.current !== requestUserId
      ) {
        return;
      }
      setDocuments(refreshed.items);
      setTotal(refreshed.total);
      await refreshDocumentsCount();
    } catch (refreshError) {
      if (
        requestSequence === loadSequence.current &&
        activeUserId.current === requestUserId
      ) {
        setError(getFriendlyErrorMessage(refreshError));
      }
    }
  };

  const handleRetry = async (documentId: string) => {
    if (!user || retryingId) return;
    const requestUserId = user.id;
    setRetryingId(documentId);
    try {
      const updated = await documentService.retryDocumentProcessing(requestUserId, documentId);
      if (activeUserId.current !== requestUserId) return;
      setDocuments((current) =>
        current.map((document) => (document.id === documentId ? updated : document)),
      );
    } catch (retryError) {
      if (activeUserId.current === requestUserId) {
        setError(getFriendlyErrorMessage(retryError));
      }
    } finally {
      setRetryingId(null);
    }
  };

  return (
    <section className="h-full overflow-y-auto bg-zinc-50 px-4 py-6 sm:px-8 dark:bg-zinc-900">
      <div className="mx-auto max-w-4xl">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">
              Document library
            </h1>
            <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
              Ingest files or text and inspect the passages stored for your development profile.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setTextModalOpen(true)}
            className="inline-flex items-center gap-2 rounded-xl border border-zinc-300 bg-white px-3 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-100 dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-200 dark:hover:bg-zinc-700"
          >
            <Plus className="h-4 w-4" />
            Add text
          </button>
        </div>

        {user && (
          <div className="mt-6">
            <DocumentUploadZone userId={user.id} onUploaded={handleIngested} />
          </div>
        )}

        <div className="mt-8">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
              Documents
            </h2>
            <span className="text-xs text-zinc-500">{total} total</span>
          </div>
          {error ? (
            <ErrorBanner message={error} onRetry={() => void loadDocuments()} />
          ) : loading ? (
            <div className="flex items-center gap-2 py-10 text-sm text-zinc-500">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading documents...
            </div>
          ) : documents.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-zinc-300 px-5 py-12 text-center dark:border-zinc-700">
              <FileText className="mx-auto h-7 w-7 text-zinc-400" />
              <p className="mt-3 text-sm font-medium text-zinc-700 dark:text-zinc-300">
                Your library is empty
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                Upload a TXT, PDF, or DOCX file, or add plain text.
              </p>
            </div>
          ) : (
            <div className="space-y-2">
              {documents.map((document) => (
              <DocumentCard
                key={document.id}
                document={document}
                onRetry={handleRetry}
                retrying={retryingId === document.id}
              />
              ))}
            </div>
          )}
          {total > PAGE_SIZE && (
            <div className="mt-4 flex items-center justify-between text-xs text-zinc-500">
              <span>
                Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={offset === 0}
                  onClick={() => setOffset((current) => Math.max(0, current - PAGE_SIZE))}
                  className="rounded-lg border border-zinc-300 px-3 py-1.5 disabled:opacity-40 dark:border-zinc-700"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={offset + PAGE_SIZE >= total}
                  onClick={() => setOffset((current) => current + PAGE_SIZE)}
                  className="rounded-lg border border-zinc-300 px-3 py-1.5 disabled:opacity-40 dark:border-zinc-700"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {user && (
        <TextIngestModal
          userId={user.id}
          open={textModalOpen}
          onClose={() => setTextModalOpen(false)}
          onIngested={(result) => void handleIngested(result)}
        />
      )}
    </section>
  );
}
