import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { ApiError, getFriendlyErrorMessage } from "../services/apiClient";
import * as conversationService from "../services/conversationService";
import * as documentService from "../services/documentService";
import * as userService from "../services/userService";
import type { ConversationRead, UserCreate, UserRead } from "../types/api";

const DEV_USER_STORAGE_KEY = "memory_ai_dev_user_id";

interface AppContextValue {
  user: UserRead | null;
  userLoading: boolean;
  userError: string | null;
  createDevUser: (payload: UserCreate) => Promise<UserRead>;
  switchDevUser: (userId: string) => Promise<UserRead>;
  clearDevUser: () => void;
  retryLoadUser: () => Promise<void>;

  conversations: ConversationRead[];
  conversationsTotal: number;
  conversationsLoading: boolean;
  conversationsError: string | null;
  refreshConversations: () => Promise<void>;
  createConversation: (title?: string | null) => Promise<ConversationRead>;
  renameConversation: (conversationId: string, title: string) => Promise<ConversationRead>;
  removeConversation: (conversationId: string) => Promise<void>;
  upsertConversationInSidebar: (conversation: ConversationRead) => void;

  documentsTotal: number | null;
  refreshDocumentsCount: () => Promise<void>;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserRead | null>(null);
  const [userLoading, setUserLoading] = useState<boolean>(true);
  const [userError, setUserError] = useState<string | null>(null);

  const [conversations, setConversations] = useState<ConversationRead[]>([]);
  const [conversationsTotal, setConversationsTotal] = useState<number>(0);
  const [conversationsLoading, setConversationsLoading] = useState<boolean>(false);
  const [conversationsError, setConversationsError] = useState<string | null>(null);
  const [documentsTotal, setDocumentsTotal] = useState<number | null>(null);

  const loadWorkspaceForUser = useCallback(async (activeUser: UserRead) => {
    setConversationsLoading(true);
    setConversationsError(null);
    try {
      const [convResult, docResult] = await Promise.all([
        conversationService.listConversations(activeUser.id, { limit: 100, offset: 0 }),
        documentService.listDocuments(activeUser.id, { limit: 1, offset: 0 }),
      ]);
      setConversations(convResult.items);
      setConversationsTotal(convResult.total);
      setDocumentsTotal(docResult.total);
    } catch (err) {
      setConversationsError(getFriendlyErrorMessage(err));
    } finally {
      setConversationsLoading(false);
    }
  }, []);

  const verifyStoredUser = useCallback(async () => {
    const storedId = window.localStorage.getItem(DEV_USER_STORAGE_KEY);
    if (!storedId) {
      setUser(null);
      setUserLoading(false);
      setUserError(null);
      return;
    }

    setUserLoading(true);
    setUserError(null);
    try {
      const existing = await userService.getUser(storedId);
      setUser(existing);
      await loadWorkspaceForUser(existing);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 404 || err.status === 422)) {
        window.localStorage.removeItem(DEV_USER_STORAGE_KEY);
        setUser(null);
        setUserError(
          "Saved development user was not found in the database. Create or select a development profile.",
        );
      } else {
        setUserError(getFriendlyErrorMessage(err));
      }
    } finally {
      setUserLoading(false);
    }
  }, [loadWorkspaceForUser]);

  useEffect(() => {
    void verifyStoredUser();
  }, [verifyStoredUser]);

  const createDevUser = useCallback(
    async (payload: UserCreate) => {
      const created = await userService.createUser(payload);
      window.localStorage.setItem(DEV_USER_STORAGE_KEY, created.id);
      setUser(created);
      setUserError(null);
      await loadWorkspaceForUser(created);
      return created;
    },
    [loadWorkspaceForUser],
  );

  const switchDevUser = useCallback(
    async (userId: string) => {
      const found = await userService.getUser(userId.trim());
      window.localStorage.setItem(DEV_USER_STORAGE_KEY, found.id);
      setUser(found);
      setUserError(null);
      await loadWorkspaceForUser(found);
      return found;
    },
    [loadWorkspaceForUser],
  );

  const clearDevUser = useCallback(() => {
    window.localStorage.removeItem(DEV_USER_STORAGE_KEY);
    setUser(null);
    setUserError(null);
    setConversations([]);
    setConversationsTotal(0);
    setDocumentsTotal(null);
  }, []);

  const refreshConversations = useCallback(async () => {
    if (!user) return;
    setConversationsLoading(true);
    setConversationsError(null);
    try {
      const res = await conversationService.listConversations(user.id, {
        limit: 100,
        offset: 0,
      });
      setConversations(res.items);
      setConversationsTotal(res.total);
    } catch (err) {
      setConversationsError(getFriendlyErrorMessage(err));
    } finally {
      setConversationsLoading(false);
    }
  }, [user]);

  const refreshDocumentsCount = useCallback(async () => {
    if (!user) return;
    try {
      const res = await documentService.listDocuments(user.id, {
        limit: 1,
        offset: 0,
      });
      setDocumentsTotal(res.total);
    } catch {
      // Non-blocking badge refresh
    }
  }, [user]);

  const upsertConversationInSidebar = useCallback((conversation: ConversationRead) => {
    setConversations((prev) => {
      const exists = prev.some((c) => c.id === conversation.id);
      const next = [conversation, ...prev.filter((c) => c.id !== conversation.id)];
      if (!exists) {
        setConversationsTotal((count) => count + 1);
      }
      return next;
    });
  }, []);

  const createConversation = useCallback(
    async (title?: string | null) => {
      if (!user) throw new Error("Create a development user first.");
      const created = await conversationService.createConversation(user.id, {
        title: title ?? null,
      });
      upsertConversationInSidebar(created);
      return created;
    },
    [upsertConversationInSidebar, user],
  );

  const renameConversation = useCallback(
    async (conversationId: string, title: string) => {
      if (!user) throw new Error("Create a development user first.");
      const updated = await conversationService.updateConversation(
        user.id,
        conversationId,
        { title },
      );
      upsertConversationInSidebar(updated);
      return updated;
    },
    [upsertConversationInSidebar, user],
  );

  const removeConversation = useCallback(
    async (conversationId: string) => {
      if (!user) throw new Error("Create a development user first.");
      await conversationService.deleteConversation(user.id, conversationId);
      setConversations((prev) => prev.filter((c) => c.id !== conversationId));
      setConversationsTotal((count) => Math.max(0, count - 1));
    },
    [user],
  );

  return (
    <AppContext.Provider
      value={{
        user,
        userLoading,
        userError,
        createDevUser,
        switchDevUser,
        clearDevUser,
        retryLoadUser: verifyStoredUser,
        conversations,
        conversationsTotal,
        conversationsLoading,
        conversationsError,
        refreshConversations,
        createConversation,
        renameConversation,
        removeConversation,
        upsertConversationInSidebar,
        documentsTotal,
        refreshDocumentsCount,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useApp must be used within an AppProvider.");
  }
  return ctx;
}
