import { Bot, Terminal, Wrench } from "lucide-react";

import type { MessageRead } from "../../types/api";
import { formatTimestamp } from "../../utils/format";

interface ChatMessageBubbleProps {
  message: MessageRead;
}

export function ChatMessageBubble({ message }: ChatMessageBubbleProps) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] sm:max-w-[75%]">
          <div className="rounded-2xl rounded-br-sm bg-zinc-900 px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap text-zinc-100 shadow-2xs dark:bg-zinc-800 dark:text-zinc-100">
            {message.content}
          </div>
          <p className="mt-1 text-right text-[11px] text-zinc-400 dark:text-zinc-500">
            {formatTimestamp(message.created_at)}
          </p>
        </div>
      </div>
    );
  }

  const roleConfig =
    message.role === "system"
      ? { label: "System", Icon: Terminal }
      : message.role === "tool"
        ? { label: "Tool", Icon: Wrench }
        : { label: "Memory AI", Icon: Bot };

  const Icon = roleConfig.Icon;

  return (
    <div className="flex items-start gap-3">
      <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-zinc-200 bg-zinc-100 text-emerald-600 dark:border-zinc-700 dark:bg-zinc-800 dark:text-emerald-400">
        <Icon className="h-4 w-4" />
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-zinc-800 dark:text-zinc-200">
            {roleConfig.label}
          </span>
          <span className="text-[11px] text-zinc-400 dark:text-zinc-500">
            {formatTimestamp(message.created_at)}
          </span>
        </div>
        <div className="mt-1 text-sm leading-relaxed whitespace-pre-wrap text-zinc-800 dark:text-zinc-200">
          {message.content}
        </div>
      </div>
    </div>
  );
}
