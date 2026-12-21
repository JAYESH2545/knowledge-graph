import type {
  DocumentIngestResponse,
  DocumentListResponse,
  DocumentRead,
  PassageListResponse,
  TextDocumentIngestRequest,
} from "../types/api";
import { apiRequest, uploadWithProgress } from "./apiClient";

export function uploadDocument(
  params: {
    userId: string;
    file: File;
    title?: string;
    chunkSize?: number;
    chunkOverlap?: number;
    onProgress?: (percent: number) => void;
  },
): Promise<DocumentIngestResponse> {
  const formData = new FormData();
  formData.append("user_id", params.userId);
  formData.append("file", params.file);
  if (params.title?.trim()) {
    formData.append("title", params.title.trim());
  }
  if (params.chunkSize !== undefined) {
    formData.append("chunk_size", String(params.chunkSize));
  }
  if (params.chunkOverlap !== undefined) {
    formData.append("chunk_overlap", String(params.chunkOverlap));
  }

  return uploadWithProgress<DocumentIngestResponse>(
    "/documents/upload",
    formData,
    params.onProgress,
  );
}

export function ingestTextDocument(
  payload: TextDocumentIngestRequest,
): Promise<DocumentIngestResponse> {
  return apiRequest<DocumentIngestResponse>("/documents/text", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listDocuments(
  userId: string,
  params: { sourceType?: string; limit?: number; offset?: number } = {},
): Promise<DocumentListResponse> {
  const search = new URLSearchParams({ user_id: userId });
  if (params.sourceType) search.set("source_type", params.sourceType);
  if (params.limit !== undefined) search.set("limit", String(params.limit));
  if (params.offset !== undefined) search.set("offset", String(params.offset));
  return apiRequest<DocumentListResponse>(`/documents?${search.toString()}`);
}

export function getDocument(
  userId: string,
  documentId: string,
): Promise<DocumentRead> {
  const search = new URLSearchParams({ user_id: userId });
  return apiRequest<DocumentRead>(
    `/documents/${encodeURIComponent(documentId)}?${search.toString()}`,
  );
}

export function getDocumentStatus(
  userId: string,
  documentId: string,
): Promise<DocumentRead> {
  const search = new URLSearchParams({ user_id: userId });
  return apiRequest<DocumentRead>(
    `/documents/${encodeURIComponent(documentId)}/status?${search.toString()}`,
  );
}

export function retryDocumentProcessing(
  userId: string,
  documentId: string,
): Promise<DocumentRead> {
  const search = new URLSearchParams({ user_id: userId });
  return apiRequest<DocumentRead>(
    `/documents/${encodeURIComponent(documentId)}/process?${search.toString()}`,
    { method: "POST" },
  );
}

export function listDocumentPassages(
  userId: string,
  documentId: string,
  params: { limit?: number; offset?: number } = {},
): Promise<PassageListResponse> {
  const search = new URLSearchParams({ user_id: userId });
  if (params.limit !== undefined) search.set("limit", String(params.limit));
  if (params.offset !== undefined) search.set("offset", String(params.offset));
  return apiRequest<PassageListResponse>(
    `/documents/${encodeURIComponent(documentId)}/passages?${search.toString()}`,
  );
}
