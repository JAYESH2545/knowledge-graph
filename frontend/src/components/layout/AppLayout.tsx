import { useState } from "react";
import { Menu, SquarePen } from "lucide-react";
import { Outlet, useNavigate } from "react-router-dom";

import { BrandLogo } from "../common/BrandLogo";
import { Sidebar } from "../sidebar/Sidebar";

export function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-white text-zinc-900 dark:bg-zinc-900 dark:text-zinc-100">
      <Sidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((prev) => !prev)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile Top Header */}
        <header className="flex h-14 shrink-0 items-center justify-between border-b border-zinc-200 bg-white/90 px-3 backdrop-blur-sm md:hidden dark:border-zinc-800 dark:bg-zinc-900/90">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open sidebar"
            className="rounded-xl p-2 text-zinc-600 hover:bg-zinc-100 dark:text-zinc-300 dark:hover:bg-zinc-800"
          >
            <Menu className="h-5 w-5" />
          </button>

          <BrandLogo />

          <button
            type="button"
            onClick={() => navigate("/")}
            aria-label="New Chat"
            className="rounded-xl p-2 text-zinc-600 hover:bg-zinc-100 dark:text-zinc-300 dark:hover:bg-zinc-800"
          >
            <SquarePen className="h-5 w-5" />
          </button>
        </header>

        <main className="min-h-0 min-w-0 flex-1">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
