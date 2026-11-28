import clsx from "clsx";
import { AlertTriangle, CalendarClock, CheckCircle2, Clock, Ghost } from "lucide-react";
import type { ReactNode } from "react";
import { RISK_LABEL } from "../lib/format";
import type { Kind, Risk } from "../lib/types";

export function RiskBadge({ risk }: { risk: Risk }) {
  const styles: Record<Risk, string> = {
    overdue: "bg-danger-soft text-danger",
    high: "bg-danger-soft text-danger",
    medium: "bg-warn-soft text-warn",
    low: "bg-ok-soft text-ok",
    none: "bg-sunk text-ink-faint",
  };
  const Icon = risk === "high" || risk === "overdue" ? AlertTriangle : risk === "medium" ? Clock : CheckCircle2;
  return (
    <span className={clsx("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium", styles[risk])}>
      <Icon size={12} aria-hidden /> {RISK_LABEL[risk]}
    </span>
  );
}

const KIND_LABEL: Record<Kind, string> = {
  deadline: "Deadline", requirement: "Requirement", payment: "Payment", renewal: "Renewal",
  appointment: "Appointment", task: "Task",
};

export function KindTag({ kind }: { kind: Kind }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-line px-1.5 py-0.5 text-[11px] uppercase tracking-wide text-ink-faint">
      <CalendarClock size={11} aria-hidden /> {KIND_LABEL[kind]}
    </span>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-12 text-center">
      <Ghost className="ghost-float text-accent" size={36} aria-hidden />
      <h3 className="font-display text-lg">{title}</h3>
      {children && <div className="max-w-md text-sm text-ink-soft">{children}</div>}
    </div>
  );
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-2 text-sm text-ink-soft">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-accent border-t-transparent" />
      {label}…
    </div>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="font-display text-3xl tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-ink-soft">{subtitle}</p>}
      </div>
      {actions}
    </header>
  );
}
