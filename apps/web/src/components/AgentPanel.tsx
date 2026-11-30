import { useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Check, ChevronDown, Download, Mail, Search, Send, ShieldCheck, ShieldAlert, X } from "lucide-react";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { agentBus } from "../companion/agentBus";
import { traceStatus } from "../companion/state";
import { post, streamAgent } from "../lib/api";
import { useApprovals, useWorkspaceId } from "../lib/hooks";
import { t } from "../lib/i18n";
import type { AgentEvent, Approval, Citation } from "../lib/types";
import { BeagleAvatar, type Mood } from "./BeagleAvatar";
import { Markdown } from "./Markdown";

interface Turn {
  question: string;
  steps: { tool: string; summary?: string; effect?: string; ms?: number; error?: boolean }[];
  answer?: string;
  citations: Citation[];
  verify?: { ok: boolean; issues: string };
  degraded?: boolean;
  error?: string;
  done?: boolean;
  ms?: number;
}

const TOOL_LABEL: Record<string, string> = {
  search_documents: "Searching documents",
  plan_next_steps: "Planning with the dependency graph",
  list_obligations: "Listing obligations",
  analyze_conflicts: "Checking for conflicts",
  what_if: "Simulating a date change",
  get_profile_facts: "Reading what you told me",
  remember_fact: "Remembering a fact",
  propose_email: "Preparing an email for approval",
  propose_calendar_export: "Preparing a calendar export",
  propose_status_change: "Preparing a status change",
};

const toolLabel = (tool: string) => TOOL_LABEL[tool] ?? tool;

function moodOf(turn: Turn): Mood {
  if (turn.error) return "alert";
  if (!turn.done && !turn.answer) return "sniffing";
  if (turn.verify && !turn.verify.ok) return "unsure";
  if (turn.degraded) return "unsure";
  if (turn.verify?.ok) return "happy";
  return "neutral";
}

export function AgentPanel({ starterQuestions }: { starterQuestions: string[] }) {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);
  const { data: approvals } = useApprovals(wsId);

  async function ask(question: string) {
    if (!question.trim() || busy) return;
    setBusy(true);
    setInput("");
    const history = turns.filter((t) => t.answer).slice(-3).map((t) => [t.question, t.answer!] as [string, string]);
    const idx = turns.length;
    setTurns((ts) => [...ts, { question, steps: [], citations: [] }]);
    const update = (fn: (t: Turn) => Turn) => setTurns((ts) => ts.map((t, i) => (i === idx ? fn(t) : t)));
    // What the companion hears about this turn (spec beagle-companion, design "Data flow").
    const outcome = { answered: false, verified: true, degraded: false, failed: false };
    agentBus.set({ working: true, typing: false, lastOutcome: null });
    try {
      await streamAgent(`/workspaces/${wsId}/agent/ask`, { question, history }, (e: AgentEvent) => {
        if (e.type === "verify") outcome.verified = e.ok;
        else if (e.type === "answer") { outcome.answered = true; outcome.degraded = !!e.degraded; }
        else if (e.type === "error") outcome.failed = true;
        if (e.type === "tool_call") update((t) => ({ ...t, steps: [...t.steps, { tool: e.tool, effect: e.effect }] }));
        else if (e.type === "tool_result")
          update((t) => {
            const steps = [...t.steps];
            const i = steps.map((s) => s.tool).lastIndexOf(e.tool);
            if (i >= 0) steps[i] = { ...steps[i]!, summary: e.summary, ms: e.ms, error: e.error };
            return { ...t, steps };
          });
        else if (e.type === "verify") update((t) => ({ ...t, verify: { ok: e.ok, issues: e.issues } }));
        else if (e.type === "answer") update((t) => ({ ...t, answer: e.text, citations: e.citations, degraded: e.degraded }));
        else if (e.type === "approval") qc.invalidateQueries({ queryKey: ["approvals", wsId] });
        else if (e.type === "error") update((t) => ({ ...t, error: e.message }));
        else if (e.type === "done") update((t) => ({ ...t, done: true, ms: e.ms }));
        bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
      });
    } catch (err) {
      outcome.failed = true;
      update((x) => ({ ...x, error: err instanceof Error ? err.message : t("Request failed"), done: true }));
    } finally {
      agentBus.set({
        working: false,
        lastOutcome: outcome.failed ? "error" : !outcome.answered ? null : outcome.verified && !outcome.degraded ? "verified" : "unsure",
        outcomeAt: Date.now(),
      });
      setBusy(false);
      qc.invalidateQueries({ queryKey: ["facts", wsId] });
    }
  }

  // Other pages can hand the agent a question (e.g. "how do I fix this conflict?").
  const askRef = useRef(ask);
  askRef.current = ask;
  useEffect(() => {
    const handler = (e: Event) => void askRef.current((e as CustomEvent<string>).detail);
    window.addEventListener("pt:ask", handler);
    return () => window.removeEventListener("pt:ask", handler);
  }, []);

  const onSubmit = (e: FormEvent) => { e.preventDefault(); void ask(input); };

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 space-y-5 overflow-y-auto px-4 py-4">
        {!!approvals?.length && (
          <section aria-label={t("Waiting for your approval")} className="space-y-2">
            <h3 className="label">{t("Waiting for your approval")}</h3>
            {approvals.map((a) => <ApprovalCard key={a.id} approval={a} />)}
          </section>
        )}
        {turns.length === 0 && (
          <div className="space-y-3">
            <p className="text-sm text-ink-soft">
              {t("I read your documents, plan around their deadlines and prepare next steps. Anything that leaves BeagleDocs waits for your approval.")}
            </p>
            {starterQuestions.map((q) => (
              <button key={q} className="btn btn-outline h-auto w-full justify-start whitespace-normal py-3 text-left leading-snug" onClick={() => void ask(t(q))}>
                {t(q)}
              </button>
            ))}
          </div>
        )}
        {turns.map((x, i) => <TurnView key={i} turn={x} wsId={wsId} />)}
        <div ref={bottom} />
      </div>
      <form onSubmit={onSubmit} className="flex gap-2 border-t border-line p-3">
        <label htmlFor="ask" className="sr-only">{t("Ask BeagleDocs")}</label>
        <input id="ask" className="input" placeholder={t("Ask about your deadlines…")} value={input} maxLength={2000}
          onChange={(e) => { setInput(e.target.value); agentBus.set({ typing: e.target.value.trim().length > 0 }); }}
          onBlur={() => agentBus.set({ typing: false })}
          onFocus={(e) => agentBus.set({ typing: e.target.value.trim().length > 0 })}
          disabled={busy} />
        <button className="btn btn-primary" disabled={busy || !input.trim()} aria-label={t("Send")}><Send size={16} /></button>
      </form>
    </div>
  );
}

export function TurnView({ turn, wsId }: { turn: Turn; wsId: string }) {
  // Req 1: collapsed by default; the user's choice is per turn and survives new events.
  const [showTrace, setShowTrace] = useState(false);
  const stepsId = useId();
  const status = traceStatus(turn, (tool) => t(toolLabel(tool)));
  const mood = moodOf(turn);
  return (
    <div className="space-y-2">
      <div className="ml-10 rounded-xl bg-accent-soft px-3 py-2 text-sm">{turn.question}</div>
      <div className="flex items-start gap-2">
        <BeagleAvatar mood={mood} className="mt-0.5" />
        <div className="min-w-0 flex-1 space-y-2">
          <div className="text-xs">
            <button type="button" className={clsx("trace-toggle", status.tone === "warn" ? "text-warn" : "text-ink-faint")}
              onClick={() => setShowTrace((s) => !s)} aria-expanded={showTrace} aria-controls={stepsId}>
              <span className={clsx(status.tone === "working" && "animate-pulse")}>
                {t(status.text, status.vars)}
              </span>
              <ChevronDown size={12} aria-hidden className={clsx("shrink-0 transition", showTrace && "rotate-180")} />
            </button>
            <ol id={stepsId} hidden={!showTrace} className="mt-1 space-y-1 rounded-xl border border-line bg-sunk/40 p-2">
              {turn.steps.length === 0 && turn.done && <li className="text-ink-faint">{t("No tools were needed.")}</li>}
              {turn.steps.map((s, i) => (
              <li key={i} className="flex items-start gap-2">
                <Search size={12} className={clsx("mt-0.5 shrink-0", s.summary ? "text-ok" : "animate-pulse text-accent")} />
                <span>
                  <b className="font-medium text-ink-soft">{TOOL_LABEL[s.tool] ? t(TOOL_LABEL[s.tool]!) : s.tool}</b>
                  {s.effect === "act" && <span className="ml-1 rounded bg-warn-soft px-1 text-warn">{t("needs approval")}</span>}
                  {s.summary && <span className="text-ink-faint"> — {s.summary}{s.ms !== undefined ? ` (${s.ms} ms)` : ""}</span>}
                </span>
              </li>
              ))}
              {!turn.done && <li className="animate-pulse text-ink-faint">{t("Thinking…")}</li>}
            </ol>
          </div>
      {turn.answer && (
        <div className="card p-3 text-sm leading-relaxed">
          <Markdown text={turn.answer} />
          {turn.citations.length > 0 && (
            <div className="mt-3 space-y-1 border-t border-line pt-2">
              {turn.citations.map((c) => (
                <Link key={c.label} to={`/w/${wsId}/documents/${c.document_id}${c.start != null ? `?start=${c.start}&end=${c.end}` : ""}`}
                  className="block rounded-lg px-2 py-1 text-xs hover:bg-sunk" title={c.quote}>
                  <b className="text-accent">[{c.label}]</b> {c.filename}{c.page ? `, p.${c.page}` : ""} — <span className="text-ink-faint">“{c.quote.slice(0, 110)}{c.quote.length > 110 ? "…" : ""}”</span>
                </Link>
              ))}
            </div>
          )}
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-ink-faint">
            {turn.verify && (turn.verify.ok
              ? <span className="inline-flex items-center gap-1 text-ok"><ShieldCheck size={12} /> {t("Citations and dates verified")}</span>
              : <span className="inline-flex items-center gap-1 text-warn" title={turn.verify.issues}><ShieldAlert size={12} /> {t("Some details could not be verified")}</span>)}
            {turn.degraded && <span>· {t("answered in offline mode")}</span>}
          </div>
        </div>
      )}
      {turn.error && <div className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">{turn.error}</div>}
        </div>
      </div>
    </div>
  );
}

function ApprovalCard({ approval }: { approval: Approval }) {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const [result, setResult] = useState<Approval | null>(null);
  const [busy, setBusy] = useState(false);
  async function decide(decision: "approve" | "reject") {
    setBusy(true);
    try {
      const r = await post<Approval>(`/workspaces/${wsId}/approvals/${approval.id}/${decision}`);
      setResult(r);
      if (r.result?.ics) {
        const blob = new Blob([String(r.result.ics)], { type: "text/calendar" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "papertrail.ics";
        a.click();
        URL.revokeObjectURL(a.href);
      }
      if (r.result?.mailto) window.location.href = String(r.result.mailto);
      setTimeout(() => {
        qc.invalidateQueries({ queryKey: ["approvals", wsId] });
        qc.invalidateQueries({ queryKey: ["plan", wsId] });
      }, 1200);
    } finally {
      setBusy(false);
    }
  }
  const p = approval.payload as Record<string, string>;
  return (
    <div className="card border-l-4 border-l-accent p-3 text-sm">
      <div className="flex items-center gap-2 font-medium">
        {approval.action === "send_email" ? <Mail size={14} /> : <Download size={14} />} {approval.title}
      </div>
      {approval.action === "send_email" && (
        <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-sunk p-2 font-sans text-xs text-ink-soft">
          {t("To:")} {p.to}{"\n"}{t("Subject:")} {p.subject}{"\n\n"}{p.body}
        </pre>
      )}
      {result ? (
        <p className="mt-2 text-xs text-ok">{result.status === "executed" ? t("Done.") : t("Dismissed.")}</p>
      ) : (
        <div className="mt-2 flex gap-2">
          <button className="btn btn-primary py-1 text-xs" disabled={busy} onClick={() => void decide("approve")}><Check size={12} /> {t("Approve")}</button>
          <button className="btn btn-ghost py-1 text-xs" disabled={busy} onClick={() => void decide("reject")}><X size={12} /> {t("Dismiss")}</button>
        </div>
      )}
    </div>
  );
}
