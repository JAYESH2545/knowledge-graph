import { Loader2 } from "lucide-react";
import { Navigate, Route, Routes } from "react-router-dom";

import { DevUserOnboarding } from "./components/common/DevUserOnboarding";
import { AppLayout } from "./components/layout/AppLayout";
import { useApp } from "./contexts/AppContext";
import { ChatPage } from "./pages/ChatPage";
import { DocumentDetailPage } from "./pages/DocumentDetailPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { SettingsPage } from "./pages/SettingsPage";

function WorkspaceGate() {
  const { user, userLoading } = useApp();

  if (userLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="flex items-center gap-2 text-sm text-zinc-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          Loading development workspace...
        </div>
      </div>
    );
  }

  return user ? <RoutesOutlet /> : <DevUserOnboarding />;
}

function RoutesOutlet() {
  return (
    <Routes>
      <Route path="/" element={<ChatPage />} />
      <Route path="/chat/:conversationId" element={<ChatPage />} />
      <Route path="/documents" element={<DocumentsPage />} />
      <Route path="/documents/:documentId" element={<DocumentDetailPage />} />
      <Route path="/settings" element={<SettingsPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="*" element={<WorkspaceGate />} />
      </Route>
    </Routes>
  );
}
