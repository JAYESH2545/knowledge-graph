import { useCallback, useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";

import { ChatEmptyState } from "../components/chat/ChatEmptyState";
import { ChatMessageBubble } from "../components/chat/ChatMessageBubble";
import { MessageComposer } from "../components/composer/MessageComposer";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { useApp } from "../contexts/AppContext";
import * as documentService from "../services/documentService";
import * as messageService from "../services/messageService";
import { getFriendlyErrorMessage } from "../services/apiClient";
import type { MessageRead } from "../types/api";
import { useAutoScroll } from "../hooks/useAutoScroll";
import { getDocumentFileError } from "../utils/documentValidation";

export function ChatPage() {
  const { conversationId } = useParams();
  const navigate = useNavigate();
  const { user, createConversation, refreshDocumentsCount } = useApp();
  const [messages, setMessages] = useState<MessageRead[]>([]);
  const [messagesLoading, setMessagesLoading] = useState(false);
  const [messagesError, setMessagesError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [sending, setSending] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [ingestNotice, setIngestNotice] = useState<string | null>(null);
  const [ingestFailed, setIngestFailed] = useState(false);
  const [draftConversationId, setDraftConversationId] = useState<string | null>(null);
  const [pendingRequestId, setPendingRequestId] = useState<string | null>(null);
  const messageLoadSequence = useRef(0);
  const sendSequence = useRef(0);
  const activeConversationRef = useRef(conversationId);
  const draftConversationRef = useRef<string | null>(null);
  const activeUserIdRef = useRef(user?.id);
  activeConversationRef.current = conversationId;
  activeUserIdRef.current = user?.id;

  const isActiveConversation = (id: string, userId: string) =>
    activeUserIdRef.current === userId &&
    (activeConversationRef.current === id ||
      (!activeConversationRef.current && draftConversationRef.current === id));
  const { containerRef: scrollContainerRef, bottomRef: messageEndRef } =
    useAutoScroll<HTMLDivElement>([messages, messagesLoading]);

  const loadMessages = useCallback(async () => {
    const requestSequence = ++messageLoadSequence.current;
    if (!user || !conversationId) {
      setMessages([]);
      setMessagesError(null);
      setMessagesLoading(false);
      return;
    }

    setMessagesLoading(true);
    setMessagesError(null);
    try {
      const result = await messageService.listMessages(user.id, conversationId, {
        limit: 500,
        offset: 0,
        order: "asc",
      });
      if (requestSequence === messageLoadSequence.current) {
        setMessages(result.items);
      }
    } catch (error) {
      if (requestSequence === messageLoadSequence.current) {
        setMessagesError(getFriendlyErrorMessage(error));
      }
    } finally {
      if (requestSequence === messageLoadSequence.current) {
        setMessagesLoading(false);
      }
    }
  }, [conversationId, user]);

  useEffect(() => {
    sendSequence.current += 1;
    if (conversationId !== draftConversationRef.current) {
      draftConversationRef.current = null;
      setDraftConversationId(null);
    }
    setMessages([]);
    setMessagesError(null);
    setSendError(null);
    setDraft("");
    setAttachedFile(null);
    setPendingRequestId(null);
    setSending(false);
    setUploadProgress(null);
    void loadMessages();
  }, [conversationId, loadMessages]);

  const handleSend = async () => {
    const content = draft.trim();
    if (!user || sending || (!content && !attachedFile)) return;

    const requestSequence = ++sendSequence.current;
    const isCurrentSend = () => sendSequence.current === requestSequence;
    setSending(true);
    setSendError(null);
    setIngestNotice(null);
    setIngestFailed(false);
    const requestId = pendingRequestId ?? crypto.randomUUID();
    if (content) setPendingRequestId(requestId);
    if (attachedFile) {
      const fileError = getDocumentFileError(attachedFile);
      if (fileError) {
        setSendError(fileError);
        setSending(false);
        return;
      }
    }
    let activeConversationId = conversationId ?? draftConversationId;
    let shouldNavigate = !conversationId && Boolean(activeConversationId);

    try {
      if (!activeConversationId && content) {
        const conversation = await createConversation(
          content.length > 60 ? `${content.slice(0, 57)}...` : content,
        );
        activeConversationId = conversation.id;
        if (isCurrentSend()) {
          setDraftConversationId(conversation.id);
          draftConversationRef.current = conversation.id;
        }
        shouldNavigate = true;
      }

      if (attachedFile) {
        const result = await documentService.uploadDocument({
          userId: user.id,
          file: attachedFile,
          onProgress: (progress) => {
            if (isCurrentSend()) setUploadProgress(progress);
          },
        });
        const document = result.document;
        const searchable =
          document.processing_status === "completed" &&
          typeof document.chunk_count === "number" &&
          document.chunk_count > 0 &&
          document.embedding_count === document.chunk_count;
        if (isCurrentSend()) {
          setIngestNotice(
            result.duplicate
              ? searchable
                ? "This document already exists. Existing indexed content has been reused."
                : `This document already exists, but is not searchable (status: ${document.processing_status ?? "unavailable"}): ${document.processing_error || "retry it from the document library when ready."}`
              : searchable
                ? `Added ${document.title || document.filename || "document"} to your searchable library (${document.chunk_count} chunks indexed).`
                : `Added ${document.title || document.filename || "document"}, but it is not searchable: ${document.processing_error || `processing status is ${document.processing_status ?? "unavailable"}`}`,
          );
          setIngestFailed(!searchable);
          await refreshDocumentsCount();
        }
      }

      if (content && activeConversationId) {
        const optimisticId = `pending-${requestId}`;
        const optimisticMessage: MessageRead = {
          id: optimisticId,
          conversation_id: activeConversationId,
          role: "user",
          content,
          created_at: new Date().toISOString(),
        };
        if (
          isCurrentSend() &&
          isActiveConversation(activeConversationId, user.id)
        ) {
          setMessages((previous) => [...previous, optimisticMessage]);
        }
        const result = await messageService.sendChatMessage(
          user.id,
          activeConversationId,
          { content, request_id: requestId },
        );
        if (
          isCurrentSend() &&
          isActiveConversation(activeConversationId, user.id)
        ) {
          setMessages((previous) => [
            ...previous.filter((message) => message.id !== optimisticId),
            result.user_message,
            result.assistant_message,
          ]);
          setMessagesError(null);
        }
        if (isCurrentSend()) {
          setDraft("");
          setPendingRequestId(null);
        }
      } else {
        if (isCurrentSend()) {
          setAttachedFile(null);
          setDraft("");
        }
      }

      if (isCurrentSend()) setAttachedFile(null);
      if (
        isCurrentSend() &&
        shouldNavigate &&
        activeConversationId &&
        isActiveConversation(activeConversationId, user.id)
      ) {
        navigate(`/chat/${activeConversationId}`, { replace: true });
      }
    } catch (error) {
      if (
        isCurrentSend() &&
        (!activeConversationId ||
          isActiveConversation(activeConversationId, user.id))
      ) {
        setSendError(getFriendlyErrorMessage(error));
      }
      if (isCurrentSend() && user && activeConversationId) {
        try {
          const result = await messageService.listMessages(user.id, activeConversationId, {
            limit: 500,
            offset: 0,
            order: "asc",
          });
          if (
            isCurrentSend() &&
            isActiveConversation(activeConversationId, user.id)
          ) {
            setMessages(result.items);
          }
        } catch {
          // Keep the original generation error visible; a later history reload can recover.
        }
        if (
          isCurrentSend() &&
          shouldNavigate &&
          isActiveConversation(activeConversationId, user.id)
        ) {
          navigate(`/chat/${activeConversationId}`, { replace: true });
        }
      }
    } finally {
      if (isCurrentSend()) {
        setSending(false);
        setUploadProgress(null);
      }
    }
  };

  return (
    <section className="flex h-full min-h-0 flex-col bg-white dark:bg-zinc-900">
      <div ref={scrollContainerRef} className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex min-h-full w-full max-w-4xl flex-col px-4 py-6 sm:px-6">
          {!conversationId && messages.length === 0 ? (
            <ChatEmptyState onSelectPrompt={setDraft} />
          ) : messagesLoading && messages.length === 0 ? (
            <div className="flex flex-1 items-center justify-center gap-2 text-sm text-zinc-500">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading messages...
            </div>
          ) : messagesError ? (
            <div className="flex flex-1 items-center">
              <ErrorBanner message={messagesError} onRetry={() => void loadMessages()} />
            </div>
          ) : messages.length === 0 ? (
            <div className="flex flex-1 items-center justify-center text-sm text-zinc-500">
              No messages in this conversation yet. Send a message to begin.
            </div>
          ) : (
            <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 py-4">
              {messages.map((message) => (
                <ChatMessageBubble key={message.id} message={message} />
              ))}
              {sending && (
                <div className="flex items-center gap-2 self-start rounded-xl bg-zinc-100 px-3 py-2 text-xs text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-emerald-500" />
                  Retrieving context and generating a response...
                </div>
              )}
            </div>
          )}
          {ingestNotice && (
            <p className="mx-auto mt-3 w-full max-w-3xl text-xs text-emerald-700 dark:text-emerald-400">
              <span className={ingestFailed ? "text-red-700 dark:text-red-300" : ""}>
                {ingestNotice}
              </span>
            </p>
          )}
          {sendError && (
            <div className="mx-auto mt-3 w-full max-w-3xl">
              <ErrorBanner message={sendError} onDismiss={() => setSendError(null)} />
            </div>
          )}
          <div ref={messageEndRef} />
        </div>
      </div>
      <div className="shrink-0 border-t border-zinc-200 bg-white/95 px-3 py-3 backdrop-blur-sm sm:px-6 dark:border-zinc-800 dark:bg-zinc-900/95">
        <MessageComposer
          value={draft}
          onChange={(value) => {
            setDraft(value);
            if (value !== draft) setPendingRequestId(null);
          }}
          onSend={() => void handleSend()}
          attachedFile={attachedFile}
          onSelectFile={setAttachedFile}
          sending={sending}
          uploadProgress={uploadProgress}
        />
      </div>
    </section>
  );
}
