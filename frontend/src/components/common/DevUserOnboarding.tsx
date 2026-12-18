import { useState, type FormEvent } from "react";
import { KeyRound, Loader2, UserPlus } from "lucide-react";

import { useApp } from "../../contexts/AppContext";
import { getFriendlyErrorMessage } from "../../services/apiClient";
import { BrandLogo } from "./BrandLogo";
import { ErrorBanner } from "./ErrorBanner";

export function DevUserOnboarding() {
  const { createDevUser, switchDevUser, userError, retryLoadUser } = useApp();
  const [mode, setMode] = useState<"create" | "existing">("create");
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [existingId, setExistingId] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    setSubmitting(true);
    try {
      if (mode === "create") {
        await createDevUser({
          display_name: displayName.trim() || null,
          email: email.trim() || null,
        });
      } else {
        if (!existingId.trim()) {
          setFormError("Please enter an existing user UUID.");
          setSubmitting(false);
          return;
        }
        await switchDevUser(existingId);
      }
    } catch (err) {
      setFormError(getFriendlyErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-full items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-md rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm dark:border-zinc-800 dark:bg-zinc-900/90">
        <div className="mb-5 flex items-center justify-between">
          <BrandLogo />
          <span className="rounded-full border border-zinc-200 bg-zinc-100 px-2.5 py-0.5 text-[11px] font-medium text-zinc-600 dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-300">
            Development Mode
          </span>
        </div>

        <h1 className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
          Set up your development profile
        </h1>
        <p className="mt-1.5 text-sm text-zinc-600 dark:text-zinc-400">
          Memory AI creates a persistent user record in PostgreSQL via{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-xs dark:bg-zinc-800">
            POST /users
          </code>{" "}
          and stores the returned ID locally. This scopes ownership during
          development and does not provide authentication.
        </p>

        {(formError || userError) && (
          <div className="mt-4">
            <ErrorBanner
              message={formError ?? userError ?? ""}
              onRetry={userError && !formError ? () => void retryLoadUser() : undefined}
              onDismiss={() => setFormError(null)}
            />
          </div>
        )}

        <div className="mt-5 grid grid-cols-2 gap-1 rounded-xl bg-zinc-100 p-1 dark:bg-zinc-800/80">
          <button
            type="button"
            onClick={() => {
              setMode("create");
              setFormError(null);
            }}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              mode === "create"
                ? "bg-white text-zinc-900 shadow-xs dark:bg-zinc-700 dark:text-zinc-100"
                : "text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-200"
            }`}
          >
            <UserPlus className="h-3.5 w-3.5" />
            Create Profile
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("existing");
              setFormError(null);
            }}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              mode === "existing"
                ? "bg-white text-zinc-900 shadow-xs dark:bg-zinc-700 dark:text-zinc-100"
                : "text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-200"
            }`}
          >
            <KeyRound className="h-3.5 w-3.5" />
            Use Existing ID
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
          {mode === "create" ? (
            <>
              <div>
                <label
                  htmlFor="dev-display-name"
                  className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
                >
                  Display name <span className="text-zinc-400">(optional)</span>
                </label>
                <input
                  id="dev-display-name"
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="e.g. Alex Rivera"
                  maxLength={150}
                  className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
                />
              </div>
              <div>
                <label
                  htmlFor="dev-email"
                  className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
                >
                  Email <span className="text-zinc-400">(optional)</span>
                </label>
                <input
                  id="dev-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="alex@example.com"
                  maxLength={320}
                  className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
                />
              </div>
            </>
          ) : (
            <div>
              <label
                htmlFor="existing-user-id"
                className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                Existing User UUID
              </label>
              <input
                id="existing-user-id"
                type="text"
                value={existingId}
                onChange={(e) => setExistingId(e.target.value)}
                placeholder="00000000-0000-0000-0000-000000000000"
                className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-zinc-900 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-200"
          >
            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
            {mode === "create"
              ? "Create Development Profile"
              : "Load Development Profile"}
          </button>
        </form>
      </div>
    </div>
  );
}
