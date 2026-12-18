import type { DatabaseHealthResponse, HealthResponse } from "../types/api";
import { apiRequest } from "./apiClient";

export function getAppHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/health");
}

export function getDatabaseHealth(): Promise<DatabaseHealthResponse> {
  return apiRequest<DatabaseHealthResponse>("/database/health");
}
