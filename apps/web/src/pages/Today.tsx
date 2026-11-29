import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { AlertOctagon, Bot, CalendarDays, Check, Copy, Download, FileText, Flame, ListChecks, Route, Sunrise, UserRound } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Empty, KindTag, PageHeader, RiskBadge, Spinner } from "../components/ui";
import { api, patch } from "../lib/api";
import { fmtDate, relative } from "../lib/format";
import { useDocuments, useMembers, usePlan, useWorkspaceId, useWorkspaces } from "../lib/hooks";
import type { Digest, Obligation } from "../lib/types";

export function Today() {
  const wsId = useWorkspaceId();
  const { data: plan, isLoading } = usePlan(wsId);
  const { data: docs } = useDocuments(wsId);
  const processing = docs?.filter((d) => d.status === "queued" || d.status === "processing").length ?? 0;

  if (isLoading || !plan) return <Spinner label="Reading your paper trail" />;
  const byId = new Map(plan.obligations.map((o) => [o.id, o]));
  const focus = plan.focus.map((id) => byId.get(id)).filter((o): o is Obligation => !!o);
  const focusIds = new Set(plan.focus);
  const rest = plan.obligations
    .filter((o) => o.status === "open" && !focusIds.has(o.id))
    .sort((a, b) => (a.due_date ?? "9999").localeCompare(b.due_date ?? "9999"));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Today"
        subtitle={<>{fmtDate(plan.today, { weekday: "long", month: "long", day: "numeric" })} · planned by the {plan.engine === "cpp" ? "C++" : "Python"} engine</>}
        actions={<a className="btn btn-outline" href={`/api/workspaces/${wsId}/calendar.ics`}><Download size={16} /> Export calendar</a>}
      />
      {processing > 0 && (
        <div className="card flex items-center gap-3 px-5 py-4 text-base"><span className="processing h-2 w-2 rounded-full bg-accent" /> Reading {processing} document(s)… new deadlines will appear here.</div>
      )}
      <MorningBriefing wsId={wsId} />
      <section className="grid grid-cols-2 gap-3 md:grid-cols-4" aria-label="Summary">
        <Stat label="Open obligations" value={plan.stats.open ?? 0} />
        <Stat label="Due in 14 days" value={plan.stats.due_14_days ?? 0} />
        <Stat label="At risk" value={(plan.stats.high_risk ?? 0) + (plan.stats.overdue ?? 0)} tone={(plan.stats.high_risk ?? 0) + (plan.stats.overdue ?? 0) ? "danger" : undefined} />
        <Stat label="Conflicts" value={plan.stats.conflicts ?? 0} tone={plan.stats.conflicts ? "warn" : undefined} />
      </section>

      {plan.conflicts.length > 0 && (
        <section className="space-y-3" aria-label="Conflicts">
          <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><AlertOctagon size={18} className="text-danger" /> Conflicts to fix now</h2>
          {plan.conflicts.map((c, i) => (
            <div key={i} className={clsx("card border-l-4 p-4", c.severity === "high" ? "border-l-danger" : "border-l-warn")}>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <p className="max-w-3xl text-base text-ink-soft">{c.message}</p>
                <button className="btn btn-outline py-1 text-xs" onClick={() => askAgent(`How can I fix this conflict? ${c.message}`)}>
                  <Bot size={12} /> Ask how to fix
                </button>
              </div>
              <div className="mt-2 flex flex-wrap gap-2">
                {c.obligation_ids.map((id) => byId.get(id))
                  .filter((o, i, arr) => o?.document_id && arr.findIndex((x) => x?.document_id === o.document_id) === i)
                  .map((o) => {
                  const id = o!.id;
                  return o?.document_id ? (
                    <Link key={id} to={`../documents/${o.document_id}?start=${o.evidence_start}&end=${o.evidence_end}`} className="inline-flex items-center gap-1 rounded-md bg-sunk px-2 py-1 text-xs text-ink-soft hover:text-ink">
                      <FileText size={12} /> {o.document_name}
                    </Link>
                  ) : null;
                })}
              </div>
            </div>
          ))}
        </section>
      )}

      <section aria-label="Focus" className="space-y-3">
        <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Flame size={18} className="text-accent" /> What to work on</h2>
        {focus.length === 0 ? (
          plan.obligations.length === 0
            ? <Empty title="No paperwork yet">Upload a scholarship guide, offer letter or bill on the <Link className="text-accent" to="../documents">Documents</Link> page and PaperTrail will find the deadlines.</Empty>
            : <Empty title="Nothing urgent">Nothing is due or needs starting in the next two weeks.</Empty>
        ) : (
          <ul className="space-y-2">{focus.map((o) => <ObligationRow key={o.id} o={o} today={plan.today} />)}</ul>
        )}
      </section>

      {rest.length > 0 && (
        <details className="group space-y-3" aria-label="Everything else">
          <summary className="cursor-pointer list-none text-[22px] font-medium tracking-tight">
            <span className="inline-flex items-center gap-2"><ListChecks size={18} className="text-accent" /> Everything else open ({rest.length})</span>
            <span className="ml-2 text-sm font-normal text-ink-faint group-open:hidden">Show</span>
          </summary>
          <ul className="mt-3 space-y-2">{rest.map((o) => <ObligationRow key={o.id} o={o} today={plan.today} />)}</ul>
        </details>
      )}
    </div>
  );
}

/** Kiro-built daily digest (GET /digest): what to start today, computed without any model call. */
function MorningBriefing({ wsId }: { wsId: string }) {
  const { data } = useQuery({ queryKey: ["digest", wsId], queryFn: () => api<Digest>(`/workspaces/${wsId}/digest`) });
  const [copied, setCopied] = useState(false);
  if (!data) return null;
  const urgent = [...data.sections.overdue, ...data.sections.start_today];
  return (
    <section className="card flex flex-wrap items-start gap-4 p-4" aria-label="Morning briefing">
      <Sunrise className="mt-0.5 shrink-0 text-accent" size={20} aria-hidden />
      <div className="min-w-0 flex-1">
        <div className="text-[20px] font-medium tracking-tight">{data.headline}</div>
        {urgent.length > 0 ? (
          <p className="mt-1 text-base text-ink-soft">Start today: {urgent.slice(0, 3).map((i) => i.title).join(" · ")}{urgent.length > 3 ? ` · +${urgent.length - 3} more` : ""}</p>
        ) : (
          <p className="mt-1 text-base text-ink-soft">{data.sections.due_this_week.length} item(s) due this week, none need starting today.</p>
        )}
      </div>
      <button className="btn btn-ghost hidden text-xs sm:inline-flex" onClick={async () => { await navigator.clipboard.writeText(data.text); setCopied(true); setTimeout(() => setCopied(false), 1500); }}>
        <Copy size={12} /> {copied ? "Copied" : "Copy as text"}
      </button>
    </section>
  );
}

function askAgent(question: string) {
  window.dispatchEvent(new Event("pt:open-agent"));
  // Let the panel mount before handing it the question.
  setTimeout(() => window.dispatchEvent(new CustomEvent("pt:ask", { detail: question })), 50);
}

function Stat({ label, value, tone }: { label: string; value: number; tone?: "danger" | "warn" }) {
  return (
    <div className="card p-4">
      <div className={clsx("mono text-[38px] leading-none tracking-tight max-sm:text-[28px]", tone === "danger" && "text-danger", tone === "warn" && "text-warn")}>{value}</div>
      <div className="mt-2 text-xs text-ink-faint">{label}</div>
    </div>
  );
}

function OwnerPicker({ o }: { o: Obligation }) {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const { data: members } = useMembers(wsId);
  const { data: workspaces } = useWorkspaces();
  const canWrite = workspaces?.find((w) => w.id === wsId)?.role !== "viewer";
  const assign = useMutation({
    mutationFn: (assignee_id: string | null) => patch(`/workspaces/${wsId}/obligations/${o.id}`, { assignee_id }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["plan", wsId] }),
  });
  if (!members || members.length < 2) return null; // owners only matter in shared workspaces
  if (!canWrite) return <span className="inline-flex items-center gap-1"><UserRound size={12} /> {o.assignee_name ?? "No owner"}</span>;
  return (
    <label className="inline-flex items-center gap-1">
      <UserRound size={12} aria-hidden />
      <span className="sr-only">Owner of {o.title}</span>
      <select className="rounded-md border border-line bg-transparent px-1.5 py-0.5 text-xs text-ink-soft hover:border-accent"
        value={o.assignee_id ?? ""} disabled={assign.isPending}
        onChange={(e) => assign.mutate(e.target.value || null)}>
        <option value="">No owner</option>
        {members.map((m) => <option key={m.user_id} value={m.user_id}>{m.is_you ? `${m.display_name} (you)` : m.display_name}</option>)}
      </select>
    </label>
  );
}

export function ObligationRow({ o, today }: { o: Obligation; today: string }) {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const done = useMutation({
    mutationFn: () => patch(`/workspaces/${wsId}/obligations/${o.id}`, { status: "done" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["plan", wsId] }),
  });
  return (
    <li className="card flex flex-wrap items-start gap-3 p-4">
      <button className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-line hover:border-accent"
        onClick={() => done.mutate()} aria-label={`Mark “${o.title}” done`} disabled={done.isPending}>
        {done.isPending && <Check size={12} />}
      </button>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[17px] font-medium leading-snug">{o.title}</span>
          {o.critical && <span className="inline-flex items-center gap-1 rounded-full bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent"><Route size={11} /> critical path</span>}
        </div>
        <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-soft">
          <KindTag kind={o.kind} />
          <span className="inline-flex items-center gap-1"><CalendarDays size={12} /> {o.due_date ? <>Due {fmtDate(o.due_date)} ({relative(today, o.due_date)})</> : "No fixed date"}</span>
          {o.latest_start && <span>Start by {fmtDate(o.latest_start)}</span>}
          {o.amount != null && <span>{o.currency ?? ""} {o.amount.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>}
          <OwnerPicker o={o} />
        </div>
        {o.evidence_quote && o.document_id && (
          <Link to={`../documents/${o.document_id}?start=${o.evidence_start}&end=${o.evidence_end}`} className="mt-2 block border-l-2 border-line pl-2 text-xs italic text-ink-faint hover:text-ink-soft">
            “{o.evidence_quote.slice(0, 180)}{o.evidence_quote.length > 180 ? "…" : ""}” — {o.document_name}
          </Link>
        )}
      </div>
      <RiskBadge risk={o.risk} />
    </li>
  );
}
