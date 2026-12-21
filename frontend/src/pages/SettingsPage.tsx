import { useState, type FormEvent } from "react";
import { Check, Loader2, Moon, RefreshCw, Sun } from "lucide-react";

import { ErrorBanner } from "../components/common/ErrorBanner";
import { useApp } from "../contexts/AppContext";
import { useTheme } from "../contexts/ThemeContext";
import { getFriendlyErrorMessage } from "../services/apiClient";

export function SettingsPage() {
  const { user, switchDevUser } = useApp();
  const { theme, toggleTheme } = useTheme();
  const [profileId, setProfileId] = useState("");
  const [switching, setSwitching] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSwitch = async (event: FormEvent) => {
    event.preventDefault();
    if (!profileId.trim()) return;
    setSwitching(true); setError(null); setSuccess(null);
    try {
      const profile = await switchDevUser(profileId);
      setProfileId("");
      setSuccess(`Switched to ${profile.display_name || profile.email || "development profile"}.`);
    } catch (err) {
      setError(getFriendlyErrorMessage(err));
    } finally { setSwitching(false); }
  };

  return (
    <div className="h-full overflow-y-auto bg-white dark:bg-zinc-900"><div className="mx-auto w-full max-w-2xl px-4 py-6 sm:px-6 sm:py-8">
      <h1 className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">Settings</h1>
      <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">Development workspace preferences and local profile selection.</p>
      <section className="mt-7 rounded-2xl border border-zinc-200 p-5 dark:border-zinc-800">
        <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">Development profile</h2>
        <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">Profiles scope data ownership during development only. They are not a secure login or authentication system.</p>
        <dl className="mt-4 space-y-2 rounded-xl bg-zinc-50 p-3 text-sm dark:bg-zinc-800/50"><div><dt className="text-xs text-zinc-500">Name</dt><dd className="text-zinc-900 dark:text-zinc-100">{user?.display_name || "Not set"}</dd></div><div><dt className="text-xs text-zinc-500">Email</dt><dd className="text-zinc-900 dark:text-zinc-100">{user?.email || "Not set"}</dd></div><div><dt className="text-xs text-zinc-500">Profile UUID</dt><dd className="break-all font-mono text-xs text-zinc-700 dark:text-zinc-300">{user?.id}</dd></div></dl>
        {error && <div className="mt-4"><ErrorBanner message={error} onDismiss={() => setError(null)} /></div>}
        {success && <div className="mt-4 flex items-center gap-2 rounded-xl bg-emerald-500/10 px-3 py-2 text-sm text-emerald-700 dark:text-emerald-300"><Check className="h-4 w-4" />{success}</div>}
        <form onSubmit={handleSwitch} className="mt-5"><label htmlFor="switch-profile-id" className="mb-1 block text-xs font-medium text-zinc-700 dark:text-zinc-300">Switch to existing profile UUID</label><div className="flex gap-2"><input id="switch-profile-id" value={profileId} onChange={(event) => setProfileId(event.target.value)} placeholder="00000000-0000-0000-0000-000000000000" className="min-w-0 flex-1 rounded-xl border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900 dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100" /><button type="submit" disabled={switching || !profileId.trim()} className="inline-flex items-center gap-2 rounded-xl bg-zinc-900 px-3 py-2 text-xs font-medium text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900">{switching ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />} Switch</button></div></form>
      </section>
      <section className="mt-5 rounded-2xl border border-zinc-200 p-5 dark:border-zinc-800"><h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">Appearance</h2><button type="button" onClick={toggleTheme} className="mt-4 inline-flex items-center gap-2 rounded-xl border border-zinc-300 px-3 py-2 text-sm text-zinc-700 hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-200 dark:hover:bg-zinc-800">{theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />} Use {theme === "dark" ? "light" : "dark"} theme</button></section>
    </div></div>
  );
}
