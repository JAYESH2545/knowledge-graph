import { useState, type KeyboardEvent } from "react";
import { Check, MessageSquare, Pencil, Trash2, X } from "lucide-react";

import type { ConversationRead } from "../../types/api";
import { formatRelativeDate } from "../../utils/format";

interface SidebarConversationItemProps {
  conversation: ConversationRead;
  active: boolean;
  onSelect: () => void;
  onRename: (title: string) => Promise<void>;
  onDelete: () => Promise<void>;
}

export function SidebarConversationItem({
  conversation,
  active,
  onSelect,
  onRename,
  onDelete,
}: SidebarConversationItemProps) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(conversation.title ?? "");
  const [busy, setBusy] = useState(false);

  const label = conversation.title?.trim() || "Untitled chat";

  const commitRename = async () => {
    const trimmed = draft.trim();
    if (!trimmed) {
      setEditing(false);
      setDraft(conversation.title ?? "");
      return;
    }
    setBusy(true);
    try {
      await onRename(trimmed);
      setEditing(false);
    } finally {
      setBusy(false);
    }
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter") {
      event.preventDefault();
      void commitRename();
    } else if (event.key === "Escape") {
      setEditing(false);
      setDraft(conversation.title ?? "");
    }
  };

  if (editing) {
    return (
      <div className="flex items-center gap-1 rounded-xl bg-zinc-200/80 px-2 py-1.5 dark:bg-zinc-800">
        <input
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={busy}
          autoFocus
          maxLength={255}
          aria-label="Conversation title"
          className="min-w-0 flex-1 bg-transparent text-xs text-zinc-900 focus:outline-none dark:text-zinc-100"
        />
        <button
          type="button"
          onClick={() => void commitRename()}
          disabled={busy}
          aria-label="Save title"
          className="rounded p-1 text-emerald-600 hover:bg-zinc-300/60 dark:text-emerald-400 dark:hover:bg-zinc-700"
        >
          <Check className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          onClick={() => {
            setEditing(false);
            setDraft(conversation.title ?? "");
          }}
          disabled={busy}
          aria-label="Cancel rename"
          className="rounded p-1 text-zinc-500 hover:bg-zinc-300/60 dark:hover:bg-zinc-700"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
    );
  }

  return (
    <div
      className={`group relative flex items-center gap-2 rounded-xl px-2.5 py-2 text-sm transition ${
        active
          ? "bg-zinc-200/80 text-zinc-950 dark:bg-zinc-800 dark:text-zinc-100"
          : "text-zinc-700 hover:bg-zinc-200/50 dark:text-zinc-300 dark:hover:bg-zinc-800/60"
      }`}
    >
      <button
        type="button"
        onClick={onSelect}
        className="flex min-w-0 flex-1 items-center gap-2.5 text-left"
      >
        <MessageSquare className="h-3.5 w-3.5 shrink-0 text-zinc-400" />
        <div className="min-w-0 flex-1">
          <p className="truncate text-[13px] font-medium leading-tight">{label}</p>
          <p className="mt-0.5 text-[11px] text-zinc-500 dark:text-zinc-500">
            {formatRelativeDate(conversation.updated_at)}
          </p>
        </div>
      </button>

      <div
        className={`flex shrink-0 items-center gap-0.5 transition-opacity ${
          active ? "opacity-100" : "opacity-0 group-hover:opacity-100 focus-within:opacity-100"
        }`}
      >
        <button
          type="button"
          onClick={() => {
            setDraft(conversation.title ?? "");
            setEditing(true);
          }}
          aria-label={`Rename ${label}`}
          className="rounded-lg p-1 text-zinc-500 hover:bg-zinc-300/60 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-700 dark:hover:text-zinc-100"
        >
          <Pencil className="h-3 w-3" />
        </button>
        <button
          type="button"
          onClick={() => {
            setBusy(true);
            void onDelete().finally(() => setBusy(false));
          }}
          disabled={busy}
          aria-label={`Delete ${label}`}
          className="rounded-lg p-1 text-zinc-500 hover:bg-red-500/15 hover:text-red-500 dark:text-zinc-400"
        >
          <Trash2 className="h-3 w-3" />
        </button>
      </div>
    </div>
  );
}
