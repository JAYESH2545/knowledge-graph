import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Loader2 } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { ErrorBanner } from "../components/common/ErrorBanner";
import { PassageCard } from "../components/documents/PassageCard";
import { useApp } from "../contexts/AppContext";
import { getFriendlyErrorMessage } from "../services/apiClient";
import * as documentService from "../services/documentService";
import type { DocumentRead, PassageRead } from "../types/api";

export function DocumentDetailPage() {
  const { documentId } = useParams<{ documentId: string }>();
  const { user } = useApp();
  const [document, setDocument] = useState<DocumentRead | null>(null);
  const [passages, setPassages] = useState<PassageRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDocument = useCallback(async () => {
    if (!user || !documentId) return;
    setLoading(true);
    setError(null);
    try {
      const [documentResult, passagesResult] = await Promise.all([
        documentService.getDocument(user.id, documentId),
        documentService.listDocumentPassages(user.id, documentId, { limit: 500, offset: 0 }),
      ]);
      setDocument(documentResult);
      setPassages(passagesResult.items);
    } catch (err) {
      setError(getFriendlyErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [documentId, user]);

  useEffect(() => { void loadDocument(); }, [loadDocument]);

  return (
    <div className="h-full overflow-y-auto bg-white dark:bg-zinc-900"><div className="mx-auto w-full max-w-5xl px-4 py-6 sm:px-6 sm:py-8">
      <Link to="/documents" className="inline-flex items-center gap-1.5 text-sm text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100"><ArrowLeft className="h-4 w-4" /> Document library</Link>
      {loading ? <div className="flex items-center gap-2 py-10 text-sm text-zinc-500"><Loader2 className="h-4 w-4 animate-spin" /> Loading document...</div> : error ? <div className="mt-5"><ErrorBanner message={error} onRetry={() => void loadDocument()} /></div> : document ? <>
        <h1 className="mt-5 text-xl font-semibold text-zinc-900 dark:text-zinc-100">{document.title || document.filename || "Untitled text"}</h1>
        <p className="mt-1 text-sm text-zinc-500">{passages.length} stored passage{passages.length === 1 ? "" : "s"} · {document.source_type.toUpperCase()}</p>
        <div className="mt-6 space-y-3">{passages.map((passage) => <PassageCard key={passage.id} passage={passage} />)}</div>
      </> : null}
    </div></div>
  );
}
