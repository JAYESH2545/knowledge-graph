import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DocumentsPage } from "./DocumentsPage";
import * as documentService from "../services/documentService";
import type { DocumentRead } from "../types/api";

const appMocks = vi.hoisted(() => ({
  refreshDocumentsCount: vi.fn(),
  user: { id: "user-1", display_name: "Test", email: null },
}));

vi.mock("../contexts/AppContext", () => ({
  useApp: () => ({
    user: appMocks.user,
    refreshDocumentsCount: appMocks.refreshDocumentsCount,
  }),
}));

vi.mock("../services/documentService", () => ({
  listDocuments: vi.fn(),
  retryDocumentProcessing: vi.fn(),
  uploadDocument: vi.fn(),
  ingestTextDocument: vi.fn(),
}));

function makeDocument(
  status: "failed" | "completed",
  searchable = status === "completed",
): DocumentRead {
  return {
    id: "document-1",
    user_id: "user-1",
    source_type: "txt",
    filename: "notes.txt",
    mime_type: "text/plain",
    file_size_bytes: 12,
    content_hash: "a".repeat(64),
    embedding_model: searchable ? "nomic-embed-text" : null,
    embedding_dimension: searchable ? 768 : null,
    duplicate_of_id: null,
    title: "Research Notes",
    source_metadata: null,
    processing_status: status,
    extracted_characters: searchable ? 12 : 0,
    chunk_count: searchable ? 1 : 0,
    embedding_count: searchable ? 1 : 0,
    processing_error: searchable ? null : "The PDF could not be read.",
    processing_started_at: null,
    processing_completed_at: null,
    searchable,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };
}

describe("DocumentsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows a real empty-library state", async () => {
    vi.mocked(documentService.listDocuments).mockResolvedValue({
      items: [],
      total: 0,
      limit: 50,
      offset: 0,
    });

    render(
      <MemoryRouter>
        <DocumentsPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText("Your library is empty")).toBeInTheDocument();
  });

  it("exposes failed processing and retries the document into a searchable state", async () => {
    vi.mocked(documentService.listDocuments).mockResolvedValue({
      items: [makeDocument("failed", false)],
      total: 1,
      limit: 50,
      offset: 0,
    });
    vi.mocked(documentService.retryDocumentProcessing).mockResolvedValue(
      makeDocument("completed", true),
    );

    render(
      <MemoryRouter>
        <DocumentsPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText("The PDF could not be read.")).toBeInTheDocument();
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Retry processing" }));
      await Promise.resolve();
    });

    expect(documentService.retryDocumentProcessing).toHaveBeenCalledWith(
      "user-1",
      "document-1",
    );
    expect(await screen.findByText("Ready for search")).toBeInTheDocument();
  });
});
