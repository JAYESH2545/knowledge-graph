import { useEffect, useRef, type ChangeEvent, type KeyboardEvent } from "react";
import { ArrowUp, FileText, Loader2, Paperclip, X } from "lucide-react";

import { formatBytes } from "../../utils/format";

interface MessageComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  attachedFile: File | null;
  onSelectFile: (file: File | null) => void;
  sending: boolean;
  uploadProgress: number | null;
  disabled?: boolean;
  placeholder?: string;
}

export function MessageComposer({
  value,
  onChange,
  onSend,
  attachedFile,
  onSelectFile,
  sending,
  uploadProgress,
  disabled = false,
  placeholder = "Message Memory AI...",
}: MessageComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 192)}px`;
  }, [value]);

  const canSend =
    !disabled && !sending && (value.trim().length > 0 || attachedFile !== null);

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.nativeEvent.isComposing) return;
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (canSend) {
        onSend();
      }
    }
  };

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] ?? null;
    onSelectFile(file);
    event.target.value = "";
  };

  return (
    <div className="mx-auto w-full max-w-3xl">
      <div className="rounded-2xl border border-zinc-200 bg-white shadow-sm transition focus-within:border-zinc-400 dark:border-zinc-700/80 dark:bg-zinc-800/75 dark:focus-within:border-zinc-600">
        {attachedFile && (
          <div className="border-b border-zinc-200 px-3.5 py-2.5 dark:border-zinc-700/70">
            <div className="inline-flex max-w-full items-center gap-2 rounded-xl border border-zinc-200 bg-zinc-50 px-2.5 py-1.5 text-xs dark:border-zinc-700 dark:bg-zinc-900/70">
              <FileText className="h-3.5 w-3.5 shrink-0 text-emerald-500" />
              <span className="truncate font-medium text-zinc-800 dark:text-zinc-200">
                {attachedFile.name}
              </span>
              <span className="shrink-0 text-zinc-500">
                {formatBytes(attachedFile.size)}
              </span>
              {!sending && (
                <button
                  type="button"
                  onClick={() => onSelectFile(null)}
                  aria-label="Remove attachment"
                  className="rounded p-0.5 text-zinc-400 hover:bg-zinc-200 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
            {uploadProgress !== null && (
              <div className="mt-2 h-1 w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-700">
                <div
                  className="h-full bg-emerald-500 transition-[width] duration-150"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            )}
          </div>
        )}

        <div className="flex items-end gap-2 p-2.5 sm:p-3">
          <input
            ref={fileInputRef}
            type="file"
            accept=".txt,.pdf,.docx"
            onChange={handleFileChange}
            className="hidden"
            aria-hidden="true"
          />

          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || sending}
            aria-label="Attach TXT, PDF, or DOCX file"
            title="Attach TXT, PDF, or DOCX file"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-zinc-500 transition hover:bg-zinc-100 hover:text-zinc-900 disabled:cursor-not-allowed disabled:opacity-50 dark:text-zinc-400 dark:hover:bg-zinc-700/70 dark:hover:text-zinc-100"
          >
            <Paperclip className="h-4.5 w-4.5" />
          </button>

          <textarea
            ref={textareaRef}
            rows={1}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled || sending}
            placeholder={placeholder}
            aria-label="Message input"
            className="max-h-48 min-h-[36px] flex-1 resize-none bg-transparent py-1.5 text-sm leading-6 text-zinc-900 placeholder:text-zinc-400 focus:outline-none disabled:cursor-not-allowed disabled:opacity-60 dark:text-zinc-100 dark:placeholder:text-zinc-500"
          />

          <button
            type="button"
            onClick={onSend}
            disabled={!canSend}
            aria-label="Send message"
            title="Send message"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-900 text-white transition hover:bg-zinc-700 disabled:cursor-not-allowed disabled:bg-zinc-200 disabled:text-zinc-400 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300 dark:disabled:bg-zinc-700 dark:disabled:text-zinc-500"
          >
            {sending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <ArrowUp className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      <p className="mt-2 text-center text-[11px] text-zinc-500">
        Enter to send · Shift+Enter for newline · Attach TXT, PDF, or DOCX (max 10 MiB) to ingest
      </p>
    </div>
  );
}
