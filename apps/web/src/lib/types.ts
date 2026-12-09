export type Risk = "none" | "low" | "medium" | "high" | "overdue";
export type Kind = "deadline" | "requirement" | "payment" | "renewal" | "appointment" | "task";

export interface User { id: string; email: string; display_name: string; is_demo: boolean; language?: "en" | "zh" }
export interface Workspace { id: string; name: string; pack: string; timezone: string; role: string; starter_questions: string[] }
export interface DocumentItem {
  id: string; filename: string; mime: string; size_bytes: number; status: "queued" | "processing" | "ready" | "failed";
  error_code: string | null; page_count: number; summary: string; duplicate_of: string | null; created_at: string;
  obligation_count: number;
}
export interface Highlight { obligation_id: string; start: number; end: number; title: string; kind: Kind; due_date: string | null }
export interface DocumentDetail extends DocumentItem { text: string; highlights: Highlight[] }
export interface Obligation {
  id: string; title: string; kind: Kind; due_date: string | null; due_text: string; duration_days: number;
  status: "open" | "done" | "dismissed"; confidence: number; amount: number | null; currency: string | null;
  document_id: string | null; document_name: string | null; evidence_quote: string; evidence_start: number | null;
  evidence_end: number | null; page: number | null; source: string; latest_start: string | null;
  slack_days: number | null; risk: Risk; critical: boolean; depends_on: string[];
  assignee_id?: string | null; assignee_name?: string | null;
  category_id?: string | null; category_source?: "rule" | "llm" | "user" | null;
}
export interface Category { id: string; name: string; position: number; count: number }
export interface Categories { categories: Category[]; unsorted: number }
export interface Member { user_id: string; display_name: string; email: string; role: "owner" | "editor" | "viewer"; is_you: boolean }
export interface Conflict { kind: "infeasible" | "order" | "overload"; message: string; obligation_ids: string[]; day: string | null; severity: string; category_ids?: (string | null)[] }
export interface Plan {
  today: string; obligations: Obligation[]; conflicts: Conflict[]; critical_path: string[]; focus: string[];
  engine: string; stats: Record<string, number>;
}
export interface GraphNode { id: string; type: "document" | "obligation" | "entity"; label: string; kind?: string; risk?: Risk; due?: string | null; critical?: boolean; category_id?: string | null }
export interface GraphEdge { source: string; target: string; type: "states" | "depends_on" | "mentions" | "conflicts"; message?: string }
export interface Citation { label: string; chunk_id: number | null; document_id: string; filename: string; page: number; quote: string; start: number | null; end: number | null }
export interface Approval { id: string; action: string; title: string; payload: Record<string, unknown>; status: string; result: Record<string, unknown>; created_at?: string }
export interface Fact { id: string; text: string; source: string; created_at: string }
export interface Meta { version: string; engine: string; llm_provider: string; llm_available: boolean; demo_enabled: boolean; gmail_available?: boolean }

export type AgentEvent =
  | { type: "start"; run_id: string; provider: string }
  | { type: "tool_call"; step: number; tool: string; input: Record<string, unknown>; effect: string }
  | { type: "tool_result"; step: number; tool: string; summary: string; ms: number; error: boolean }
  | ({ type: "approval" } & Approval)
  | { type: "verify"; ok: boolean; issues: string }
  | { type: "answer"; text: string; citations: Citation[]; degraded: boolean }
  | { type: "error"; message: string }
  | { type: "done"; run_id: string; ms: number; tokens: { in: number; out: number } };

export interface DigestItem { id: string; title: string; due_date: string | null; latest_start: string | null; document_name: string | null; risk: Risk }
export interface Digest {
  headline: string;
  sections: { overdue: DigestItem[]; start_today: DigestItem[]; due_this_week: DigestItem[]; conflicts: Conflict[] };
  text: string;
  html: string;
}
