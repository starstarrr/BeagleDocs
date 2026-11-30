import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Download, Languages, Plus, Trash2, UserPlus, Users } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { setCompanionEnabled, useCompanionEnabled } from "../companion/prefs";
import { BeagleAvatar } from "../components/BeagleAvatar";
import { CalendarFeed, ConnectedEmail } from "../components/Integrations";
import { PageHeader } from "../components/ui";
import { api, del, patch, post } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useWorkspaceId, useWorkspaces } from "../lib/hooks";
import { t, useLanguage } from "../lib/i18n";
import type { Member, Workspace } from "../lib/types";


const PACKS = [
  { key: "student", label: "Student", hint: "Scholarships, co-op, courses, permits" },
  { key: "personal", label: "Personal", hint: "Bills, leases, insurance, government letters" },
  { key: "business", label: "Business", hint: "Contracts, renewals, compliance, team tasks" },
];

const PACK_LABEL: Record<string, string> = { student: "Student", personal: "Personal", business: "Business" };
const ROLE_LABEL: Record<string, string> = { owner: "Owner", editor: "Editor", viewer: "Viewer" };

function Language() {
  const { lang, setLang } = useLanguage();
  return (
    <section className="card space-y-3 p-5" aria-label={t("Language")}>
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Languages size={18} className="text-accent" /> {t("Language")}</h2>
      <p className="text-base text-ink-soft">{t("Interface, agent answers and reminder emails use this language. Documents always keep their original text; translations are shown next to it.")}</p>
      <div className="flex flex-wrap gap-2" role="radiogroup" aria-label={t("Language")}>
        {([["en", "English"], ["zh", "简体中文"]] as const).map(([code, name]) => (
          <button key={code} role="radio" aria-checked={lang === code} onClick={() => void setLang(code)}
            className={lang === code ? "btn btn-primary" : "btn btn-outline"}>{name}</button>
        ))}
      </div>
    </section>
  );
}

export function Settings() {
  const wsId = useWorkspaceId();
  const { data: workspaces } = useWorkspaces();
  const ws = workspaces?.find((w) => w.id === wsId);
  return (
    <div className="max-w-3xl space-y-8">
      <PageHeader title={t("Settings")} subtitle={ws ? t("{name} · {pack} workspace · you are {role}", { name: ws.name, pack: t(PACK_LABEL[ws.pack] ?? ws.pack), role: t(ROLE_LABEL[ws.role] ?? ws.role) }) : undefined} />
      <Language />
      <CompanionSetting />
      {ws && <ConnectedEmail ws={ws} />}
      {ws && <CalendarFeed ws={ws} />}
      <Reminders />
      {ws && <Sharing ws={ws} />}
      <NewWorkspace />
      <Account ws={ws} canDeleteWorkspace={(workspaces?.length ?? 0) > 1} />
    </div>
  );
}

function CompanionSetting() {
  const on = useCompanionEnabled();
  return (
    <section className="card space-y-3 p-5" aria-label={t("Beagle companion")}>
      <h2 className="flex items-center gap-2.5 text-[22px] font-medium tracking-tight"><BeagleAvatar size={24} /> {t("Beagle companion")}</h2>
      <p className="text-base text-ink-soft">{t("A small beagle in the corner that shows what the agent is doing. Click it to open the agent, drag it to the other corner, or double-click to pet it.")}</p>
      <label className="flex min-h-11 items-center gap-2 text-base">
        <input type="checkbox" role="switch" className="h-5 w-5 accent-[var(--accent)]" checked={on}
          onChange={(e) => setCompanionEnabled(e.target.checked)} />
        {t("Show the beagle companion")}
      </label>
    </section>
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
    setNote(r.sent ? t("Sent. Check your inbox.") : r.reason);
  }
  return (
    <section className="card space-y-4 p-5" aria-label={t("Reminder emails")}>
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Bell size={18} className="text-accent" /> {t("Reminder emails")}</h2>
      <p className="text-base text-ink-soft">{t("One email a morning, only when something is overdue, needs starting or is due this week.")}</p>
      <div className="flex flex-wrap items-center gap-4">
        <label className="flex min-h-11 items-center gap-2 text-base">
          <input type="checkbox" className="h-5 w-5 accent-[var(--accent)]" checked={data.reminders_enabled}
            onChange={(e) => void save({ ...data, reminders_enabled: e.target.checked })} />
          {t("Send me reminders")}
        </label>
        <label className="flex items-center gap-2 text-base">{t("After")}
          <select className="input w-auto" value={data.reminder_hour} disabled={!data.reminders_enabled}
            onChange={(e) => void save({ ...data, reminder_hour: Number(e.target.value) })}>
            {Array.from({ length: 24 }, (_, h) => <option key={h} value={h}>{`${String(h).padStart(2, "0")}:00`}</option>)}
          </select>
        </label>
        {!user?.is_demo && <button className="btn btn-outline" onClick={() => void test()}>{t("Send me today’s digest now")}</button>}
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
      setError(err instanceof Error ? err.message : t("Could not add member"));
    }
  }

  return (
    <section className="card space-y-4 p-5" aria-label={t("Sharing")}>
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Users size={18} className="text-accent" /> {t("Sharing")}</h2>
      <p className="text-sm text-ink-soft">{t("Editors can upload documents and approve actions. Viewers can read and ask the agent, but the agent cannot act for them.")}</p>
      <ul className="divide-y divide-line">
        {members?.map((m) => (
          <li key={m.user_id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
            <span className="flex-1">{m.is_you ? t("{name} (you)", { name: m.display_name }) : m.display_name}<span className="block text-xs text-ink-faint">{m.email}</span></span>
            {isOwner && m.role !== "owner" ? (
              <select className="input w-auto py-1 text-xs" value={m.role} aria-label={t("Role for {name}", { name: m.display_name })}
                onChange={async (e) => { await patch(`/workspaces/${ws.id}/members/${m.user_id}`, { role: e.target.value }); await refresh(); }}>
                <option value="editor">{t("Editor")}</option>
                <option value="viewer">{t("Viewer")}</option>
              </select>
            ) : <span className="rounded-full bg-sunk px-2 py-0.5 text-xs text-ink-soft">{t(ROLE_LABEL[m.role] ?? m.role)}</span>}
            {m.role !== "owner" && (isOwner || m.is_you) && (
              <button className="btn btn-ghost px-2" aria-label={m.is_you ? t("Leave workspace") : t("Remove {name}", { name: m.display_name })}
                onClick={async () => { if (confirm(m.is_you ? t("Leave this workspace?") : t("Remove {name}?", { name: m.display_name }))) { await del(`/workspaces/${ws.id}/members/${m.user_id}`); await refresh(); } }}>
                <Trash2 size={14} />
              </button>
            )}
          </li>
        ))}
      </ul>
      {isOwner && (
        <form onSubmit={add} className="flex flex-wrap gap-2">
          <label htmlFor="member-email" className="sr-only">{t("Email of an existing BeagleDocs account")}</label>
          <input id="member-email" className="input flex-1" type="email" required placeholder="classmate@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
          <select className="input w-auto" value={role} onChange={(e) => setRole(e.target.value as "editor" | "viewer")} aria-label={t("Role")}>
            <option value="viewer">{t("Viewer")}</option>
            <option value="editor">{t("Editor")}</option>
          </select>
          <button className="btn btn-primary"><UserPlus size={16} /> {t("Add")}</button>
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
    <section className="card space-y-4 p-5" aria-label={t("New workspace")}>
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Plus size={18} className="text-accent" /> {t("New workspace")}</h2>
      <p className="text-sm text-ink-soft">{t("One engine, separate spaces. Documents never cross workspaces.")}</p>
      <form onSubmit={create} className="space-y-3">
        <input className="input" required maxLength={120} placeholder={t("e.g. Apartment & bills")} value={name} onChange={(e) => setName(e.target.value)} aria-label={t("Workspace name")} />
        <div className="grid gap-2 sm:grid-cols-3" role="radiogroup" aria-label={t("Workspace type")}>
          {PACKS.map((p) => (
            <label key={p.key} className={`card cursor-pointer p-3 text-sm ${pack === p.key ? "border-accent" : ""}`}>
              <input type="radio" name="pack" className="sr-only" checked={pack === p.key} onChange={() => setPack(p.key)} />
              <b>{t(p.label)}</b><span className="block text-xs text-ink-faint">{t(p.hint)}</span>
            </label>
          ))}
        </div>
        <button className="btn btn-primary">{t("Create workspace")}</button>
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
    if (!confirm(t("Permanently delete your account, workspaces and documents? This cannot be undone."))) return;
    setError("");
    try {
      await api("/account", { method: "DELETE", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password }) });
      qc.clear();
      navigate("/");
      window.location.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Could not delete the account"));
    }
  }
  return (
    <section className="card space-y-4 p-5" aria-label={t("Your data")}>
      <h2 className="text-[22px] font-medium tracking-tight">{t("Your data")}</h2>
      <div className="flex flex-wrap items-center gap-3">
        <a className="btn btn-outline" href="/api/account/export"><Download size={16} /> {t("Export everything (JSON)")}</a>
        <Link className="text-sm text-accent underline-offset-2 hover:underline" to="/privacy">{t("How your data is handled")}</Link>
      </div>
      {ws?.role === "owner" && canDeleteWorkspace && (
        <div>
          <button className="btn btn-ghost text-danger" onClick={async () => {
            if (!confirm(t("Delete the workspace “{name}” and all its documents? This cannot be undone.", { name: ws.name }))) return;
            await del(`/workspaces/${ws.id}`);
            await qc.invalidateQueries({ queryKey: ["workspaces"] });
            navigate("/");
          }}><Trash2 size={16} /> {t("Delete this workspace")}</button>
        </div>
      )}
      <form onSubmit={deleteAccount} className="space-y-2 border-t border-line pt-4">
        <p className="text-sm text-ink-soft">{t("Deleting your account removes every workspace you own, their documents and stored files, and signs you out everywhere.")}</p>
        {!user?.is_demo && (
          <input className="input" type="password" required placeholder={t("Confirm with your password")} value={password}
            onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" aria-label={t("Password")} />
        )}
        {error && <p role="alert" className="text-sm text-danger">{error}</p>}
        <button className="btn btn-outline text-danger"><Trash2 size={16} /> {t("Delete my account")}</button>
      </form>
    </section>
  );
}
