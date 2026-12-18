interface BrandLogoProps {
  compact?: boolean;
}

export function BrandLogo({ compact = false }: BrandLogoProps) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-500/15 text-emerald-500 ring-1 ring-emerald-500/30">
        <svg
          viewBox="0 0 24 24"
          className="h-4.5 w-4.5"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="2.5" />
          <circle cx="5.5" cy="7" r="1.75" />
          <circle cx="18.5" cy="7" r="1.75" />
          <circle cx="12" cy="19" r="1.75" />
          <path d="M7.1 8.1 9.9 10.4" />
          <path d="M16.9 8.1 14.1 10.4" />
          <path d="M12 14.5v2.75" />
        </svg>
      </div>
      {!compact && (
        <span className="text-sm font-semibold tracking-tight text-zinc-900 dark:text-zinc-100">
          Memory AI
        </span>
      )}
    </div>
  );
}
