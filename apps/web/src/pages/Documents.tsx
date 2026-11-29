import { useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { ArrowLeft, Copy, FileText, Languages, RotateCcw, Trash2, UploadCloud } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type DragEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Empty, PageHeader, Spinner } from "../components/ui";
import { api, del, post, upload } from "../lib/api";
import { bytes, fmtDate } from "../lib/format";
import { useDocuments, useTranslations, useWorkspaceId } from "../lib/hooks";
import { getLang, t } from "../lib/i18n";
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
        setErrors((x) => [...x, `${f.name}: ${e instanceof Error ? e.message : t("upload failed")}`]);
      }
    }
    await qc.invalidateQueries({ queryKey: ["documents", wsId] });
  }

  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); void send(e.dataTransfer.files); };

  return (
    <div className="space-y-6">
      <PageHeader title={t("Documents")} subtitle={t("PDF, Word, email (.eml), HTML, text, or a photo/scan of a letter, up to 20 MB each. Everything stays in this workspace.")} />
      <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
        className={clsx("card flex cursor-pointer flex-col items-center gap-2 border-2 border-dashed p-10 text-center transition", drag && "border-accent bg-accent-soft")}
        onClick={() => input.current?.click()} role="button" tabIndex={0}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") input.current?.click(); }}>
        <UploadCloud size={32} className="text-accent" aria-hidden />
        <p className="font-medium">{t("Drop documents here or click to choose")}</p>
        <p className="text-xs text-ink-faint">{t("Scholarship guides, offer letters, permits, syllabi, statements, emails, phone photos of letters")}</p>
        <input ref={input} type="file" multiple accept={ACCEPT} className="hidden" onChange={(e) => e.target.files && void send(e.target.files)} />
      </div>
      {errors.map((e) => <p key={e} role="alert" className="text-sm text-danger">{e}</p>)}
      {isLoading ? <Spinner /> : !docs?.length ? (
        <Empty art title={t("Your paper trail is empty")}>{t("Upload your first document above.")}</Empty>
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
          <div className="text-xs text-ink-faint">{bytes(d.size_bytes)} · {fmtDate(d.created_at.slice(0, 10))}{d.page_count ? ` · ${t("{n} page(s)", { n: d.page_count })}` : ""}</div>
        </div>
        <StatusPill d={d} />
      </div>
      {d.summary && <p className="line-clamp-3 text-sm text-ink-soft">{d.summary}</p>}
      {d.duplicate_of && <p className="inline-flex items-center gap-1 text-xs text-warn"><Copy size={12} /> {t("Near-duplicate of another document; its deadlines were not counted twice.")}</p>}
      {d.status === "failed" && <p className="text-xs text-danger">{ERROR_TEXT[d.error_code ?? ""] ? t(ERROR_TEXT[d.error_code ?? ""]!) : t("Could not read this file ({code}).", { code: d.error_code ?? "" })}</p>}
      <div className="mt-auto flex gap-1 pt-1">
        <button className="btn btn-ghost px-2 py-1 text-xs" onClick={async () => { await post(`/workspaces/${wsId}/documents/${d.id}/reprocess`); refresh(); }}><RotateCcw size={12} /> {t("Re-read")}</button>
        <button className="btn btn-ghost px-2 py-1 text-xs" onClick={async () => { if (confirm(t("Delete {name} and its obligations?", { name: d.filename }))) { await del(`/workspaces/${wsId}/documents/${d.id}`); refresh(); } }}><Trash2 size={12} /> {t("Delete")}</button>
      </div>
    </li>
  );
}

function StatusPill({ d }: { d: DocumentItem }) {
  if (d.status === "ready") return <span className="rounded-full bg-ok-soft px-2 py-0.5 text-xs text-ok">{t("{n} found", { n: d.obligation_count })}</span>;
  if (d.status === "failed") return <span className="rounded-full bg-danger-soft px-2 py-0.5 text-xs text-danger">{t("Failed")}</span>;
  return <span className="rounded-full bg-accent-soft px-2 py-0.5 text-xs text-accent">{t("Reading…")}</span>;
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
      spans.push({ obligation_id: "cited", start: focusStart, end: Number(params.get("end")), title: t("Cited passage"), kind: "task", due_date: null });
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

  const [parallel, setParallel] = useState(false);
  const paragraphs = useMemo(
    () => (doc ? doc.text.split(/\n\s*\n/).map((s) => s.trim()).filter(Boolean).slice(0, 120) : []),
    [doc],
  );
  const paraTr = useTranslations(wsId, paragraphs, parallel);
  const titleTr = useTranslations(wsId, doc?.highlights.map((h) => h.title) ?? []);
  const zh = getLang() === "zh";

  if (isLoading || !doc) return <Spinner />;
  return (
    <div className="space-y-4">
      <button className="btn btn-ghost px-2" onClick={() => navigate(`/w/${wsId}/documents`)}><ArrowLeft size={16} /> {t("Documents")}</button>
      <PageHeader title={doc.filename} subtitle={doc.summary}
        actions={zh ? (
          <button className={parallel ? "btn btn-primary" : "btn btn-outline"} onClick={() => setParallel((v) => !v)} aria-pressed={parallel}>
            <Languages size={16} aria-hidden /> {parallel ? t("Show original only") : t("Show side by side")}
          </button>
        ) : undefined} />
      {parallel && (
        <p className="text-sm text-ink-faint">
          {paraTr.loading ? t("Translating…") : paraTr.unavailable ? t("Translation is not available right now; showing the original.") : t("Machine translation; the original is authoritative")}
        </p>
      )}
      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        {parallel ? (
          <article className="card max-h-[75vh] space-y-5 overflow-y-auto p-8 text-base leading-7" aria-label={t("Document text")}>
            {paragraphs.map((para, i) => (
              <div key={i} className="space-y-1">
                <p className="whitespace-pre-wrap text-ink-soft" lang="en">{para}</p>
                {paraTr.map[para] && paraTr.map[para] !== para && <p className="whitespace-pre-wrap border-l-2 border-accent pl-3 text-ink">{paraTr.map[para]}</p>}
              </div>
            ))}
          </article>
        ) : (
        <article className="card max-h-[75vh] overflow-y-auto whitespace-pre-wrap p-8 text-base leading-7 text-ink-soft" aria-label={t("Document text")}>
          {segments.map((s, i) => s.h ? (
            <mark key={i} id={`ev-${s.h.start}`} className={clsx("evidence", active === s.h.start && "active")} title={s.h.title}
              onClick={() => setActive(s.h!.start)}>{s.text}</mark>
          ) : <span key={i}>{s.text}</span>)}
        </article>
        )}
        <aside className="space-y-2">
          <h2 className="label">{t("Found in this document")}</h2>
          {doc.highlights.length === 0 && <p className="text-sm text-ink-soft">{t("No obligations found.")}</p>}
          {doc.highlights.map((h) => (
            <button key={h.obligation_id} onClick={() => setActive(h.start)}
              className={clsx("card block w-full p-3 text-left text-sm hover:border-accent", active === h.start && "border-accent")}>
              <div className="font-medium">{titleTr.map[h.title] && titleTr.map[h.title] !== h.title ? <>{titleTr.map[h.title]}<span className="block text-xs font-normal text-ink-faint" lang="en">{h.title}</span></> : h.title}</div>
              <div className="text-xs text-ink-faint">{t(h.kind.charAt(0).toUpperCase() + h.kind.slice(1))}{h.due_date ? ` · ${fmtDate(h.due_date)}` : ""}</div>
            </button>
          ))}
        </aside>
      </div>
    </div>
  );
}
