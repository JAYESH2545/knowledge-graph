import { useMemo, useState } from "react";
import {
  FileText,
  Loader2,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  Search,
  Settings,
  SquarePen,
  Sun,
  User as UserIcon,
  X,
} from "lucide-react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

import { useApp } from "../../contexts/AppContext";
import { useTheme } from "../../contexts/ThemeContext";
import { truncateId } from "../../utils/format";
import { BrandLogo } from "../common/BrandLogo";
import { SidebarConversationItem } from "./SidebarConversationItem";

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const {
    user,
    conversations,
    conversationsLoading,
    conversationsError,
    refreshConversations,
    renameConversation,
    removeConversation,
    documentsTotal,
  } = useApp();
  const { theme, toggleTheme } = useTheme();
  const [searchQuery, setSearchQuery] = useState("");
  const navigate = useNavigate();
  const location = useLocation();

  const activeConversationId = location.pathname.startsWith("/chat/")
    ? location.pathname.slice("/chat/".length)
    : null;

  const filteredConversations = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return conversations;
    return conversations.filter((c) =>
      (c.title ?? "Untitled chat").toLowerCase().includes(q),
    );
  }, [conversations, searchQuery]);

  const handleNewChat = () => {
    navigate("/");
    onCloseMobile();
  };

  const handleDeleteConversation = async (conversationId: string) => {
    await removeConversation(conversationId);
    if (activeConversationId === conversationId) {
      navigate("/");
    }
  };

  const userDisplay =
    user?.display_name?.trim() ||
    user?.email?.trim() ||
    (user ? "Development User" : "No Profile");

  const initials = userDisplay
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");

  const renderSidebarBody = (isCollapsed: boolean) => (
    <div className="flex h-full flex-col bg-zinc-50 text-zinc-900 dark:bg-zinc-950 dark:text-zinc-100">
      {/* Header */}
      <div
        className={`flex h-14 shrink-0 items-center border-b border-zinc-200 px-3 dark:border-zinc-800/80 ${
          isCollapsed ? "justify-center" : "justify-between"
        }`}
      >
        {!isCollapsed && (
          <button
            type="button"
            onClick={handleNewChat}
            className="rounded-lg focus:outline-none"
          >
            <BrandLogo />
          </button>
        )}
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          title={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="hidden rounded-lg p-2 text-zinc-500 transition hover:bg-zinc-200/70 hover:text-zinc-900 md:inline-flex dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
        >
          {isCollapsed ? (
            <PanelLeftOpen className="h-4 w-4" />
          ) : (
            <PanelLeftClose className="h-4 w-4" />
          )}
        </button>
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Close sidebar"
          className="inline-flex rounded-lg p-2 text-zinc-500 hover:bg-zinc-200/70 md:hidden dark:text-zinc-400 dark:hover:bg-zinc-800"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Primary Action: New Chat */}
      <div className="shrink-0 p-3 pb-2">
        <button
          type="button"
          onClick={handleNewChat}
          title="New Chat"
          className={`flex w-full items-center rounded-xl border border-zinc-200 bg-white px-3 py-2 text-sm font-medium text-zinc-900 shadow-2xs transition hover:bg-zinc-100 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-100 dark:hover:bg-zinc-800 ${
            isCollapsed ? "justify-center px-0" : "gap-2.5"
          }`}
        >
          <SquarePen className="h-4 w-4 shrink-0 text-emerald-500" />
          {!isCollapsed && <span>New Chat</span>}
        </button>
      </div>

      {/* Search Conversations */}
      {!isCollapsed && user && (
        <div className="shrink-0 px-3 pb-2">
          <div className="relative flex items-center">
            <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-zinc-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search conversations..."
              aria-label="Search conversations"
              className="w-full rounded-xl border border-zinc-200 bg-white py-1.5 pr-7 pl-8 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-100 dark:focus:border-zinc-700"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                aria-label="Clear search"
                className="absolute right-2 rounded p-0.5 text-zinc-400 hover:text-zinc-700 dark:hover:text-zinc-200"
              >
                <X className="h-3 w-3" />
              </button>
            )}
          </div>
        </div>
      )}

      {/* Conversation History */}
      <div className="min-h-0 flex-1 overflow-y-auto px-2 py-1">
        {!isCollapsed && (
          <>
            <div className="flex items-center justify-between px-2 py-1.5">
              <span className="text-[11px] font-medium tracking-wider text-zinc-500 uppercase">
                Conversations
              </span>
              {user && (
                <button
                  type="button"
                  onClick={() => void refreshConversations()}
                  aria-label="Refresh conversations"
                  title="Refresh conversations"
                  className="rounded p-1 text-zinc-400 hover:bg-zinc-200/70 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                >
                  <RefreshCw
                    className={`h-3 w-3 ${conversationsLoading ? "animate-spin" : ""}`}
                  />
                </button>
              )}
            </div>

            {!user ? (
              <p className="px-2 py-3 text-xs text-zinc-500">
                Create a development profile to save conversations.
              </p>
            ) : conversationsLoading && conversations.length === 0 ? (
              <div className="flex items-center gap-2 px-2 py-4 text-xs text-zinc-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Loading conversations...
              </div>
            ) : conversationsError ? (
              <div className="px-2 py-2 text-xs text-red-500">
                {conversationsError}
              </div>
            ) : filteredConversations.length === 0 ? (
              <p className="px-2 py-3 text-xs text-zinc-500">
                {searchQuery
                  ? "No matching conversations."
                  : "No conversations yet. Start a new chat."}
              </p>
            ) : (
              <div className="space-y-0.5">
                {filteredConversations.map((conversation) => (
                  <SidebarConversationItem
                    key={conversation.id}
                    conversation={conversation}
                    active={activeConversationId === conversation.id}
                    onSelect={() => {
                      navigate(`/chat/${conversation.id}`);
                      onCloseMobile();
                    }}
                    onRename={async (title) => {
                      await renameConversation(conversation.id, title);
                    }}
                    onDelete={() => handleDeleteConversation(conversation.id)}
                  />
                ))}
              </div>
            )}
          </>
        )}
      </div>

      {/* Navigation Links: Documents & Settings */}
      <div className="shrink-0 space-y-1 border-t border-zinc-200 p-2 dark:border-zinc-800/80">
        <NavLink
          to="/documents"
          onClick={onCloseMobile}
          title="Documents"
          className={({ isActive }) =>
            `flex items-center rounded-xl px-2.5 py-2 text-sm font-medium transition ${
              isCollapsed ? "justify-center" : "justify-between"
            } ${
              isActive
                ? "bg-zinc-200/80 text-zinc-950 dark:bg-zinc-800 dark:text-zinc-100"
                : "text-zinc-700 hover:bg-zinc-200/50 dark:text-zinc-300 dark:hover:bg-zinc-800/60"
            }`
          }
        >
          <span className="flex items-center gap-2.5">
            <FileText className="h-4 w-4 shrink-0" />
            {!isCollapsed && <span>Documents</span>}
          </span>
          {!isCollapsed && documentsTotal !== null && (
            <span className="rounded-md bg-zinc-200 px-1.5 py-0.5 text-[11px] font-medium text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400">
              {documentsTotal}
            </span>
          )}
        </NavLink>

        <NavLink
          to="/settings"
          onClick={onCloseMobile}
          title="Settings"
          className={({ isActive }) =>
            `flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-sm font-medium transition ${
              isCollapsed ? "justify-center" : ""
            } ${
              isActive
                ? "bg-zinc-200/80 text-zinc-950 dark:bg-zinc-800 dark:text-zinc-100"
                : "text-zinc-700 hover:bg-zinc-200/50 dark:text-zinc-300 dark:hover:bg-zinc-800/60"
            }`
          }
        >
          <Settings className="h-4 w-4 shrink-0" />
          {!isCollapsed && <span>Settings</span>}
        </NavLink>
      </div>

      {/* Bottom User Profile & Theme */}
      <div className="shrink-0 border-t border-zinc-200 p-2.5 dark:border-zinc-800/80">
        <div
          className={`flex items-center ${
            isCollapsed ? "flex-col gap-2" : "justify-between gap-2"
          }`}
        >
          <button
            type="button"
            onClick={() => {
              navigate("/settings");
              onCloseMobile();
            }}
            title={user ? `${userDisplay} (${user.id})` : "Set up profile"}
            className={`flex min-w-0 items-center gap-2.5 rounded-xl p-1.5 text-left transition hover:bg-zinc-200/60 dark:hover:bg-zinc-800/60 ${
              isCollapsed ? "" : "flex-1"
            }`}
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-zinc-200 text-xs font-semibold text-zinc-800 dark:bg-zinc-800 dark:text-zinc-200">
              {user ? initials || <UserIcon className="h-4 w-4" /> : <UserIcon className="h-4 w-4" />}
            </div>
            {!isCollapsed && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-zinc-900 dark:text-zinc-100">
                  {userDisplay}
                </p>
                <p className="truncate font-mono text-[10px] text-zinc-500">
                  {user ? truncateId(user.id) : "Not configured"}
                </p>
              </div>
            )}
          </button>

          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
            title={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
            className="shrink-0 rounded-xl p-2 text-zinc-500 transition hover:bg-zinc-200/70 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
          >
            {theme === "dark" ? (
              <Sun className="h-4 w-4" />
            ) : (
              <Moon className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-zinc-200 transition-[width] duration-200 md:block dark:border-zinc-800/80 ${
          collapsed ? "w-16" : "w-68"
        }`}
      >
        {renderSidebarBody(collapsed)}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            onClick={onCloseMobile}
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            aria-hidden="true"
          />
          <aside className="relative z-10 h-full w-72 max-w-[85vw] border-r border-zinc-200 shadow-2xl dark:border-zinc-800">
            {renderSidebarBody(false)}
          </aside>
        </div>
      )}
    </>
  );
}
