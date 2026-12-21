import { Loader2 } from "lucide-react";
import { Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "./components/layout/AppLayout";
import { DevUserOnboarding } from "./components/common/DevUserOnboarding";
import { useApp } from "./contexts/AppContext";
import { ChatPage } from "./pages/ChatPage";
import { DocumentDetailPage } from "./pages/DocumentDetailPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { SettingsPage } from "./pages/SettingsPage";

export function App() {
  const { user, userLoading } = useApp();

  if (userLoading) {
    return (
      <div className="flex h-dvh items-center justify-center gap-2 bg-white text-sm text-zinc-500 dark:bg-zinc-900 dark:text-zinc-400">
        <Loader2 className="h-4 w-4 animate-spin" />
        Loading development profile...
      </div>
    );
  }

  if (!user) {
    return (
      <div className="h-dvh overflow-y-auto bg-zinc-50 dark:bg-zinc-950">
        <DevUserOnboarding />
      </div>
    );
  }

  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<ChatPage />} />
        <Route path="chat/:conversationId" element={<ChatPage />} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="documents/:documentId" element={<DocumentDetailPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
