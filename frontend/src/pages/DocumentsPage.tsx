import { useCallback, useEffect, useState } from "react";
import { FilePlus2, Loader2 } from "lucide-react";

import { ErrorBanner } from "../components/common/ErrorBanner";
import { DocumentCard } from "../components/documents/DocumentCard";
import { DocumentUploadZone } from "../components/documents/DocumentUploadZone";
import { TextIngestModal } from "../components/documents/TextIngestModal";
import { useApp } from "../contexts/AppContext";
import { getFriendlyErrorMessage } from "../services/apiClient";
import * as documentService from "../services/documentService";
import type { DocumentIngestResponse, DocumentRead } from "../types/api";

export function DocumentsPage() {
  const { user, refreshDocumentsCount } = useApp();
  const [documents, setDocuments] = useState<DocumentRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [textModalOpen, setTextModalOpen] = useState(false);

  const loadDocuments = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    setError(null);
    try {
      const result = await documentService.listDocuments(user.id, { limit: 200, offset: 0 });
      setDocuments(result.items);
    } catch (err) {
      setError(getFriendlyErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  const handleIngested = (result: DocumentIngestResponse) => {
    setDocuments((current) => [result.document, ...current.filter((item) => item.id !== result.document.id)]);
    void refreshDocumentsCount();
  };

  return (
    <div className="h-full overflow-y-auto bg-white dark:bg-zinc-900">
      <div className="mx-auto w-full max-w-5xl px-4 py-6 sm:px-6 sm:py-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-100">Document library</h1>
            <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">Upload files or ingest text into traceable PostgreSQL passages.</p>
          </div>
          <button type="button" onClick={() => setTextModalOpen(true)} className="inline-flex items-center gap-2 rounded-xl border border-zinc-300 px-3.5 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-200 dark:hover:bg-zinc-800">
            <FilePlus2 className="h-4 w-4" /> Ingest text
          </button>
        </div>

        <div className="mt-6"><DocumentUploadZone userId={user!.id} onUploaded={handleIngested} /></div>
        {error && <div className="mt-5"><ErrorBanner message={error} onRetry={() => void loadDocuments()} onDismiss={() => setError(null)} /></div>}

        <section className="mt-8">
          <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">Your documents</h2>
          {loading ? (
            <div className="flex items-center gap-2 py-8 text-sm text-zinc-500"><Loader2 className="h-4 w-4 animate-spin" /> Loading documents...</div>
          ) : documents.length === 0 ? (
            <p className="py-8 text-sm text-zinc-500">No documents yet. Upload a file or ingest text to begin.</p>
          ) : (
            <div className="mt-3 space-y-2.5">{documents.map((document) => <DocumentCard key={document.id} document={document} />)}</div>
          )}
        </section>
      </div>
      <TextIngestModal userId={user!.id} open={textModalOpen} onClose={() => setTextModalOpen(false)} onIngested={handleIngested} />
    </div>
  );
}
