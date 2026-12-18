import { FileSearch, GitBranch, Lightbulb, NotebookPen } from "lucide-react";

import { BrandLogo } from "../common/BrandLogo";

interface ChatEmptyStateProps {
  onSelectPrompt: (prompt: string) => void;
}

const SUGGESTED_PROMPTS = [
  {
    icon: Lightbulb,
    title: "Summarize project goals",
    prompt: "Outline the key milestones and design goals for our memory-centric AI workspace.",
  },
  {
    icon: FileSearch,
    title: "Prepare document questions",
    prompt: "What key facts and provenance details should we verify from my uploaded PDF?",
  },
  {
    icon: GitBranch,
    title: "Plan knowledge structure",
    prompt: "How should entities and temporal facts be structured across episodic and semantic memory?",
  },
  {
    icon: NotebookPen,
    title: "Capture a working note",
    prompt: "Record a note about our architecture constraints and PostgreSQL persistence setup.",
  },
];

export function ChatEmptyState({ onSelectPrompt }: ChatEmptyStateProps) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center justify-center px-4 py-8">
      <div className="mb-4 scale-125">
        <BrandLogo compact />
      </div>

      <h1 className="text-center text-2xl font-semibold tracking-tight text-zinc-900 sm:text-3xl dark:text-zinc-100">
        Welcome to Memory AI
      </h1>
      <p className="mt-2 max-w-xl text-center text-sm leading-relaxed text-zinc-600 dark:text-zinc-400">
        Persistent conversation history and traceable document ingestion powered by
        PostgreSQL. Start a thread below or attach TXT, PDF, and DOCX files to
        extract structured passages.
      </p>

      <div className="mt-8 grid w-full grid-cols-1 gap-2.5 sm:grid-cols-2">
        {SUGGESTED_PROMPTS.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.title}
              type="button"
              onClick={() => onSelectPrompt(item.prompt)}
              className="group flex items-start gap-3 rounded-2xl border border-zinc-200 bg-white/70 p-3.5 text-left transition hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900/50 dark:hover:border-zinc-700 dark:hover:bg-zinc-800/70"
            >
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-zinc-100 text-zinc-600 transition group-hover:text-emerald-500 dark:bg-zinc-800 dark:text-zinc-400">
                <Icon className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold text-zinc-900 dark:text-zinc-100">
                  {item.title}
                </p>
                <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
                  {item.prompt}
                </p>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
