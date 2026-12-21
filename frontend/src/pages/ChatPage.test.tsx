import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useNavigate } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ChatPage } from "./ChatPage";
import * as messageService from "../services/messageService";
import type { ChatResponse, MessageRead } from "../types/api";

const appMocks = vi.hoisted(() => ({
  createConversation: vi.fn(),
  refreshDocumentsCount: vi.fn(),
  user: { id: "user-1", display_name: "Test", email: null },
}));

vi.mock("../contexts/AppContext", () => ({
  useApp: () => ({
    user: appMocks.user,
    createConversation: appMocks.createConversation,
    refreshDocumentsCount: appMocks.refreshDocumentsCount,
  }),
}));

vi.mock("../services/messageService", () => ({
  listMessages: vi.fn(),
  sendChatMessage: vi.fn(),
}));

vi.mock("../services/documentService", () => ({
  uploadDocument: vi.fn(),
}));

const source = {
  document_id: "document-1",
  title: "Project Notes",
  filename: "project.txt",
  passage_id: "passage-1",
  chunk_index: 2,
  page_number: 4,
  score: 0.91,
};

function message(
  id: string,
  role: "user" | "assistant",
  content: string,
  sources?: MessageRead["sources"],
): MessageRead {
  return {
    id,
    conversation_id: "conversation-1",
    role,
    content,
    sources,
    created_at: new Date().toISOString(),
  };
}

function renderChat() {
  return render(
    <MemoryRouter initialEntries={["/chat/conversation-1"]}>
      <Routes>
        <Route path="/chat/:conversationId" element={<ChatPage />} />
        <Route path="/documents/:documentId" element={<p>Document detail</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

function ConversationSwitcher() {
  const navigate = useNavigate();
  return (
    <button type="button" onClick={() => navigate("/chat/conversation-2")}>
      Switch conversation
    </button>
  );
}

describe("ChatPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads persisted conversation history and links citations to source documents", async () => {
    vi.mocked(messageService.listMessages).mockResolvedValue({
      items: [
        message("user-message", "user", "What did I write?"),
        message("assistant-message", "assistant", "The note is on page four.", [source]),
      ],
      total: 2,
      limit: 500,
      offset: 0,
    });

    renderChat();

    expect(await screen.findByText("The note is on page four.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /\[S1\] Project Notes · chunk 2 · page 4/ }))
      .toHaveAttribute("href", "/documents/document-1");
    expect(messageService.listMessages).toHaveBeenCalledWith(
      "user-1",
      "conversation-1",
      expect.objectContaining({ order: "asc" }),
    );
  });

  it("shows an empty state and persists a new user turn with the returned assistant turn", async () => {
    vi.mocked(messageService.listMessages).mockResolvedValue({
      items: [],
      total: 0,
      limit: 500,
      offset: 0,
    });
    vi.mocked(messageService.sendChatMessage).mockResolvedValue({
      user_message: message("saved-user", "user", "Find my note."),
      assistant_message: message("saved-assistant", "assistant", "Found it.", [source]),
    } satisfies ChatResponse);

    renderChat();
    expect(await screen.findByText(/No messages in this conversation yet/)).toBeInTheDocument();

    fireEvent.change(screen.getByRole("textbox", { name: "Message input" }), {
      target: { value: "Find my note." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send message" }));

    await waitFor(() => {
      expect(messageService.sendChatMessage).toHaveBeenCalledWith(
        "user-1",
        "conversation-1",
        expect.objectContaining({ content: "Find my note.", request_id: expect.any(String) }),
      );
    });
    expect(await screen.findByText("Found it.")).toBeInTheDocument();
    expect(screen.getByText("Find my note.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /\[S1\] Project Notes/ })).toHaveAttribute(
      "href",
      "/documents/document-1",
    );
  });

  it("ignores a late history response from a conversation left by navigation", async () => {
    let resolveFirst!: (result: {
      items: MessageRead[];
      total: number;
      limit: number;
      offset: number;
    }) => void;
    const firstHistory = new Promise<{
      items: MessageRead[];
      total: number;
      limit: number;
      offset: number;
    }>((resolve) => {
      resolveFirst = resolve;
    });
    vi.mocked(messageService.listMessages).mockImplementation((_userId, id) =>
      id === "conversation-1"
        ? firstHistory
        : Promise.resolve({
            items: [message("second", "assistant", "Second conversation.")],
            total: 1,
            limit: 500,
            offset: 0,
          }),
    );

    render(
      <MemoryRouter initialEntries={["/chat/conversation-1"]}>
        <ConversationSwitcher />
        <Routes>
          <Route path="/chat/:conversationId" element={<ChatPage />} />
        </Routes>
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Switch conversation" }));
    expect(await screen.findByText("Second conversation.")).toBeInTheDocument();

    await act(async () => {
      resolveFirst({
        items: [message("first", "assistant", "Stale first conversation.")],
        total: 1,
        limit: 500,
        offset: 0,
      });
      await firstHistory;
    });

    expect(screen.getByText("Second conversation.")).toBeInTheDocument();
    expect(screen.queryByText("Stale first conversation.")).not.toBeInTheDocument();
  });
});
