import { locale, t } from "./i18n";
import type { Risk } from "./types";

export function fmtDate(iso: string | null | undefined, opts: Intl.DateTimeFormatOptions = { month: "short", day: "numeric" }): string {
  if (!iso) return t("No date");
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y!, (m ?? 1) - 1, d ?? 1).toLocaleDateString(locale(), opts);
}

export function daysBetween(a: string, b: string): number {
  const pa = a.split("-").map(Number);
  const pb = b.split("-").map(Number);
  const da = Date.UTC(pa[0]!, pa[1]! - 1, pa[2]!);
  const db = Date.UTC(pb[0]!, pb[1]! - 1, pb[2]!);
  return Math.round((db - da) / 86_400_000);
}

export function relative(today: string, iso: string | null): string {
  if (!iso) return "";
  const d = daysBetween(today, iso);
  if (d === 0) return t("today");
  if (d === 1) return t("tomorrow");
  if (d === -1) return t("yesterday");
  return d > 0 ? t("in {n} days", { n: d }) : t("{n} days ago", { n: -d });
}

const RISK_TEXT: Record<Risk, string> = {
  overdue: "Overdue", high: "At risk", medium: "Tight", low: "On track", none: "Plenty of time",
};

export function riskLabel(risk: Risk): string {
  return t(RISK_TEXT[risk]);
}

export function bytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}
