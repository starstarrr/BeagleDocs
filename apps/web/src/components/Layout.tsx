import clsx from "clsx";
import { Bot, FileText, GanttChartSquare, LayoutDashboard, LogOut, Moon, Network, Settings as SettingsIcon, Sun, Tags, UserRound, X } from "lucide-react";
import { lazy, Suspense, useEffect, useState, useSyncExternalStore } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useCompanionEnabled } from "../companion/prefs";
import { useAuth } from "../lib/auth";
import { useCategoryFilter, visibleConflicts } from "../lib/categories";
import { useApprovals, useDocuments, useMeta, usePlan, useWorkspaceId, useWorkspaces } from "../lib/hooks";
import { LanguageToggle, t } from "../lib/i18n";
import { applyTheme, initialTheme, type Theme } from "../lib/theme";
import { AgentPanel } from "./AgentPanel";
import { BeagleAvatar } from "./BeagleAvatar";

// Loaded after the first paint so it never delays the Today page (spec beagle-companion, Req 4.5).
const Companion = lazy(() => import("./Companion"));

const WIDE = "(min-width: 1280px)";
function useWide(): boolean {
  return useSyncExternalStore(
    (fn) => {
      const mq = window.matchMedia?.(WIDE);
      mq?.addEventListener("change", fn);
      return () => mq?.removeEventListener("change", fn);
    },
    () => window.matchMedia?.(WIDE).matches ?? true,
    () => true,
  );
}

const NAV = [
  { to: "today", label: "Today", icon: LayoutDashboard },
  { to: "documents", label: "Documents", icon: FileText },
  { to: "categories", label: "Categories", icon: Tags },
  { to: "timeline", label: "Timeline", icon: GanttChartSquare },
  { to: "graph", label: "Connections", icon: Network },
  { to: "profile", label: "About me", icon: UserRound },
  { to: "settings", label: "Settings", icon: SettingsIcon },
];

export function Logo({ to = "/" }: { to?: string }) {
  return (
    <Link to={to} className="inline-flex items-center gap-2.5" aria-label="BeagleDocs home">
      <img className="mark" src="/brand/mark.webp" width={28} height={28} alt="" aria-hidden />
      <span className="font-display text-[20px] tracking-tight">BeagleDocs</span>
    </Link>
  );
}

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  useEffect(() => {
    applyTheme(theme);
  }, [theme]);
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button className="btn btn-ghost" onClick={() => setTheme(next)} aria-label={next === "dark" ? t("Switch to dark theme") : t("Switch to light theme")}>
      {theme === "dark" ? <Sun size={16} aria-hidden /> : <Moon size={16} aria-hidden />}
      <span className="hidden sm:inline">{theme === "dark" ? t("Light") : t("Dark")}</span>
    </button>
  );
}

export function Layout() {
  const wsId = useWorkspaceId();
  const { user, signOut } = useAuth();
  const { data: workspaces } = useWorkspaces();
  const { data: meta } = useMeta();
  const { data: approvals } = useApprovals(wsId);
  useDocuments(wsId); // keeps plan, graph and digest fresh while documents are processed
  const { data: plan } = usePlan(wsId); // follows the category filter, so the beagle only warns about what you chose
  const [categoryFilter] = useCategoryFilter(wsId);
  const companionOn = useCompanionEnabled();
  const wide = useWide();
  const navigate = useNavigate();
  const [agentOpen, setAgentOpen] = useState(() => window.innerWidth >= 1280);
  const ws = workspaces?.find((w) => w.id === wsId);
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [pathname]);
  useEffect(() => {
    const open = () => setAgentOpen(true);
    window.addEventListener("pt:open-agent", open);
    return () => window.removeEventListener("pt:open-agent", open);
  }, []);

  return (
    <div className="flex min-h-full">
      <aside className="sticky top-0 z-10 hidden h-screen w-64 shrink-0 flex-col border-r border-line bg-bg px-4 py-5 md:flex">
        <div className="mb-8 px-2"><Logo to={`/w/${wsId}/today`} /></div>
        {workspaces && workspaces.length > 1 ? (
          <label className="mb-5 block px-2">
            <span className="label">{t("Workspace")}</span>
            <select className="input mt-1.5 text-sm" value={wsId} onChange={(e) => navigate(`/w/${e.target.value}/today`)}>
              {workspaces.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
            </select>
          </label>
        ) : (
          <div className="mb-5 px-2">
            <div className="label">{t("Workspace")}</div>
            <div className="mt-0.5 truncate text-[15px] font-medium">{ws?.name}</div>
          </div>
        )}
        <nav className="flex flex-col gap-0.5" aria-label="Main">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to}
              className={({ isActive }) => clsx(
                "flex min-h-10 items-center gap-3 rounded-[10px] px-3 text-[15px] font-medium transition-colors",
                isActive ? "bg-elev text-ink shadow-[inset_0_0_0_1px_var(--line)]" : "text-ink-soft hover:bg-sunk hover:text-ink",
              )}>
              <Icon size={17} strokeWidth={1.75} aria-hidden /> {t(label)}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto space-y-3">
          {meta && (
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5 rounded-[12px] border border-line px-3 py-2.5 text-xs">
              <dt className="text-ink-faint">{t("Engine")}</dt>
              <dd className="mono text-ink-soft">{meta.engine === "cpp" ? "C++ ptcore" : "Python"}</dd>
              <dt className="text-ink-faint">{t("Model")}</dt>
              <dd className="mono text-ink-soft">{meta.llm_provider}</dd>
            </dl>
          )}
          <div className="flex items-center justify-between px-1">
            <span className="truncate text-sm text-ink-soft">{user?.display_name}</span>
            <button className="btn btn-ghost px-2" onClick={async () => { await signOut(); navigate("/"); }} aria-label={t("Sign out")}>
              <LogOut size={16} aria-hidden />
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-[9] flex h-16 items-center justify-between border-b border-line bg-bg px-4 md:justify-end md:px-8">
          <span className="md:hidden"><Logo to={`/w/${wsId}/today`} /></span>
          <div className="flex items-center gap-1.5">
            {user?.is_demo && <span className="hidden whitespace-nowrap rounded-full border border-line px-3 py-1 text-xs text-ink-faint lg:inline">{t("Demo workspace, deleted after 24 hours")}</span>}
            <LanguageToggle />
            <ThemeToggle />
            <button className="btn btn-outline" onClick={() => setAgentOpen((o) => !o)} aria-expanded={agentOpen}>
              <Bot size={16} aria-hidden />
              <span className="sm:hidden">{t("Ask")}</span><span className="hidden sm:inline">{t("Ask the agent")}</span>
              {!!approvals?.length && <span className="mono rounded-full bg-accent px-1.5 text-xs leading-5 text-accent-ink">{approvals.length}</span>}
            </button>
          </div>
        </header>
        <nav className="flex gap-1 overflow-x-auto border-b border-line px-2 py-1.5 md:hidden" aria-label="Main">
          {NAV.map(({ to, label }) => (
            <NavLink key={to} to={to} className={({ isActive }) => clsx("flex min-h-10 items-center whitespace-nowrap rounded-[10px] px-3 text-sm font-medium", isActive ? "bg-elev text-ink" : "text-ink-soft")}>{t(label)}</NavLink>
          ))}
        </nav>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 md:px-10 md:py-10">
          <Outlet />
        </main>
      </div>

      {agentOpen && (
        <aside className="fixed inset-0 z-20 flex flex-col border-l border-line bg-elev xl:sticky xl:top-0 xl:h-screen xl:w-[440px] xl:shrink-0" aria-label={t("Agent")}>
          <div className="flex h-16 items-center justify-between border-b border-line px-5">
            <div className="flex items-center gap-2.5 text-[17px] font-medium"><BeagleAvatar size={28} /> {t("Agent")}</div>
            <button className="btn btn-ghost px-2" onClick={() => setAgentOpen(false)} aria-label={t("Close agent")}><X size={18} aria-hidden /></button>
          </div>
          <AgentPanel starterQuestions={ws?.starter_questions ?? []} />
        </aside>
      )}

      {/* Req 3.8: never over the agent input; beside the panel on wide screens. */}
      {companionOn && (!agentOpen || wide) && (
        <Suspense fallback={null}>
          <Companion conflicts={visibleConflicts(plan?.conflicts ?? [], categoryFilter)} onToggle={() => setAgentOpen((o) => !o)} besidePanel={agentOpen && wide} />
        </Suspense>
      )}
    </div>
  );
}
