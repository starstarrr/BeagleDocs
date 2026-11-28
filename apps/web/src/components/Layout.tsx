import clsx from "clsx";
import { Bot, FileText, GanttChartSquare, Ghost, LayoutDashboard, LogOut, Moon, Network, Settings as SettingsIcon, Sun, UserRound, X } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { useApprovals, useDocuments, useMeta, useWorkspaceId, useWorkspaces } from "../lib/hooks";
import { applyTheme, initialTheme, type Theme } from "../lib/theme";
import { AgentPanel } from "./AgentPanel";

const NAV = [
  { to: "today", label: "Today", icon: LayoutDashboard },
  { to: "documents", label: "Documents", icon: FileText },
  { to: "timeline", label: "Timeline", icon: GanttChartSquare },
  { to: "graph", label: "Context graph", icon: Network },
  { to: "profile", label: "About me", icon: UserRound },
  { to: "settings", label: "Settings & sharing", icon: SettingsIcon },
];

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  useEffect(() => applyTheme(theme), [theme]);
  const next = theme === "haunted" ? "paper" : "haunted";
  return (
    <button className="btn btn-ghost" onClick={() => setTheme(next)} aria-label={`Switch to ${next} theme`}>
      {theme === "haunted" ? <Sun size={16} /> : <Moon size={16} />}
      <span className="hidden sm:inline">{theme === "haunted" ? "Daylight" : "Haunted"}</span>
    </button>
  );
}

export function Layout() {
  const wsId = useWorkspaceId();
  const { user, signOut } = useAuth();
  const { data: workspaces } = useWorkspaces();
  const { data: meta } = useMeta();
  const { data: approvals } = useApprovals(wsId);
  useDocuments(wsId); // keeps plan/graph fresh while documents are processed
  const navigate = useNavigate();
  const [agentOpen, setAgentOpen] = useState(() => window.innerWidth >= 1280);
  const ws = workspaces?.find((w) => w.id === wsId);
  const { pathname } = useLocation();
  useEffect(() => window.scrollTo({ top: 0 }), [pathname]);
  useEffect(() => {
    const open = () => setAgentOpen(true);
    window.addEventListener("pt:open-agent", open);
    return () => window.removeEventListener("pt:open-agent", open);
  }, []);

  return (
    <div className="relative flex min-h-full">
      <div className="fog" aria-hidden />
      <aside className="sticky top-0 z-10 hidden h-screen w-60 shrink-0 flex-col border-r border-line bg-sunk/60 p-4 backdrop-blur md:flex">
        <div className="mb-6 flex items-center gap-2 px-2">
          <Ghost className="ghost-float text-accent" size={22} aria-hidden />
          <span className="font-display text-xl">PaperTrail</span>
        </div>
        {workspaces && workspaces.length > 1 ? (
          <select className="input mb-4 text-sm" value={wsId} onChange={(e) => navigate(`/w/${e.target.value}/today`)} aria-label="Workspace">
            {workspaces.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
        ) : (
          <div className="mb-4 truncate px-2 text-sm text-ink-soft">{ws?.name}</div>
        )}
        <nav className="flex flex-col gap-1">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) => clsx("btn btn-ghost justify-start", isActive && "bg-accent-soft text-ink")}>
              <Icon size={16} aria-hidden /> {label}
            </NavLink>
          ))}
          <button className="btn btn-ghost justify-start" onClick={() => setAgentOpen((o) => !o)}>
            <Bot size={16} aria-hidden /> Agent
            {!!approvals?.length && <span className="ml-auto rounded-full bg-accent px-1.5 text-xs text-accent-ink">{approvals.length}</span>}
          </button>
        </nav>
        <div className="mt-auto space-y-2 text-xs text-ink-faint">
          {meta && (
            <div className="rounded-lg border border-line px-2 py-1.5" title="Compute engine and model provider">
              engine: <b className="text-ink-soft">{meta.engine === "cpp" ? "C++ ptcore" : "Python"}</b>
              <br />model: <b className="text-ink-soft">{meta.llm_provider}</b>
            </div>
          )}
          <div className="flex items-center justify-between">
            <span className="truncate">{user?.display_name}</span>
            <button className="btn btn-ghost px-2" onClick={async () => { await signOut(); navigate("/"); }} aria-label="Sign out">
              <LogOut size={14} />
            </button>
          </div>
        </div>
      </aside>

      <div className="relative z-[1] flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-line px-4 py-2 md:justify-end">
          <span className="font-display text-lg md:hidden">PaperTrail</span>
          <div className="flex items-center gap-1">
            {user?.is_demo && <span className="hidden rounded-full bg-accent-soft px-2 py-0.5 text-xs text-accent sm:inline">Demo workspace · resets in 24h</span>}
            <ThemeToggle />
            <button className="btn btn-outline" onClick={() => setAgentOpen((o) => !o)}>
              <Bot size={16} /> <span className="sm:hidden">Ask</span><span className="hidden sm:inline">Ask PaperTrail</span>
            </button>
          </div>
        </header>
        <nav className="flex gap-1 overflow-x-auto border-b border-line px-2 py-1 md:hidden">
          {NAV.map(({ to, label }) => (
            <NavLink key={to} to={to} className={({ isActive }) => clsx("btn btn-ghost whitespace-nowrap text-xs", isActive && "bg-accent-soft")}>{label}</NavLink>
          ))}
        </nav>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 md:px-8">
          <Outlet />
        </main>
      </div>

      {agentOpen && (
        <aside className="fixed inset-0 z-20 flex flex-col border-l border-line bg-elev xl:sticky xl:top-0 xl:h-screen xl:w-[420px] xl:shrink-0">
          <div className="flex items-center justify-between border-b border-line px-4 py-3">
            <div className="flex items-center gap-2 font-display text-lg"><Bot size={18} className="text-accent" /> Agent</div>
            <button className="btn btn-ghost px-2" onClick={() => setAgentOpen(false)} aria-label="Close agent"><X size={16} /></button>
          </div>
          <AgentPanel starterQuestions={ws?.starter_questions ?? []} />
        </aside>
      )}
    </div>
  );
}
