import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { AlertOctagon, Bot, CalendarDays, Check, Copy, Download, FileText, Flame, ListChecks, Route, Sunrise, UserRound } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { CategoryFilterBar, CategoryTag } from "../components/CategoryFilter";
import { Empty, KindTag, PageHeader, RiskBadge, Spinner } from "../components/ui";
import { api, patch } from "../lib/api";
import { fmtDate, relative } from "../lib/format";
import { useCategoryFilter, visibleConflicts } from "../lib/categories";
import { useCategories, useCategoryQuery, useDocuments, useMembers, usePlan, useTranslations, useWorkspaceId, useWorkspaces } from "../lib/hooks";
import { getLang, t } from "../lib/i18n";
import type { Digest, Obligation } from "../lib/types";

export function Today() {
  const wsId = useWorkspaceId();
  const { data: plan, isLoading } = usePlan(wsId);
  const { data: docs } = useDocuments(wsId);
  const [filter] = useCategoryFilter(wsId);
  const { data: cats } = useCategories(wsId);
  const processing = docs?.filter((d) => d.status === "queued" || d.status === "processing").length ?? 0;

  const titles = useTranslations(wsId, plan?.obligations.map((o) => o.title) ?? []);
  if (isLoading || !plan) return <Spinner label={t("Reading your paper trail")} />;
  const byId = new Map(plan.obligations.map((o) => [o.id, o]));
  const catById = new Map((cats?.categories ?? []).map((c) => [c.id, c]));
  const conflicts = visibleConflicts(plan.conflicts, filter);
  const filtered = filter.ids.length > 0;
  const focus = plan.focus.map((id) => byId.get(id)).filter((o): o is Obligation => !!o);
  const focusIds = new Set(plan.focus);
  const rest = plan.obligations
    .filter((o) => o.status === "open" && !focusIds.has(o.id))
    .sort((a, b) => (a.due_date ?? "9999").localeCompare(b.due_date ?? "9999"));

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("Today")}
        subtitle={<>{fmtDate(plan.today, { weekday: "long", month: "long", day: "numeric" })} · {t("planned by the {engine} engine", { engine: plan.engine === "cpp" ? "C++" : "Python" })}</>}
        actions={<a className="btn btn-outline" href={`/api/workspaces/${wsId}/calendar.ics`}><Download size={16} /> {t("Export calendar")}</a>}
      />
      {processing > 0 && (
        <div className="card flex items-center gap-4 px-5 py-3 text-base">
          <img className="processing art h-12 w-12 shrink-0 rounded-[12px]" src="/brand/sniffing.webp" width={48} height={48} alt="" aria-hidden />
          {t("Reading {n} document(s)… new deadlines will appear here.", { n: processing })}
        </div>
      )}
      <MorningBriefing wsId={wsId} />
      <CategoryFilterBar wsId={wsId} conflicts />
      <section className="grid grid-cols-2 gap-3 md:grid-cols-4" aria-label="Summary">
        <Stat label={t("Open obligations")} value={plan.stats.open ?? 0} />
        <Stat label={t("Due in 14 days")} value={plan.stats.due_14_days ?? 0} />
        <Stat label={t("At risk")} value={(plan.stats.high_risk ?? 0) + (plan.stats.overdue ?? 0)} tone={(plan.stats.high_risk ?? 0) + (plan.stats.overdue ?? 0) ? "danger" : undefined} />
        <Stat label={t("Conflicts")} value={conflicts.length} tone={conflicts.length ? "warn" : undefined} />
      </section>

      {filtered && conflicts.length === 0 && plan.obligations.length > 0 && (
        <p className="card px-5 py-3 text-base text-ink-soft">{t("No conflicts in the categories you picked.")}</p>
      )}
      {conflicts.length > 0 && (
        <section className="space-y-3" aria-label="Conflicts">
          <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><AlertOctagon size={18} className="text-danger" /> {t("Conflicts to fix now")}</h2>
          {conflicts.map((c, i) => (
            <div key={i} className={clsx("card border-l-4 p-4", c.severity === "high" ? "border-l-danger" : "border-l-warn")}>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <p className="max-w-3xl text-base text-ink-soft">{c.message}</p>
                <button className="btn btn-outline py-1 text-xs" onClick={() => askAgent(`${t("How can I fix this conflict?")} ${c.message}`)}>
                  <Bot size={12} /> {t("Ask how to fix")}
                </button>
              </div>
              <div className="mt-2 flex flex-wrap gap-2">
                {catById.size > 0 && (c.category_ids ?? []).map((cid) => <CategoryTag key={cid ?? "none"} category={cid ? catById.get(cid) : undefined} />)}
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
        <h2 className="flex items-center gap-2 text-[22px] font-medium tracking-tight"><Flame size={18} className="text-accent" /> {t("What to work on")}</h2>
        {focus.length === 0 ? (
          plan.obligations.length === 0
            ? <Empty title={t("No paperwork yet")}>{t("Upload a scholarship guide, offer letter or bill on the Documents page and BeagleDocs will find the deadlines.")} <Link className="text-accent" to="../documents">{t("Go to Documents")}</Link></Empty>
            : <Empty title={t("Nothing urgent")}>{t("Nothing is due or needs starting in the next two weeks.")}</Empty>
        ) : (
          <ul className="space-y-2">{focus.map((o) => <ObligationRow key={o.id} o={o} today={plan.today} tr={titles.map} />)}</ul>
        )}
      </section>

      {rest.length > 0 && (
        <details className="group space-y-3" aria-label="Everything else">
          <summary className="cursor-pointer list-none text-[22px] font-medium tracking-tight">
            <span className="inline-flex items-center gap-2"><ListChecks size={18} className="text-accent" /> {t("Everything else open ({n})", { n: rest.length })}</span>
            <span className="ml-2 text-sm font-normal text-ink-faint group-open:hidden">{t("Show")}</span>
          </summary>
          <ul className="mt-3 space-y-2">{rest.map((o) => <ObligationRow key={o.id} o={o} today={plan.today} tr={titles.map} />)}</ul>
        </details>
      )}
    </div>
  );
}

function RowCategory({ o }: { o: Obligation }) {
  const wsId = useWorkspaceId();
  const { data } = useCategories(wsId);
  if (!data || data.categories.length === 0) return null;
  return <CategoryTag category={data.categories.find((c) => c.id === o.category_id)} />;
}

/** Kiro-built daily digest (GET /digest): what to start today, computed without any model call. */
function MorningBriefing({ wsId }: { wsId: string }) {
  const q = useCategoryQuery(wsId);
  const { data } = useQuery({ queryKey: ["digest", wsId, q || "all"], queryFn: () => api<Digest>(`/workspaces/${wsId}/digest${q}`) });
  const [copied, setCopied] = useState(false);
  const urgent = data ? [...data.sections.overdue, ...data.sections.start_today] : [];
  const tr = useTranslations(wsId, urgent.slice(0, 3).map((i) => i.title));
  if (!data) return null;
  return (
    <section className="card flex flex-wrap items-start gap-4 p-4" aria-label="Morning briefing">
      <Sunrise className="mt-0.5 shrink-0 text-accent" size={20} aria-hidden />
      <div className="min-w-0 flex-1">
        <div className="text-[20px] font-medium tracking-tight">{data.headline}</div>
        {urgent.length > 0 ? (
          <p className="mt-1 text-base text-ink-soft">{t("Start today:")} {urgent.slice(0, 3).map((i) => tr.map[i.title] || i.title).join(" · ")}{urgent.length > 3 ? ` · ${t("+{n} more", { n: urgent.length - 3 })}` : ""}</p>
        ) : (
          <p className="mt-1 text-base text-ink-soft">{t("{n} item(s) due this week, none need starting today.", { n: data.sections.due_this_week.length })}</p>
        )}
      </div>
      <button className="btn btn-ghost hidden text-xs sm:inline-flex" onClick={async () => { await navigator.clipboard.writeText(data.text); setCopied(true); setTimeout(() => setCopied(false), 1500); }}>
        <Copy size={12} /> {copied ? t("Copied") : t("Copy as text")}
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
  if (!canWrite) return <span className="inline-flex items-center gap-1"><UserRound size={12} /> {o.assignee_name ?? t("No owner")}</span>;
  return (
    <label className="inline-flex items-center gap-1">
      <UserRound size={12} aria-hidden />
      <span className="sr-only">{t("Owner of {title}", { title: o.title })}</span>
      <select className="rounded-md border border-line bg-transparent px-1.5 py-0.5 text-xs text-ink-soft hover:border-accent"
        value={o.assignee_id ?? ""} disabled={assign.isPending}
        onChange={(e) => assign.mutate(e.target.value || null)}>
        <option value="">{t("No owner")}</option>
        {members.map((m) => <option key={m.user_id} value={m.user_id}>{m.is_you ? t("{name} (you)", { name: m.display_name }) : m.display_name}</option>)}
      </select>
    </label>
  );
}

export function ObligationRow({ o, today, tr = {} }: { o: Obligation; today: string; tr?: Record<string, string | null> }) {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const done = useMutation({
    mutationFn: () => patch(`/workspaces/${wsId}/obligations/${o.id}`, { status: "done" }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["plan", wsId] });
      void qc.invalidateQueries({ queryKey: ["categories", wsId] });
    },
  });
  return (
    <li className="card flex flex-wrap items-start gap-3 p-4">
      <button className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-line hover:border-accent"
        onClick={() => done.mutate()} aria-label={t("Mark “{title}” done", { title: o.title })} disabled={done.isPending}>
        {done.isPending && <Check size={12} />}
      </button>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <Bilingual original={o.title} translated={tr[o.title]} className="text-[17px] font-medium leading-snug" />
          {o.critical && <span className="inline-flex items-center gap-1 rounded-full bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent"><Route size={11} /> {t("critical path")}</span>}
        </div>
        <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-soft">
          <KindTag kind={o.kind} />
          <RowCategory o={o} />
          <span className="inline-flex items-center gap-1"><CalendarDays size={12} /> {o.due_date ? t("Due {date} ({when})", { date: fmtDate(o.due_date), when: relative(today, o.due_date) }) : t("No fixed date")}</span>
          {o.latest_start && <span>{t("Start by {date}", { date: fmtDate(o.latest_start) })}</span>}
          {o.amount != null && <span>{o.currency ?? ""} {o.amount.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>}
          <OwnerPicker o={o} />
        </div>
        {o.evidence_quote && o.document_id && (
          <Evidence o={o} />
        )}
      </div>
      <RiskBadge risk={o.risk} />
    </li>
  );
}

/** Title in the interface language with the original underneath (machine translation; the original rules). */
export function Bilingual({ original, translated, className }: { original: string; translated?: string | null; className?: string }) {
  if (!translated || translated.trim() === original.trim()) return <span className={className}>{original}</span>;
  return (
    <span className="min-w-0">
      <span className={className}>{translated}</span>
      <span className="block text-sm text-ink-faint" lang="en">{original}</span>
    </span>
  );
}

function Evidence({ o }: { o: Obligation }) {
  const wsId = useWorkspaceId();
  const [show, setShow] = useState(false);
  const quote = o.evidence_quote;
  const tr = useTranslations(wsId, [quote], show);
  const translated = tr.map[quote];
  return (
    <div className="mt-2 border-l-2 border-line pl-2 text-xs">
      <Link to={`../documents/${o.document_id}?start=${o.evidence_start}&end=${o.evidence_end}`} className="block italic text-ink-faint hover:text-ink-soft" lang="en">
        “{quote.slice(0, 180)}{quote.length > 180 ? "…" : ""}” — {o.document_name}
      </Link>
      {getLang() === "zh" && (
        show ? (
          <p className="mt-1 text-ink-soft">
            {tr.loading ? t("Translating…") : translated ? <>{translated} <span className="text-ink-faint">· {t("Machine translation; the original is authoritative")}</span></> : t("Translation is not available right now; showing the original.")}
          </p>
        ) : (
          <button className="mt-1 text-accent underline-offset-2 hover:underline" onClick={() => setShow(true)}>{t("Show translation")}</button>
        )
      )}
    </div>
  );
}
