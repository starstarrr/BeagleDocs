import clsx from "clsx";
import { Link } from "react-router-dom";
import { CategoryFilterBar } from "../components/CategoryFilter";
import { Empty, PageHeader, RiskBadge, Spinner } from "../components/ui";
import { daysBetween, fmtDate } from "../lib/format";
import { usePlan, useWorkspaceId } from "../lib/hooks";
import { t } from "../lib/i18n";
import type { Obligation } from "../lib/types";

const MAX_DAYS = 100;

export function Timeline() {
  const wsId = useWorkspaceId();
  const { data: plan, isLoading } = usePlan(wsId);
  if (isLoading || !plan) return <Spinner />;
  const dated = plan.obligations.filter((o) => o.due_date).sort((a, b) => a.due_date!.localeCompare(b.due_date!));
  const undated = plan.obligations.filter((o) => !o.due_date);
  if (!plan.obligations.length) return <div className="space-y-6"><PageHeader title={t("Timeline")} /><CategoryFilterBar wsId={wsId} /><Empty title={t("Nothing on the timeline yet")}>{t("Upload documents to see their deadlines here.")}</Empty></div>;

  const start = -3;
  const lastDue = dated.length ? daysBetween(plan.today, dated[dated.length - 1]!.due_date!) : 14;
  const end = Math.min(MAX_DAYS, Math.max(21, lastDue + 4));
  const span = end - start;
  const DAY_PX = Math.max(10, Math.min(26, Math.floor(820 / span))); // fit ~3 months on one screen
  const x = (iso: string) => (daysBetween(plan.today, iso) - start) * DAY_PX;
  const weeks = Array.from({ length: Math.ceil(span / 7) + 1 }, (_, i) => start + i * 7);
  const critical = new Set(plan.critical_path);

  return (
    <div className="space-y-6">
      <PageHeader title={t("Timeline")} subtitle={t("Bars run from the latest day you can start to the due date, counting work that has to happen first. Outlined bars mark the critical path.")} />
      <CategoryFilterBar wsId={wsId} />
      <div className="card overflow-x-auto p-4">
        <div className="relative" style={{ width: span * DAY_PX + 260, minHeight: dated.length * 40 + 40 }}>
          <div className="absolute left-[260px] top-0 h-6 w-full">
            {weeks.map((w) => (
              <div key={w} className="absolute top-0 text-xs text-ink-faint" style={{ left: (w - start) * DAY_PX }}>
                {fmtDate(addDays(plan.today, w))}
              </div>
            ))}
          </div>
          <div className="absolute bottom-0 top-6 w-px bg-accent" style={{ left: 260 + (0 - start) * DAY_PX }} aria-hidden>
            <span className="absolute -top-1 left-1 text-xs font-medium text-accent">{t("Today")}</span>
          </div>
          {dated.map((o, i) => <Bar key={o.id} o={o} top={30 + i * 40} x={x} today={plan.today} critical={critical.has(o.id)} wsId={wsId} maxWidth={span * DAY_PX} />)}
        </div>
      </div>
      {undated.length > 0 && (
        <section className="space-y-2">
          <h2 className="text-[22px] font-medium tracking-tight">{t("Requirements without their own date")}</h2>
          <p className="text-sm text-ink-soft">{t("These inherit a deadline from what depends on them.")}</p>
          <ul className="grid gap-2 md:grid-cols-2">
            {undated.map((o) => (
              <li key={o.id} className="card flex items-center justify-between gap-2 p-3 text-sm">
                <span>{o.title}{o.latest_start && <span className="block text-xs text-ink-faint">{t("start by {date} · ~{n} day(s) of work", { date: fmtDate(o.latest_start), n: o.duration_days })}</span>}</span>
                <RiskBadge risk={o.risk} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function addDays(iso: string, n: number): string {
  const [y, m, d] = iso.split("-").map(Number);
  const dt = new Date(Date.UTC(y!, m! - 1, d! + n));
  return dt.toISOString().slice(0, 10);
}

function Bar({ o, top, x, today, critical, wsId, maxWidth }: { o: Obligation; top: number; x: (iso: string) => number; today: string; critical: boolean; wsId: string; maxWidth: number }) {
  const due = Math.min(x(o.due_date!), maxWidth);
  const startIso = o.latest_start && o.latest_start < o.due_date! ? o.latest_start : addDays(o.due_date!, -Math.max(1, o.duration_days));
  const left = Math.max(0, Math.min(x(startIso), due - 6));
  const late = o.latest_start != null && o.latest_start < today;
  return (
    <div className="absolute flex items-center" style={{ top, left: 0, right: 0 }}>
      <Link to={o.document_id ? `/w/${wsId}/documents/${o.document_id}?start=${o.evidence_start}&end=${o.evidence_end}` : "#"}
        className="w-[250px] shrink-0 truncate pr-2 text-sm hover:text-accent" title={o.title}>{o.title}</Link>
      <div className="relative h-7 flex-1">
        <div className={clsx("absolute top-1 h-5 rounded-md", late || o.risk === "high" || o.risk === "overdue" ? "bg-danger/70" : o.risk === "medium" ? "bg-warn/70" : "bg-ok/60",
          critical && "ring-2 ring-accent")} style={{ left, width: Math.max(8, due - left) }} title={t("{title}: start by {start}, due {due}", { title: o.title, start: fmtDate(startIso), due: fmtDate(o.due_date) })} />
        <div className="absolute top-0 h-7 w-0.5 bg-ink" style={{ left: due }} aria-hidden />
      </div>
    </div>
  );
}
