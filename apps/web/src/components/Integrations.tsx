import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarPlus, Check, Copy, Mail, RefreshCw, Trash2 } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { api, del, patch, post } from "../lib/api";
import { useMeta } from "../lib/hooks";
import { getLang, locale, t } from "../lib/i18n";
import type { Workspace } from "../lib/types";

interface Connection {
  id: string;
  provider: string;
  account_email: string;
  query: string;
  status: "active" | "error";
  last_error: string | null;
  last_sync_at: string | null;
  imported_count: number;
  mine: boolean;
}

const CONNECT_NOTICE: Record<string, { text: string; tone: "ok" | "warn" }> = {
  google: { text: "Gmail connected. Matching emails are being imported now and will show up in Documents in a minute or two.", tone: "ok" },
  cancelled: { text: "Gmail was not connected. Nothing was shared.", tone: "warn" },
  scope: { text: "BeagleDocs needs read access to Gmail to import. Try again and keep the Gmail box ticked.", tone: "warn" },
  error: { text: "Gmail could not be connected. Try again.", tone: "warn" },
};

function when(iso: string | null): string {
  if (!iso) return t("not yet");
  return new Date(iso).toLocaleString(locale(), { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
}

export function ConnectedEmail({ ws }: { ws: Workspace }) {
  const qc = useQueryClient();
  const { data: meta } = useMeta();
  const [params, setParams] = useSearchParams();
  const canWrite = ws.role !== "viewer";
  const key = ["connections", ws.id];
  const { data: connections } = useQuery({
    queryKey: key,
    queryFn: () => api<Connection[]>(`/workspaces/${ws.id}/connections`),
    refetchInterval: 15_000,
  });
  const [error, setError] = useState("");
  const notice = CONNECT_NOTICE[params.get("connected") ?? ""];
  useEffect(() => {
    if (notice) document.getElementById("email")?.scrollIntoView({ block: "start" });
  }, [notice]);
  const refresh = async () => {
    await qc.invalidateQueries({ queryKey: key });
    await qc.invalidateQueries({ queryKey: ["documents", ws.id] });
  };

  async function connect() {
    setError("");
    try {
      await api("/auth/me"); // renews an expired session before leaving for Google
      window.location.assign(`/api/workspaces/${ws.id}/connections/google/start`);
    } catch {
      setError(t("Sign in again, then connect Gmail."));
    }
  }

  async function run(action: () => Promise<unknown>) {
    setError("");
    try {
      await action();
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Something went wrong"));
    }
  }

  return (
    <section id="email" className="card scroll-mt-24 space-y-4 p-5" aria-label={t("Connected email")}>
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Mail size={18} className="text-accent" aria-hidden /> {t("Connected email")}</h2>
      <p className="text-base text-ink-soft">
        {t("Import deadline emails and their PDF or Word attachments from Gmail. Read-only: BeagleDocs never sends, deletes or labels mail, and only reads emails that match your filter.")}
      </p>
      {notice && (
        <div role="status" className={`flex items-start justify-between gap-3 rounded-[12px] px-4 py-3 text-sm ${notice.tone === "ok" ? "bg-ok-soft text-ok" : "bg-warn-soft text-warn"}`}>
          <span>{t(notice.text)}</span>
          <button className="text-sm underline" onClick={() => { params.delete("connected"); setParams(params, { replace: true }); }}>{t("Dismiss")}</button>
        </div>
      )}

      {connections?.length ? (
        <ul className="divide-y divide-line">
          {connections.map((c) => (
            <ConnectionRow key={c.id} c={c} canManage={canWrite && (c.mine || ws.role === "owner")} canSync={canWrite}
              onSync={() => run(() => post(`/workspaces/${ws.id}/connections/${c.id}/sync`))}
              onSave={(query) => run(() => patch(`/workspaces/${ws.id}/connections/${c.id}`, { query }))}
              onDisconnect={() => {
                if (confirm(t("Disconnect {email}? BeagleDocs's access is revoked at Google. Documents already imported stay.", { email: c.account_email }))) {
                  void run(() => del(`/workspaces/${ws.id}/connections/${c.id}`));
                }
              }}
              onReconnect={() => void connect()} />
          ))}
        </ul>
      ) : null}

      {meta && !meta.gmail_available ? (
        <p className="text-sm text-ink-faint">{t("Gmail import is not set up on this server yet.")}</p>
      ) : canWrite ? (
        <button className={connections?.length ? "btn btn-outline" : "btn btn-primary"} onClick={() => void connect()}>
          <Mail size={16} aria-hidden /> {connections?.length ? t("Connect another Gmail account") : t("Connect Gmail")}
        </button>
      ) : (
        <p className="text-sm text-ink-faint">{t("Viewers cannot connect email to this workspace.")}</p>
      )}
      {error && <p role="alert" className="text-sm text-danger">{error}</p>}
    </section>
  );
}

function ConnectionRow({ c, canManage, canSync, onSync, onSave, onDisconnect, onReconnect }: {
  c: Connection;
  canManage: boolean;
  canSync: boolean;
  onSync: () => void;
  onSave: (query: string) => void;
  onDisconnect: () => void;
  onReconnect: () => void;
}) {
  const [query, setQuery] = useState(c.query);
  const [editing, setEditing] = useState(false);
  function save(e: FormEvent) {
    e.preventDefault();
    onSave(query.trim());
    setEditing(false);
  }
  return (
    <li className="space-y-2 py-3">
      <div className="flex items-start justify-between gap-3">
        <span className="min-w-0 flex-1">
          <span className="block truncate text-base font-medium">{c.account_email}</span>
          <span className="block text-sm text-ink-faint">
            {t("{n} documents imported · last checked {when}", { n: c.imported_count, when: when(c.last_sync_at) })}
          </span>
        </span>
        {c.status === "active"
          ? <span className="shrink-0 rounded-full bg-ok-soft px-2.5 py-0.5 text-xs font-medium text-ok">{t("Active")}</span>
          : <span className="shrink-0 rounded-full bg-warn-soft px-2.5 py-0.5 text-xs font-medium text-warn">{t("Needs reconnecting")}</span>}
      </div>
      {c.last_error && c.status !== "active" && <p className="text-sm text-warn">{c.last_error}</p>}
      <div className="flex flex-wrap items-center gap-1.5">
        {c.status === "active" && canSync && (
          <button className="btn btn-outline" onClick={onSync}><RefreshCw size={15} aria-hidden /> {t("Check now")}</button>
        )}
        {c.status !== "active" && canManage && (
          <button className="btn btn-primary" onClick={onReconnect}>{t("Reconnect Gmail")}</button>
        )}
        {canManage && (
          <button className="btn btn-ghost text-danger" onClick={onDisconnect} aria-label={t("Disconnect {email}", { email: c.account_email })}><Trash2 size={15} aria-hidden /> {t("Disconnect")}</button>
        )}
      </div>
      {editing ? (
        <form onSubmit={save} className="flex flex-wrap gap-2">
          <label htmlFor={`q-${c.id}`} className="sr-only">{t("Gmail search filter")}</label>
          <input id={`q-${c.id}`} className="input mono flex-1 text-sm" value={query} maxLength={500} required onChange={(e) => setQuery(e.target.value)} />
          <button className="btn btn-primary">{t("Save filter")}</button>
          <button type="button" className="btn btn-ghost" onClick={() => { setQuery(c.query); setEditing(false); }}>{t("Cancel")}</button>
        </form>
      ) : (
        <div className="flex flex-wrap items-baseline gap-2 text-sm">
          <span className="text-ink-faint">{t("Filter")}</span>
          <code className="mono min-w-0 flex-1 truncate text-ink-soft" title={c.query}>{c.query}</code>
          {canManage && <button className="text-sm text-accent underline-offset-2 hover:underline" onClick={() => setEditing(true)}>{t("Edit filter")}</button>}
        </div>
      )}
    </li>
  );
}

export function CalendarFeed({ ws }: { ws: Workspace }) {
  const qc = useQueryClient();
  const key = ["calendar-feed", ws.id];
  const { data } = useQuery({ queryKey: key, queryFn: () => api<{ url: string | null }>(`/workspaces/${ws.id}/calendar-feed`) });
  const [copied, setCopied] = useState(false);
  const canWrite = ws.role !== "viewer";
  // Chinese readers get event titles as "中文 · English" (from cached translations; the original is always kept)
  const url = data?.url ? (getLang() === "zh" ? `${data.url}?lang=zh` : data.url) : null;
  const webcal = url?.replace(/^https?:/, "webcal:");
  const local = url ? /\/\/(localhost|127\.0\.0\.1)/.test(url) : false;

  async function create(replace: boolean) {
    if (replace && !confirm(t("Replace the link? Calendars subscribed with the old link stop updating."))) return;
    await post(`/workspaces/${ws.id}/calendar-feed`);
    await qc.invalidateQueries({ queryKey: key });
  }
  async function turnOff() {
    if (!confirm(t("Turn off the subscription link? Calendars subscribed to it stop updating."))) return;
    await del(`/workspaces/${ws.id}/calendar-feed`);
    await qc.invalidateQueries({ queryKey: key });
  }
  async function copy() {
    if (!url) return;
    await navigator.clipboard.writeText(url);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  }

  return (
    <section className="card space-y-4 p-5" aria-label={t("Calendar subscription")}>
      <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><CalendarPlus size={18} className="text-accent" aria-hidden /> {t("Calendar subscription")}</h2>
      <p className="text-base text-ink-soft">
        {t("Every open deadline in this workspace, live in Google Calendar, Apple Calendar or Outlook, with an alert three days before. New deadlines appear on their own; calendar apps refresh every few hours.")}
      </p>
      {!data ? null : url ? (
        <div className="space-y-3">
          <div className="flex gap-2">
            <label htmlFor="feed-url" className="sr-only">{t("Subscription link")}</label>
            <input id="feed-url" className="input mono flex-1 text-sm" readOnly value={url} onFocus={(e) => e.currentTarget.select()} />
            <button className="btn btn-outline" onClick={() => void copy()}>
              {copied ? <Check size={16} aria-hidden /> : <Copy size={16} aria-hidden />} {copied ? t("Copied") : t("Copy link")}
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            <a className="btn btn-primary" target="_blank" rel="noreferrer"
              href={`https://calendar.google.com/calendar/r?cid=${encodeURIComponent(webcal ?? "")}`}>{t("Add to Google Calendar")}</a>
            <a className="btn btn-outline" href={webcal}>{t("Open in Apple Calendar or Outlook")}</a>
          </div>
          {local && (
            <p className="text-sm text-warn">{t("This server runs on your own computer, so online calendars cannot reach the link yet. It works once BeagleDocs is deployed.")}</p>
          )}
          <p className="text-sm text-ink-faint">{t("Anyone with this link can see your deadline titles. If it leaks, replace it.")}</p>
          {canWrite && (
            <div className="flex flex-wrap gap-2">
              <button className="btn btn-ghost" onClick={() => void create(true)}><RefreshCw size={15} aria-hidden /> {t("Replace link")}</button>
              <button className="btn btn-ghost text-danger" onClick={() => void turnOff()}><Trash2 size={15} aria-hidden /> {t("Turn off")}</button>
            </div>
          )}
        </div>
      ) : canWrite ? (
        <button className="btn btn-primary" onClick={() => void create(false)}><CalendarPlus size={16} aria-hidden /> {t("Create subscription link")}</button>
      ) : (
        <p className="text-sm text-ink-faint">{t("An editor or the owner can create a subscription link.")}</p>
      )}
    </section>
  );
}
