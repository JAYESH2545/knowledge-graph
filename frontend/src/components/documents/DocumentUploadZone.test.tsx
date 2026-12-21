import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DocumentUploadZone } from "./DocumentUploadZone";
import * as documentService from "../../services/documentService";
import type { DocumentIngestResponse, DocumentRead } from "../../types/api";

vi.mock("../../services/documentService", () => ({
  uploadDocument: vi.fn(),
}));

function makeResponse(
  status: "completed" | "failed" = "completed",
): DocumentIngestResponse {
  const document = {
    id: "document-1",
    user_id: "user-1",
    source_type: "txt",
    filename: "notes.txt",
    mime_type: "text/plain",
    file_size_bytes: 20,
    content_hash: "a".repeat(64),
    embedding_model: status === "completed" ? "nomic-embed-text" : null,
    embedding_dimension: status === "completed" ? 768 : null,
    duplicate_of_id: null,
    title: "notes.txt",
    source_metadata: null,
    processing_status: status,
    extracted_characters: status === "completed" ? 20 : 0,
    chunk_count: status === "completed" ? 1 : 0,
    embedding_count: status === "completed" ? 1 : 0,
    processing_error: status === "failed" ? "Local embeddings are unavailable." : null,
    processing_started_at: null,
    processing_completed_at: null,
    searchable: status === "completed",
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  } satisfies DocumentRead;

  return {
    document,
    passage_count: document.chunk_count ?? 0,
    passages: [],
    duplicate: false,
  };
}

function selectFile(container: HTMLElement, file: File) {
  const input = container.querySelector<HTMLInputElement>('input[type="file"]');
  if (!input) throw new Error("Document file input was not rendered.");
  fireEvent.change(input, { target: { files: [file] } });
}

describe("DocumentUploadZone", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("explains limits and submits an accepted document with processing feedback", async () => {
    vi.mocked(documentService.uploadDocument).mockResolvedValue(makeResponse());
    const onUploaded = vi.fn();
    const { container } = render(
      <DocumentUploadZone userId="user-1" onUploaded={onUploaded} />,
    );

    expect(screen.getByText(/TXT, PDF, DOCX \(maximum 10 MiB\)/)).toBeInTheDocument();
    selectFile(container, new File(["local note"], "notes.txt", { type: "text/plain" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Ready for search");
    expect(documentService.uploadDocument).toHaveBeenCalledOnce();
    expect(onUploaded).toHaveBeenCalledOnce();
  });

  it("rejects unsupported and oversized files before making an API request", async () => {
    const { container } = render(
      <DocumentUploadZone userId="user-1" onUploaded={vi.fn()} />,
    );

    selectFile(container, new File(["no"], "notes.exe"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Unsupported file type");
    expect(documentService.uploadDocument).not.toHaveBeenCalled();

    const oversized = new File(["x"], "large.pdf");
    Object.defineProperty(oversized, "size", { value: 10 * 1024 * 1024 + 1 });
    selectFile(container, oversized);
    expect(await screen.findByRole("alert")).toHaveTextContent("10 MiB upload limit");
    expect(documentService.uploadDocument).not.toHaveBeenCalled();
  });

  it("shows failed processing details and upload errors without leaving uploading state stuck", async () => {
    vi.mocked(documentService.uploadDocument).mockResolvedValue(makeResponse("failed"));
    const { container, rerender } = render(
      <DocumentUploadZone userId="user-1" onUploaded={vi.fn()} />,
    );
    selectFile(container, new File(["local note"], "notes.txt"));
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Local embeddings are unavailable.",
    );

    vi.mocked(documentService.uploadDocument).mockRejectedValue(
      new Error("The backend rejected the upload."),
    );
    rerender(<DocumentUploadZone userId="user-1" onUploaded={vi.fn()} />);
    selectFile(container, new File(["another note"], "another.txt"));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "The backend rejected the upload.",
    );
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Choose File" })).toBeEnabled();
    });
  });
});
