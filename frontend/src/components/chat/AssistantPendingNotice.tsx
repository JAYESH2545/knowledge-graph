import { Info } from "lucide-react";

interface AssistantPendingNoticeProps {
  message: string;
}

export function AssistantPendingNotice({ message }: AssistantPendingNoticeProps) {
  return (
    <div className="flex items-start gap-3 rounded-2xl border border-zinc-200 bg-zinc-50 px-4 py-3 text-xs leading-relaxed text-zinc-600 dark:border-zinc-800 dark:bg-zinc-800/40 dark:text-zinc-400">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
      <div className="min-w-0">
        <p className="font-medium text-zinc-800 dark:text-zinc-200">
          Assistant response generation not yet available
        </p>
        <p className="mt-0.5">{message}</p>
      </div>
    </div>
  );
}
