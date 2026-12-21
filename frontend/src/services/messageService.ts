import type {
  ChatResponse,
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

export function sendChatMessage(
  userId: string,
  conversationId: string,
  payload: { content: string; request_id: string },
): Promise<ChatResponse> {
  return apiRequest<ChatResponse>(
    `/users/${encodeURIComponent(userId)}/conversations/${encodeURIComponent(conversationId)}/messages/responses`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}
