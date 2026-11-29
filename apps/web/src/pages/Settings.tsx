import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Download, Plus, Trash2, UserPlus, Users } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CalendarFeed, ConnectedEmail } from "../components/Integrations";
import { PageHeader } from "../components/ui";
import { api, del, patch, post } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useWorkspaceId, useWorkspaces } from "../lib/hooks";
import type { Member, Workspace } from "../lib/types";


const PACKS = [
  { key: "student", label: "Student", hint: "Scholarships, co-op, courses, permits" },
  { key: "personal", label: "Personal", hint: "Bills, leases, insurance, government letters" },
  { key: "business", label: "Business", hint: "Contracts, renewals, compliance, team tasks" },
];

export function Settings() {
  const wsId = useWorkspaceId();
  const { data: workspaces } = useWorkspaces();
  const ws = workspaces?.find((w) => w.id === wsId);
  return (
    <div className="max-w-3xl space-y-8">
      <PageHeader title="Settings" subtitle={ws ? `${ws.name} · ${ws.pack} workspace · you are ${ws.role}` : undefined} />
      {ws && <ConnectedEmail ws={ws} />}
      {ws && <CalendarFeed ws={ws} />}
      <Reminders />
      {ws && <Sharing ws={ws} />}
      <NewWorkspace />
      <Account ws={ws} canDeleteWorkspace={(workspaces?.length ?? 0) > 1} />
    </div>
  );
}

interface Prefs { reminders_enabled: boolean; reminder_hour: number }

function Reminders() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["notifications"], queryFn: () => api<Prefs>("/notifications") });
  const [note, setNote] = useState("");
  if (!data) return null;
  async function save(next: Prefs) {
    await api("/notifications", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(next) });
    await qc.invalidateQueries({ queryKey: ["notifications"] });
  }
  async function test() {
    setNote("");
    const r = await post<{ sent: boolean; reason: string }>("/notifications/test");
    setNote(r.sent ? "Sent. Check your inbox." : r.reason);
  }
  return (
    <section className="card space-y-4 p-5" aria-label="Reminder emails">
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Bell size={18} className="text-accent" /> Reminder emails</h2>
      <p className="text-base text-ink-soft">One email a morning, only when something is overdue, needs starting or is due this week.</p>
      <div className="flex flex-wrap items-center gap-4">
        <label className="flex min-h-11 items-center gap-2 text-base">
          <input type="checkbox" className="h-5 w-5 accent-[var(--accent)]" checked={data.reminders_enabled}
            onChange={(e) => void save({ ...data, reminders_enabled: e.target.checked })} />
          Send me reminders
        </label>
        <label className="flex items-center gap-2 text-base">After
          <select className="input w-auto" value={data.reminder_hour} disabled={!data.reminders_enabled}
            onChange={(e) => void save({ ...data, reminder_hour: Number(e.target.value) })}>
            {Array.from({ length: 24 }, (_, h) => <option key={h} value={h}>{`${String(h).padStart(2, "0")}:00`}</option>)}
          </select>
        </label>
        {!user?.is_demo && <button className="btn btn-outline" onClick={() => void test()}>Send me today’s digest now</button>}
      </div>
      {note && <p role="status" className="text-sm text-ink-soft">{note}</p>}
    </section>
  );
}

function Sharing({ ws }: { ws: Workspace }) {
  const qc = useQueryClient();
  const { data: members } = useQuery({ queryKey: ["members", ws.id], queryFn: () => api<Member[]>(`/workspaces/${ws.id}/members`) });
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"editor" | "viewer">("viewer");
  const [error, setError] = useState("");
  const isOwner = ws.role === "owner";
  const refresh = () => qc.invalidateQueries({ queryKey: ["members", ws.id] });

  async function add(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await post(`/workspaces/${ws.id}/members`, { email, role });
      setEmail("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add member");
    }
  }

  return (
    <section className="card space-y-4 p-5" aria-label="Sharing">
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Users size={18} className="text-accent" /> Sharing</h2>
      <p className="text-sm text-ink-soft">Editors can upload documents and approve actions. Viewers can read and ask the agent, but the agent cannot act for them.</p>
      <ul className="divide-y divide-line">
        {members?.map((m) => (
          <li key={m.user_id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
            <span className="flex-1">{m.display_name}{m.is_you && " (you)"}<span className="block text-xs text-ink-faint">{m.email}</span></span>
            {isOwner && m.role !== "owner" ? (
              <select className="input w-auto py-1 text-xs" value={m.role} aria-label={`Role for ${m.display_name}`}
                onChange={async (e) => { await patch(`/workspaces/${ws.id}/members/${m.user_id}`, { role: e.target.value }); await refresh(); }}>
                <option value="editor">Editor</option>
                <option value="viewer">Viewer</option>
              </select>
            ) : <span className="rounded-full bg-sunk px-2 py-0.5 text-xs capitalize text-ink-soft">{m.role}</span>}
            {m.role !== "owner" && (isOwner || m.is_you) && (
              <button className="btn btn-ghost px-2" aria-label={m.is_you ? "Leave workspace" : `Remove ${m.display_name}`}
                onClick={async () => { if (confirm(m.is_you ? "Leave this workspace?" : `Remove ${m.display_name}?`)) { await del(`/workspaces/${ws.id}/members/${m.user_id}`); await refresh(); } }}>
                <Trash2 size={14} />
              </button>
            )}
          </li>
        ))}
      </ul>
      {isOwner && (
        <form onSubmit={add} className="flex flex-wrap gap-2">
          <label htmlFor="member-email" className="sr-only">Email of an existing PaperTrail account</label>
          <input id="member-email" className="input flex-1" type="email" required placeholder="classmate@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
          <select className="input w-auto" value={role} onChange={(e) => setRole(e.target.value as "editor" | "viewer")} aria-label="Role">
            <option value="viewer">Viewer</option>
            <option value="editor">Editor</option>
          </select>
          <button className="btn btn-primary"><UserPlus size={16} /> Add</button>
        </form>
      )}
      {error && <p role="alert" className="text-sm text-danger">{error}</p>}
    </section>
  );
}

function NewWorkspace() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [pack, setPack] = useState("personal");
  async function create(e: FormEvent) {
    e.preventDefault();
    const ws = await post<Workspace>("/workspaces", { name, pack });
    await qc.invalidateQueries({ queryKey: ["workspaces"] });
    navigate(`/w/${ws.id}/documents`);
  }
  return (
    <section className="card space-y-4 p-5" aria-label="New workspace">
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Plus size={18} className="text-accent" /> New workspace</h2>
      <p className="text-sm text-ink-soft">One engine, separate spaces. Documents never cross workspaces.</p>
      <form onSubmit={create} className="space-y-3">
        <input className="input" required maxLength={120} placeholder="e.g. Apartment & bills" value={name} onChange={(e) => setName(e.target.value)} aria-label="Workspace name" />
        <div className="grid gap-2 sm:grid-cols-3" role="radiogroup" aria-label="Workspace type">
          {PACKS.map((p) => (
            <label key={p.key} className={`card cursor-pointer p-3 text-sm ${pack === p.key ? "border-accent" : ""}`}>
              <input type="radio" name="pack" className="sr-only" checked={pack === p.key} onChange={() => setPack(p.key)} />
              <b>{p.label}</b><span className="block text-xs text-ink-faint">{p.hint}</span>
            </label>
          ))}
        </div>
        <button className="btn btn-primary">Create workspace</button>
      </form>
    </section>
  );
}

function Account({ ws, canDeleteWorkspace }: { ws?: Workspace; canDeleteWorkspace: boolean }) {
  const { user } = useAuth();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  async function deleteAccount(e: FormEvent) {
    e.preventDefault();
    if (!confirm("Permanently delete your account, workspaces and documents? This cannot be undone.")) return;
    setError("");
    try {
      await api("/account", { method: "DELETE", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password }) });
      qc.clear();
      navigate("/");
      window.location.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the account");
    }
  }
  return (
    <section className="card space-y-4 p-5" aria-label="Your data">
      <h2 className="text-[22px] font-medium tracking-tight">Your data</h2>
      <div className="flex flex-wrap items-center gap-3">
        <a className="btn btn-outline" href="/api/account/export"><Download size={16} /> Export everything (JSON)</a>
        <Link className="text-sm text-accent underline-offset-2 hover:underline" to="/privacy">How your data is handled</Link>
      </div>
      {ws?.role === "owner" && canDeleteWorkspace && (
        <div>
          <button className="btn btn-ghost text-danger" onClick={async () => {
            if (!confirm(`Delete the workspace “${ws.name}” and all its documents? This cannot be undone.`)) return;
            await del(`/workspaces/${ws.id}`);
            await qc.invalidateQueries({ queryKey: ["workspaces"] });
            navigate("/");
          }}><Trash2 size={16} /> Delete this workspace</button>
        </div>
      )}
      <form onSubmit={deleteAccount} className="space-y-2 border-t border-line pt-4">
        <p className="text-sm text-ink-soft">Deleting your account removes every workspace you own, their documents and stored files, and signs you out everywhere.</p>
        {!user?.is_demo && (
          <input className="input" type="password" required placeholder="Confirm with your password" value={password}
            onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" aria-label="Password" />
        )}
        {error && <p role="alert" className="text-sm text-danger">{error}</p>}
        <button className="btn btn-outline text-danger"><Trash2 size={16} /> Delete my account</button>
      </form>
    </section>
  );
}
