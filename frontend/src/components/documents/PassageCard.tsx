import { useState } from "react";
import { ChevronDown, ChevronUp, Hash } from "lucide-react";

import type { PassageRead } from "../../types/api";
import { truncateId } from "../../utils/format";

interface PassageCardProps {
  passage: PassageRead;
}

export function PassageCard({ passage }: PassageCardProps) {
  const [showMeta, setShowMeta] = useState(false);

  return (
    <article className="rounded-2xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900/60">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-100 pb-2.5 dark:border-zinc-800/80">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded-lg bg-zinc-100 px-2 py-0.5 text-xs font-semibold text-zinc-800 dark:bg-zinc-800 dark:text-zinc-200">
            <Hash className="h-3 w-3 text-emerald-500" />
            Chunk {passage.chunk_index}
          </span>
          {passage.page_number !== null && (
            <span className="rounded-lg bg-emerald-500/10 px-2 py-0.5 text-xs font-medium text-emerald-700 dark:text-emerald-300">
              Page {passage.page_number}
            </span>
          )}
          <span className="text-xs text-zinc-500">
            {passage.char_count} chars
          </span>
        </div>

        <div className="flex items-center gap-2 text-[11px] text-zinc-500">
          <span className="font-mono" title={passage.id}>
            {truncateId(passage.id)}
          </span>
          {passage.passage_metadata && (
            <button
              type="button"
              onClick={() => setShowMeta((prev) => !prev)}
              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-zinc-600 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
            >
              Metadata
              {showMeta ? (
                <ChevronUp className="h-3 w-3" />
              ) : (
                <ChevronDown className="h-3 w-3" />
              )}
            </button>
          )}
        </div>
      </div>

      <p className="mt-3 text-sm leading-relaxed whitespace-pre-wrap text-zinc-800 dark:text-zinc-200">
        {passage.text}
      </p>

      {showMeta && passage.passage_metadata && (
        <pre className="mt-3 overflow-x-auto rounded-xl border border-zinc-200 bg-zinc-50 p-3 font-mono text-[11px] text-zinc-700 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-300">
          {JSON.stringify(passage.passage_metadata, null, 2)}
        </pre>
      )}
    </article>
  );
}
