import { act, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { DocumentDetailPage } from "./DocumentDetailPage";
import * as documentService from "../services/documentService";
import type { DocumentRead, PassageRead } from "../types/api";

const appMocks = vi.hoisted(() => ({
  user: { id: "user-1", display_name: "Test", email: null },
}));

vi.mock("../contexts/AppContext", () => ({
  useApp: () => ({ user: appMocks.user }),
}));

vi.mock("../services/documentService", () => ({
  getDocument: vi.fn(),
  getDocumentStatus: vi.fn(),
  listDocumentPassages: vi.fn(),
}));

function makeDocument(status: "embedding" | "completed"): DocumentRead {
  const completed = status === "completed";
  return {
    id: "document-1",
    user_id: "user-1",
    source_type: "pdf",
    filename: "report.pdf",
    mime_type: "application/pdf",
    file_size_bytes: 100,
    content_hash: "b".repeat(64),
    embedding_model: completed ? "nomic-embed-text" : null,
    embedding_dimension: completed ? 768 : null,
    duplicate_of_id: null,
    title: "Report",
    source_metadata: null,
    processing_status: status,
    extracted_characters: completed ? 25 : 0,
    chunk_count: completed ? 1 : 0,
    embedding_count: completed ? 1 : 0,
    processing_error: null,
    processing_started_at: null,
    processing_completed_at: null,
    searchable: completed,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };
}

function makePassage(): PassageRead {
  return {
    id: "passage-1",
    document_id: "document-1",
    chunk_index: 0,
    page_number: 1,
    filename: "report.pdf",
    text: "The final indexed passage.",
    char_count: 26,
    chunk_hash: "c".repeat(64),
    passage_metadata: null,
    created_at: new Date().toISOString(),
  };
}

describe("DocumentDetailPage", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("reloads passages when processing reaches a terminal state", async () => {
    vi.mocked(documentService.getDocument).mockResolvedValue(makeDocument("embedding"));
    vi.mocked(documentService.getDocumentStatus).mockResolvedValue(
      makeDocument("completed"),
    );
    vi.mocked(documentService.listDocumentPassages)
      .mockResolvedValueOnce({
        document_id: "document-1",
        items: [],
        total: 0,
        limit: 500,
        offset: 0,
      })
      .mockResolvedValueOnce({
        document_id: "document-1",
        items: [makePassage()],
        total: 1,
        limit: 500,
        offset: 0,
      });

    render(
      <MemoryRouter initialEntries={["/documents/document-1"]}>
        <Routes>
          <Route path="/documents/:documentId" element={<DocumentDetailPage />} />
        </Routes>
      </MemoryRouter>,
    );

    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(screen.getByText("No passages are available for this document.")).toBeInTheDocument();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1000);
    });

    expect(screen.getByText("The final indexed passage.")).toBeInTheDocument();
    expect(documentService.listDocumentPassages).toHaveBeenCalledTimes(2);
  });
});
