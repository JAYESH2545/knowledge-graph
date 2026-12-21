import type { LocalAIStatus } from "../types/api";
import { apiRequest } from "./apiClient";

export function getLocalAIStatus(): Promise<LocalAIStatus> {
  return apiRequest<LocalAIStatus>("/ai/status");
}
