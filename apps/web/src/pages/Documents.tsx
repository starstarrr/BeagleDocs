import { useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { ArrowLeft, Copy, FileText, RotateCcw, Trash2, UploadCloud } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type DragEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Empty, PageHeader, Spinner } from "../components/ui";
import { api, del, post, upload } from "../lib/api";
import { bytes, fmtDate } from "../lib/format";
import { useDocuments, useWorkspaceId } from "../lib/hooks";
import type { DocumentDetail, DocumentItem } from "../lib/types";

const ACCEPT = ".pdf,.docx,.txt,.md,.html,.htm,.eml,.png,.jpg,.jpeg,.tif,.tiff";

const ERROR_TEXT: Record<string, string> = {
  ocr_not_configured: "This looks like a scan or photo. Text recognition (OCR) is not switched on for this server yet.",
  ocr_failed: "Text recognition could not read this file.",
  no_text: "No readable text was found.",
  pdf_encrypted: "This PDF is password-protected.",
  too_many_pages: "This file has too many pages.",
  parse_timeout: "Reading this file took too long.",
};

export function Documents() {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const { data: docs, isLoading } = useDocuments(wsId);
  const [drag, setDrag] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const input = useRef<HTMLInputElement>(null);

  async function send(files: FileList | File[]) {
    setErrors([]);
    for (const f of Array.from(files)) {
      try {
        await upload<DocumentItem>(`/workspaces/${wsId}/documents`, f);
      } catch (e) {
        setErrors((x) => [...x, `${f.name}: ${e instanceof Error ? e.message : "upload failed"}`]);
      }
    }
    await qc.invalidateQueries({ queryKey: ["documents", wsId] });
  }

  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); void send(e.dataTransfer.files); };

  return (
    <div className="space-y-6">
      <PageHeader title="Documents" subtitle="PDF, Word, email (.eml), HTML, text, or a photo/scan of a letter, up to 20 MB each. Everything stays in this workspace." />
      <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
        className={clsx("card flex cursor-pointer flex-col items-center gap-2 border-2 border-dashed p-10 text-center transition", drag && "border-accent bg-accent-soft")}
        onClick={() => input.current?.click()} role="button" tabIndex={0}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") input.current?.click(); }}>
        <UploadCloud size={32} className="text-accent" aria-hidden />
        <p className="font-medium">Drop documents here or click to choose</p>
        <p className="text-xs text-ink-faint">Scholarship guides, offer letters, permits, syllabi, statements, emails, phone photos of letters</p>
        <input ref={input} type="file" multiple accept={ACCEPT} className="hidden" onChange={(e) => e.target.files && void send(e.target.files)} />
      </div>
      {errors.map((e) => <p key={e} role="alert" className="text-sm text-danger">{e}</p>)}
      {isLoading ? <Spinner /> : !docs?.length ? (
        <Empty title="Your paper trail is empty">Upload your first document above.</Empty>
      ) : (
        <ul className="grid gap-3 md:grid-cols-2">
          {docs.map((d) => <DocCard key={d.id} d={d} />)}
        </ul>
      )}
    </div>
  );
}

function DocCard({ d }: { d: DocumentItem }) {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const busy = d.status === "queued" || d.status === "processing";
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["documents", wsId] });
    qc.invalidateQueries({ queryKey: ["plan", wsId] });
  };
  return (
    <li className="card flex flex-col gap-2 p-4">
      <div className="flex items-start gap-3">
        <FileText className={clsx("mt-0.5 shrink-0", busy ? "processing rounded text-accent" : "text-ink-faint")} size={20} aria-hidden />
        <div className="min-w-0 flex-1">
          <Link to={d.id} className="block truncate font-medium hover:text-accent">{d.filename}</Link>
          <div className="text-xs text-ink-faint">{bytes(d.size_bytes)} · {fmtDate(d.created_at.slice(0, 10))}{d.page_count ? ` · ${d.page_count} page(s)` : ""}</div>
        </div>
        <StatusPill d={d} />
      </div>
      {d.summary && <p className="line-clamp-3 text-sm text-ink-soft">{d.summary}</p>}
      {d.duplicate_of && <p className="inline-flex items-center gap-1 text-xs text-warn"><Copy size={12} /> Near-duplicate of another document; its deadlines were not counted twice.</p>}
      {d.status === "failed" && <p className="text-xs text-danger">{ERROR_TEXT[d.error_code ?? ""] ?? `Could not read this file (${d.error_code}).`}</p>}
      <div className="mt-auto flex gap-1 pt-1">
        <button className="btn btn-ghost px-2 py-1 text-xs" onClick={async () => { await post(`/workspaces/${wsId}/documents/${d.id}/reprocess`); refresh(); }}><RotateCcw size={12} /> Re-read</button>
        <button className="btn btn-ghost px-2 py-1 text-xs" onClick={async () => { if (confirm(`Delete ${d.filename} and its obligations?`)) { await del(`/workspaces/${wsId}/documents/${d.id}`); refresh(); } }}><Trash2 size={12} /> Delete</button>
      </div>
    </li>
  );
}

function StatusPill({ d }: { d: DocumentItem }) {
  if (d.status === "ready") return <span className="rounded-full bg-ok-soft px-2 py-0.5 text-xs text-ok">{d.obligation_count} found</span>;
  if (d.status === "failed") return <span className="rounded-full bg-danger-soft px-2 py-0.5 text-xs text-danger">Failed</span>;
  return <span className="rounded-full bg-accent-soft px-2 py-0.5 text-xs text-accent">Reading…</span>;
}

export function DocumentView() {
  const wsId = useWorkspaceId();
  const { docId } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { data: doc, isLoading } = useQuery({
    queryKey: ["document", wsId, docId],
    queryFn: () => api<DocumentDetail>(`/workspaces/${wsId}/documents/${docId}`),
    enabled: !!docId,
  });
  const focusStart = params.get("start") ? Number(params.get("start")) : null;
  const [active, setActive] = useState<number | null>(focusStart);

  const segments = useMemo(() => {
    if (!doc) return [];
    const spans = [...doc.highlights].filter((h) => h.start != null).sort((a, b) => a.start - b.start);
    if (focusStart != null && params.get("end") && !spans.some((s) => s.start === focusStart)) {
      spans.push({ obligation_id: "cited", start: focusStart, end: Number(params.get("end")), title: "Cited passage", kind: "task", due_date: null });
      spans.sort((a, b) => a.start - b.start);
    }
    const out: { text: string; h?: (typeof spans)[number] }[] = [];
    let pos = 0;
    for (const h of spans) {
      if (h.start < pos) continue;
      out.push({ text: doc.text.slice(pos, h.start) });
      out.push({ text: doc.text.slice(h.start, h.end), h });
      pos = h.end;
    }
    out.push({ text: doc.text.slice(pos) });
    return out;
  }, [doc, focusStart, params]);

  useEffect(() => {
    if (active == null) return;
    document.getElementById(`ev-${active}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [active, segments]);

  if (isLoading || !doc) return <Spinner />;
  return (
    <div className="space-y-4">
      <button className="btn btn-ghost px-2" onClick={() => navigate(`/w/${wsId}/documents`)}><ArrowLeft size={16} /> Documents</button>
      <PageHeader title={doc.filename} subtitle={doc.summary} />
      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        <article className="card max-h-[75vh] overflow-y-auto whitespace-pre-wrap p-6 font-serif text-[15px] leading-7" aria-label="Document text">
          {segments.map((s, i) => s.h ? (
            <mark key={i} id={`ev-${s.h.start}`} className={clsx("evidence", active === s.h.start && "active")} title={s.h.title}
              onClick={() => setActive(s.h!.start)}>{s.text}</mark>
          ) : <span key={i}>{s.text}</span>)}
        </article>
        <aside className="space-y-2">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-ink-faint">Found in this document</h2>
          {doc.highlights.length === 0 && <p className="text-sm text-ink-soft">No obligations found.</p>}
          {doc.highlights.map((h) => (
            <button key={h.obligation_id} onClick={() => setActive(h.start)}
              className={clsx("card block w-full p-3 text-left text-sm hover:border-accent", active === h.start && "border-accent")}>
              <div className="font-medium">{h.title}</div>
              <div className="text-xs text-ink-faint">{h.kind}{h.due_date ? ` · ${fmtDate(h.due_date)}` : ""}</div>
            </button>
          ))}
        </aside>
      </div>
    </div>
  );
}
