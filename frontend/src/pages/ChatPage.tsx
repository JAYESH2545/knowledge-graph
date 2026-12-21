import { useCallback, useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";

import { AssistantPendingNotice } from "../components/chat/AssistantPendingNotice";
import { ChatEmptyState } from "../components/chat/ChatEmptyState";
import { ChatMessageBubble } from "../components/chat/ChatMessageBubble";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { MessageComposer } from "../components/composer/MessageComposer";
import { useApp } from "../contexts/AppContext";
import { useAutoScroll } from "../hooks/useAutoScroll";
import { getFriendlyErrorMessage } from "../services/apiClient";
import * as documentService from "../services/documentService";
import * as messageService from "../services/messageService";
import type { MessageRead } from "../types/api";
import { deriveConversationTitle } from "../utils/format";

export function ChatPage() {
  const { conversationId } = useParams<{ conversationId: string }>();
  const { user, createConversation, refreshDocumentsCount, upsertConversationInSidebar } = useApp();
  const navigate = useNavigate();
  const [messages, setMessages] = useState<MessageRead[]>([]);
  const [draft, setDraft] = useState("");
  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(Boolean(conversationId));
  const [sending, setSending] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [assistantNotice, setAssistantNotice] = useState<string | null>(null);
  const { containerRef, bottomRef } = useAutoScroll<HTMLDivElement>([
    messages,
    assistantNotice,
  ]);

  const loadMessages = useCallback(async () => {
    if (!user || !conversationId) {
      setMessages([]);
      setLoading(false);
      setAssistantNotice(null);
      return;
    }
    setLoading(true);
    setError(null);
    setAssistantNotice(null);
    try {
      const result = await messageService.listMessages(user.id, conversationId, {
        limit: 500,
        offset: 0,
        order: "asc",
      });
      setMessages(result.items);
    } catch (err) {
      setMessages([]);
      setError(getFriendlyErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [conversationId, user]);

  useEffect(() => {
    void loadMessages();
  }, [loadMessages]);

  const handleSend = async () => {
    if (!user || sending || (!draft.trim() && !attachedFile)) return;

    const text = draft.trim();
    const file = attachedFile;
    setSending(true);
    setError(null);
    setAssistantNotice(null);
    setUploadProgress(file ? 0 : null);

    try {
      if (file) {
        await documentService.uploadDocument({
          userId: user.id,
          file,
          onProgress: setUploadProgress,
        });
        await refreshDocumentsCount();
      }

      const messageContent = text || `Attached document: ${file?.name ?? "file"}`;
      let activeConversationId = conversationId;
      if (!activeConversationId) {
        const conversation = await createConversation(deriveConversationTitle(messageContent));
        activeConversationId = conversation.id;
        upsertConversationInSidebar(conversation);
      }

      const saved = await messageService.createMessage(user.id, activeConversationId, {
        role: "user",
        content: messageContent,
      });
      setMessages((current) => [...current, saved]);
      setDraft("");
      setAttachedFile(null);

      const capability = await messageService.requestAssistantResponseStream(
        user.id,
        activeConversationId,
      );
      if (!capability.supported) setAssistantNotice(capability.message);

      if (!conversationId) navigate(`/chat/${activeConversationId}`, { replace: true });
    } catch (err) {
      setError(getFriendlyErrorMessage(err));
    } finally {
      setSending(false);
      setUploadProgress(null);
    }
  };

  return (
    <div className="flex h-full min-h-0 flex-col bg-white dark:bg-zinc-900">
      <div ref={containerRef} className="min-h-0 flex-1 overflow-y-auto">
        {loading ? (
          <div className="flex h-full items-center justify-center gap-2 text-sm text-zinc-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            Loading conversation...
          </div>
        ) : messages.length === 0 ? (
          <ChatEmptyState onSelectPrompt={setDraft} />
        ) : (
          <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6 sm:px-6">
            {messages.map((message) => <ChatMessageBubble key={message.id} message={message} />)}
            {assistantNotice && <AssistantPendingNotice message={assistantNotice} />}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      <div className="shrink-0 border-t border-zinc-200 bg-white/95 px-4 py-3 backdrop-blur-sm sm:px-6 dark:border-zinc-800 dark:bg-zinc-900/95">
        <div className="mx-auto max-w-3xl">
          {error && <div className="mb-3"><ErrorBanner message={error} onRetry={() => void loadMessages()} onDismiss={() => setError(null)} /></div>}
          <MessageComposer
            value={draft}
            onChange={setDraft}
            onSend={() => void handleSend()}
            attachedFile={attachedFile}
            onSelectFile={setAttachedFile}
            sending={sending}
            uploadProgress={uploadProgress}
            disabled={!user || loading}
          />
        </div>
      </div>
    </div>
  );
}
