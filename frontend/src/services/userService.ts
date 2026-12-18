import type { UserCreate, UserRead } from "../types/api";
import { apiRequest } from "./apiClient";

export function createUser(payload: UserCreate): Promise<UserRead> {
  return apiRequest<UserRead>("/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getUser(userId: string): Promise<UserRead> {
  return apiRequest<UserRead>(`/users/${encodeURIComponent(userId)}`);
}
