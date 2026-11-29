import clsx from "clsx";
import { AlertTriangle, CheckCircle2, Clock, FileSearch } from "lucide-react";
import type { ReactNode } from "react";
import { riskLabel } from "../lib/format";
import { t } from "../lib/i18n";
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
    <span className={clsx("inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium", styles[risk])}>
      <Icon size={12} aria-hidden /> {riskLabel(risk)}
    </span>
  );
}

const KIND_LABEL: Record<Kind, string> = {
  deadline: "Deadline", requirement: "Requirement", payment: "Payment", renewal: "Renewal",
  appointment: "Appointment", task: "Task",
};

export function KindTag({ kind }: { kind: Kind }) {
  return (
    <span className="inline-flex items-center rounded-md border border-line px-2 py-0.5 text-xs font-medium text-ink-faint">
      {t(KIND_LABEL[kind])}
    </span>
  );
}

export function Empty({ title, children, art = false }: { title: string; children?: ReactNode; art?: boolean }) {
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-12 text-center">
      {art ? (
        <img className="art mb-2 w-full max-w-[320px]" src="/brand/sorting.webp" srcSet="/brand/sorting-480.webp 480w, /brand/sorting.webp 960w" sizes="320px" width={960} height={720} alt="" aria-hidden />
      ) : (
        <FileSearch className="text-ink-faint" size={32} strokeWidth={1.5} aria-hidden />
      )}
      <h3 className="text-xl">{title}</h3>
      {children && <div className="max-w-md text-sm text-ink-soft">{children}</div>}
    </div>
  );
}

export function Spinner({ label }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-2 text-sm text-ink-soft">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-accent border-t-transparent" />
      {label ?? t("Loading")}…
    </div>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-[32px] leading-tight md:text-[40px]">{title}</h1>
        {subtitle && <p className="mt-2 max-w-[62ch] text-base text-ink-faint">{subtitle}</p>}
      </div>
      {actions}
    </header>
  );
}
