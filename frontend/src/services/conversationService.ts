import type {
  ConversationCreate,
  ConversationListResponse,
  ConversationRead,
  ConversationUpdate,
} from "../types/api";
import { apiRequest } from "./apiClient";

export function createConversation(
  userId: string,
  payload: ConversationCreate = {},
): Promise<ConversationRead> {
  return apiRequest<ConversationRead>(
    `/users/${encodeURIComponent(userId)}/conversations`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function listConversations(
  userId: string,
  params: { limit?: number; offset?: number } = {},
): Promise<ConversationListResponse> {
  const search = new URLSearchParams();
  if (params.limit !== undefined) search.set("limit", String(params.limit));
  if (params.offset !== undefined) search.set("offset", String(params.offset));
  const query = search.toString();
  const suffix = query ? `?${query}` : "";
  return apiRequest<ConversationListResponse>(
    `/users/${encodeURIComponent(userId)}/conversations${suffix}`,
  );
}

export function getConversation(
  userId: string,
  conversationId: string,
): Promise<ConversationRead> {
  return apiRequest<ConversationRead>(
    `/users/${encodeURIComponent(userId)}/conversations/${encodeURIComponent(conversationId)}`,
  );
}

export function updateConversation(
  userId: string,
  conversationId: string,
  payload: ConversationUpdate,
): Promise<ConversationRead> {
  return apiRequest<ConversationRead>(
    `/users/${encodeURIComponent(userId)}/conversations/${encodeURIComponent(conversationId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
  );
}

export function deleteConversation(
  userId: string,
  conversationId: string,
): Promise<void> {
  return apiRequest<void>(
    `/users/${encodeURIComponent(userId)}/conversations/${encodeURIComponent(conversationId)}`,
    {
      method: "DELETE",
    },
  );
}
