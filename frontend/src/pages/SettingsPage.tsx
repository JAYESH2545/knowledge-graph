import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CircleAlert, Loader2, Moon, RefreshCw, Sun, UserRound } from "lucide-react";

import { DevUserOnboarding } from "../components/common/DevUserOnboarding";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { useApp } from "../contexts/AppContext";
import { useTheme } from "../contexts/ThemeContext";
import { getFriendlyErrorMessage } from "../services/apiClient";
import * as aiService from "../services/aiService";
import type { LocalAIStatus } from "../types/api";
import { truncateId } from "../utils/format";

export function SettingsPage() {
  const { user, switchDevUser } = useApp();
  const { theme, toggleTheme } = useTheme();
  const [userId, setUserId] = useState("");
  const [switching, setSwitching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [aiStatus, setAIStatus] = useState<LocalAIStatus | null>(null);
  const [aiStatusLoading, setAIStatusLoading] = useState(true);
  const [aiStatusError, setAIStatusError] = useState<string | null>(null);

  const loadAIStatus = useCallback(async () => {
    setAIStatusLoading(true);
    try {
      setAIStatus(await aiService.getLocalAIStatus());
      setAIStatusError(null);
    } catch (statusError) {
      setAIStatusError(getFriendlyErrorMessage(statusError));
    } finally {
      setAIStatusLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAIStatus();
    const intervalId = window.setInterval(() => void loadAIStatus(), 15000);
    return () => window.clearInterval(intervalId);
  }, [loadAIStatus]);

  const handleSwitch = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setSwitching(true);
    try {
      const switched = await switchDevUser(userId);
      setUserId("");
      setNotice(`Now using ${switched.display_name || switched.email || truncateId(switched.id)}.`);
    } catch (switchError) {
      setError(getFriendlyErrorMessage(switchError));
    } finally {
      setSwitching(false);
    }
  };

  return (
    <section className="h-full overflow-y-auto bg-zinc-50 px-4 py-6 sm:px-8 dark:bg-zinc-900">
      <div className="mx-auto max-w-3xl">
        <h1 className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">
          Settings
        </h1>
        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
          Development profile and appearance preferences.
        </p>

        <div className="mt-6 space-y-4">
          <section className="rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900/60">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-zinc-100 dark:bg-zinc-800">
                <UserRound className="h-4 w-4 text-zinc-600 dark:text-zinc-300" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                  Development profile
                </h2>
                <p className="text-xs text-zinc-500">
                  This profile scopes development data; it is not authentication.
                </p>
              </div>
            </div>

            {user ? (
              <dl className="mt-4 grid gap-3 border-t border-zinc-100 pt-4 text-sm dark:border-zinc-800 sm:grid-cols-2">
                <div>
                  <dt className="text-xs text-zinc-500">Display name</dt>
                  <dd className="mt-1 text-zinc-800 dark:text-zinc-200">
                    {user.display_name || "Not set"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-zinc-500">Email</dt>
                  <dd className="mt-1 text-zinc-800 dark:text-zinc-200">
                    {user.email || "Not set"}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-xs text-zinc-500">User ID</dt>
                  <dd className="mt-1 break-all font-mono text-xs text-zinc-700 dark:text-zinc-300">
                    {user.id}
                  </dd>
                </div>
              </dl>
            ) : (
              <div className="mt-4">
                <DevUserOnboarding />
              </div>
            )}

            {user && (
              <form onSubmit={(event) => void handleSwitch(event)} className="mt-4 border-t border-zinc-100 pt-4 dark:border-zinc-800">
                <label
                  htmlFor="switch-profile-id"
                  className="mb-1.5 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
                >
                  Switch to an existing development profile by UUID
                </label>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <input
                    id="switch-profile-id"
                    value={userId}
                    onChange={(event) => setUserId(event.target.value)}
                    required
                    placeholder="Existing user UUID"
                    className="min-w-0 flex-1 rounded-xl border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900 focus:border-emerald-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100"
                  />
                  <button
                    type="submit"
                    disabled={switching}
                    className="inline-flex items-center justify-center gap-2 rounded-xl bg-zinc-900 px-4 py-2 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-200"
                  >
                    {switching && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                    Switch profile
                  </button>
                </div>
                {error && <div className="mt-3"><ErrorBanner message={error} /></div>}
                {notice && <p role="status" className="mt-3 text-xs text-emerald-700 dark:text-emerald-400">{notice}</p>}
              </form>
            )}
          </section>

          <section className="rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900/60">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                  Local AI runtime
                </h2>
                <p className="mt-1 text-xs text-zinc-500">
                  All chat and embedding inference runs through Ollama on this computer.
                </p>
              </div>
              <button
                type="button"
                onClick={() => void loadAIStatus()}
                disabled={aiStatusLoading}
                aria-label="Refresh local AI status"
                className="rounded-lg border border-zinc-300 p-2 text-zinc-600 hover:bg-zinc-100 disabled:opacity-50 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
              >
                {aiStatusLoading
                  ? <Loader2 className="h-4 w-4 animate-spin" />
                  : <RefreshCw className="h-4 w-4" />}
              </button>
            </div>
            {aiStatusError ? (
              <p role="alert" className="mt-4 flex items-start gap-2 text-xs text-red-700 dark:text-red-300">
                <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" />
                {aiStatusError}
              </p>
            ) : aiStatus ? (
              <div className="mt-4 space-y-3 border-t border-zinc-100 pt-4 text-xs dark:border-zinc-800">
                <p className={aiStatus.ready ? "text-emerald-700 dark:text-emerald-400" : "text-amber-700 dark:text-amber-300"}>
                  {aiStatus.ready
                    ? `Local AI ready at ${aiStatus.base_url}`
                    : aiStatus.connected
                      ? "Ollama is running, but one or more required local models are missing."
                      : aiStatus.error || "Ollama is unavailable. Start the local Ollama service."}
                </p>
                <div className="grid gap-3 sm:grid-cols-2">
                  <ModelAvailability
                    label="Chat model"
                    model={aiStatus.chat_model}
                    available={aiStatus.chat_model_available}
                  />
                  <ModelAvailability
                    label="Embedding model"
                    model={aiStatus.embedding_model}
                    available={aiStatus.embedding_model_available}
                  />
                </div>
                {aiStatus.connected && aiStatus.error && (
                  <p className="text-amber-700 dark:text-amber-300">{aiStatus.error}</p>
                )}
              </div>
            ) : aiStatusLoading ? (
              <p className="mt-4 text-xs text-zinc-500">Checking local Ollama...</p>
            ) : (
              <p className="mt-4 text-xs text-amber-700 dark:text-amber-300">
                Local model status is unavailable.
              </p>
            )}
          </section>

          <section className="flex items-center justify-between gap-4 rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900/60">
            <div>
              <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                Appearance
              </h2>
              <p className="mt-1 text-xs text-zinc-500">
                Current theme: {theme}
              </p>
            </div>
            <button
              type="button"
              onClick={toggleTheme}
              className="inline-flex items-center gap-2 rounded-xl border border-zinc-300 px-3 py-2 text-xs font-medium text-zinc-700 hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-200 dark:hover:bg-zinc-800"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              Switch to {theme === "dark" ? "light" : "dark"} theme
            </button>
          </section>
        </div>
      </div>
    </section>
  );
}

function ModelAvailability({
  label,
  model,
  available,
}: {
  label: string;
  model: string;
  available: boolean;
}) {
  return (
    <div className="rounded-xl bg-zinc-50 p-3 dark:bg-zinc-800/60">
      <p className="text-zinc-500">{label}</p>
      <p className="mt-1 break-all font-mono text-zinc-800 dark:text-zinc-200">
        {model}
      </p>
      <p className={available ? "mt-1 text-emerald-700 dark:text-emerald-400" : "mt-1 text-amber-700 dark:text-amber-300"}>
        {available ? "Installed locally" : "Not installed"}
      </p>
    </div>
  );
}
