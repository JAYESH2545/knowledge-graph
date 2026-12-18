import type {
  AssistantStreamCapability,
  MessageCreate,
  MessageListResponse,
  MessageRead,
} from "../types/api";
import { apiRequest } from "./apiClient";

export function createMessage(
  userId: string,
  conversationId: string,
  payload: MessageCreate,
): Promise<MessageRead> {
  return apiRequest<MessageRead>(
    `/users/${encodeURIComponent(userId)}/conversations/${encodeURIComponent(conversationId)}/messages`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function listMessages(
  userId: string,
  conversationId: string,
  params: { limit?: number; offset?: number; order?: "asc" | "desc" } = {},
): Promise<MessageListResponse> {
  const search = new URLSearchParams();
  if (params.limit !== undefined) search.set("limit", String(params.limit));
  if (params.offset !== undefined) search.set("offset", String(params.offset));
  if (params.order !== undefined) search.set("order", params.order);
  const query = search.toString();
  const suffix = query ? `?${query}` : "";
  return apiRequest<MessageListResponse>(
    `/users/${encodeURIComponent(userId)}/conversations/${encodeURIComponent(conversationId)}/messages${suffix}`,
  );
}

/**
 * Extension point for the upcoming LLM response / streaming endpoint.
 * Intentionally returns an explicit unsupported capability until the backend
 * exposes response generation, avoiding synthetic assistant messages.
 */
export async function requestAssistantResponseStream(
  _userId: string,
  _conversationId: string,
  _onToken?: (token: string) => void,
): Promise<AssistantStreamCapability> {
  return {
    supported: false,
    message:
      "Message persisted in PostgreSQL. Assistant response generation is not connected yet because the backend LLM endpoint has not been implemented.",
  };
}
