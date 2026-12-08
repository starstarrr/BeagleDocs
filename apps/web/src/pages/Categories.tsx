import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { CalendarDays, Check, FileText, GripVertical, Hand, Pencil, Plus, Sparkles, Trash2, Wand2, X } from "lucide-react";
import { useState, type DragEvent, type FormEvent } from "react";
import { CategoryDot } from "../components/CategoryFilter";
import { Empty, PageHeader, Spinner } from "../components/ui";
import { ApiError, del, patch, post } from "../lib/api";
import { categoryLabel, UNSORTED } from "../lib/categories";
import { fmtDate } from "../lib/format";
import { useCategories, usePlan, useTranslations, useWorkspaceId, useWorkspaces } from "../lib/hooks";
import { t } from "../lib/i18n";
import type { Category, Obligation, Plan } from "../lib/types";
import { Bilingual } from "./Today";

const DRAG_TYPE = "application/x-beagledocs-obligation";

function errorText(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.code === "category_exists") return t("A category with this name already exists.");
    if (e.code === "too_many_categories") return t("You have reached the limit of 30 categories.");
    if (e.code === "rate_limited") return t("Too many requests. Wait a minute and try again.");
  }
  return t("Something went wrong. Try again.");
}

/** A board of the workspace's categories: drag deadlines between them, add, rename and delete categories, or let
 * BeagleDocs sort everything again (what you placed yourself never moves). */
export function CategoriesPage() {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const { data: cats } = useCategories(wsId);
  const { data: plan } = usePlan(wsId, { all: true });
  const { data: workspaces } = useWorkspaces();
  const canWrite = workspaces?.find((w) => w.id === wsId)?.role !== "viewer";
  const titles = useTranslations(wsId, plan?.obligations.map((o) => o.title) ?? []);
  const [dragging, setDragging] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ text: string; error?: boolean } | null>(null);
  const planKey = ["plan", wsId, "all"];

  const refresh = () => {
    for (const key of ["plan", "categories", "graph", "digest"]) void qc.invalidateQueries({ queryKey: [key, wsId] });
  };
  const fail = (e: unknown) => setNotice({ text: errorText(e), error: true });

  const move = useMutation({
    mutationFn: ({ id, categoryId }: { id: string; categoryId: string | null }) =>
      patch(`/workspaces/${wsId}/obligations/${id}`, { category_id: categoryId }),
    onMutate: async ({ id, categoryId }) => {
      await qc.cancelQueries({ queryKey: planKey });
      const prev = qc.getQueryData<Plan>(planKey);
      if (prev) {
        qc.setQueryData<Plan>(planKey, {
          ...prev,
          obligations: prev.obligations.map((o) => (o.id === id ? { ...o, category_id: categoryId, category_source: "user" } : o)),
        });
      }
      return { prev };
    },
    onError: (e, _v, ctx) => {
      if (ctx?.prev) qc.setQueryData(planKey, ctx.prev);
      fail(e);
    },
    onSettled: refresh,
  });
  const create = useMutation({
    mutationFn: (name: string) => post<Category>(`/workspaces/${wsId}/categories`, { name }),
    onSuccess: (c) => { setNotice({ text: t("Added “{name}”. Drag deadlines into it.", { name: c.name }) }); refresh(); },
    onError: fail,
  });
  const rename = useMutation({
    mutationFn: ({ id, name }: { id: string; name: string }) => patch<Category>(`/workspaces/${wsId}/categories/${id}`, { name }),
    onSuccess: refresh,
    onError: fail,
  });
  const remove = useMutation({
    mutationFn: (id: string) => del(`/workspaces/${wsId}/categories/${id}`),
    onSuccess: refresh,
    onError: fail,
  });
  const auto = useMutation({
    mutationFn: () => post<{ pinned: number; model: number; rules: number }>(`/workspaces/${wsId}/categories/auto`, { reset: true }),
    onSuccess: (r) => {
      setNotice({ text: t("Sorted {n} item(s). Anything you moved yourself stayed where you put it.", { n: r.model + r.rules }) });
      refresh();
    },
    onError: fail,
  });

  if (!cats || !plan) return <Spinner />;
  const open = plan.obligations.filter((o) => o.status === "open");
  const known = new Set(cats.categories.map((c) => c.id));
  const byCategory = new Map<string, Obligation[]>();
  for (const o of open) {
    const key = o.category_id && known.has(o.category_id) ? o.category_id : UNSORTED;
    byCategory.set(key, [...(byCategory.get(key) ?? []), o]);
  }
  for (const list of byCategory.values()) list.sort((a, b) => (a.due_date ?? "9999").localeCompare(b.due_date ?? "9999"));
  const unsorted = byCategory.get(UNSORTED) ?? [];
  const onDrop = (categoryId: string | null) => (e: DragEvent) => {
    e.preventDefault();
    const id = e.dataTransfer.getData(DRAG_TYPE) || dragging;
    setDragging(null);
    const item = open.find((o) => o.id === id);
    if (!item || (item.category_id ?? null) === categoryId) return;
    move.mutate({ id: item.id, categoryId });
  };
  const columnProps = { canWrite, dragging, setDragging, categories: cats.categories, titles: titles.map, onMove: (id: string, categoryId: string | null) => move.mutate({ id, categoryId }) };

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("Categories")}
        subtitle={t("BeagleDocs sorts every deadline into a category, so bills don't crowd out your studies. Drag a card to move it; what you move yourself stays put.")}
        actions={canWrite && (
          <button className="btn btn-outline" onClick={() => auto.mutate()} disabled={auto.isPending}>
            <Wand2 size={16} aria-hidden /> {auto.isPending ? t("Sorting…") : t("Sort again automatically")}
          </button>
        )}
      />
      {notice && (
        <div role="status" className={clsx("card flex items-center justify-between gap-3 px-4 py-2 text-sm", notice.error ? "border-l-4 border-l-danger text-danger" : "text-ink-soft")}>
          {notice.text}
          <button className="btn btn-ghost py-1 text-xs" onClick={() => setNotice(null)} aria-label={t("Dismiss")}><X size={14} /></button>
        </div>
      )}
      {open.length === 0 && <Empty title={t("No open deadlines yet")}>{t("Upload documents or connect your email; BeagleDocs will sort what it finds here.")}</Empty>}
      <div className="grid gap-4 [grid-template-columns:repeat(auto-fill,minmax(280px,1fr))]">
        {cats.categories.map((c) => (
          <Column key={c.id} category={c} items={byCategory.get(c.id) ?? []} onDrop={onDrop(c.id)} {...columnProps}
            onRename={(name) => rename.mutate({ id: c.id, name })}
            onDelete={() => {
              if (confirm(t("Delete “{name}”? Its items become unsorted; nothing else is deleted.", { name: categoryLabel(c.name) }))) remove.mutate(c.id);
            }} />
        ))}
        {(unsorted.length > 0 || dragging) && (
          <Column items={unsorted} onDrop={onDrop(null)} {...columnProps} />
        )}
        {canWrite && <NewCategory onAdd={(name) => create.mutate(name)} busy={create.isPending} />}
      </div>
      <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-ink-faint">
        <span className="inline-flex items-center gap-1"><Sparkles size={13} aria-hidden /> {t("sorted by AI")}</span>
        <span className="inline-flex items-center gap-1"><Hand size={13} aria-hidden /> {t("placed by you")}</span>
        <span>{t("No mark: sorted by keywords.")}</span>
      </p>
    </div>
  );
}

interface ColumnShared {
  canWrite: boolean;
  dragging: string | null;
  setDragging: (id: string | null) => void;
  categories: Category[];
  titles: Record<string, string | null>;
  onMove: (id: string, categoryId: string | null) => void;
}

function Column({ category, items, onDrop, onRename, onDelete, canWrite, dragging, setDragging, categories, titles, onMove }: ColumnShared & {
  category?: Category; items: Obligation[]; onDrop: (e: DragEvent) => void; onRename?: (name: string) => void; onDelete?: () => void;
}) {
  const [over, setOver] = useState(false);
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(category?.name ?? "");
  const label = category ? categoryLabel(category.name) : t("Unsorted");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const next = name.trim();
    if (next && next !== category?.name && next !== label) onRename?.(next); // saving the shown name unchanged is a no-op
    setEditing(false);
  };
  return (
    <section aria-label={label}
      className={clsx("card flex min-h-[180px] flex-col p-3 transition-colors", over && dragging && "border-accent bg-accent-soft", !category && "border-dashed")}
      onDragOver={(e) => { if (!canWrite || !dragging) return; e.preventDefault(); e.dataTransfer.dropEffect = "move"; setOver(true); }}
      onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setOver(false); }}
      onDrop={(e) => { setOver(false); onDrop(e); }}>
      <header className="mb-2 flex items-center gap-2 px-1">
        <CategoryDot category={category} size={10} />
        {editing ? (
          <form onSubmit={submit} className="flex min-w-0 flex-1 items-center gap-1">
            <input className="input min-w-0 flex-1 py-1 text-sm" value={name} maxLength={40} autoFocus aria-label={t("Category name")}
              onChange={(e) => setName(e.target.value)} onKeyDown={(e) => { if (e.key === "Escape") { setName(category?.name ?? ""); setEditing(false); } }} />
            <button className="btn btn-ghost px-2 py-1" aria-label={t("Save")}><Check size={14} /></button>
          </form>
        ) : (
          <h2 className="min-w-0 flex-1 truncate text-[17px] font-medium tracking-tight">{label}</h2>
        )}
        <span className="mono text-xs text-ink-faint">{items.length}</span>
        {category && canWrite && !editing && (
          <>
            <button className="btn btn-ghost px-1.5 py-1" onClick={() => { setName(categoryLabel(category.name)); setEditing(true); }} aria-label={t("Rename {name}", { name: label })}><Pencil size={13} /></button>
            <button className="btn btn-ghost px-1.5 py-1" onClick={onDelete} aria-label={t("Delete {name}", { name: label })}><Trash2 size={13} /></button>
          </>
        )}
      </header>
      <ul className="flex flex-1 flex-col gap-2">
        {items.map((o) => (
          <Card key={o.id} o={o} canWrite={canWrite} dragging={dragging === o.id} setDragging={setDragging} categories={categories} translated={titles[o.title]} onMove={onMove} />
        ))}
        {items.length === 0 && (
          <li className="flex flex-1 items-center justify-center rounded-[12px] border border-dashed border-line px-3 py-6 text-center text-sm text-ink-faint">
            {canWrite ? t("Drag deadlines here") : t("Nothing here")}
          </li>
        )}
      </ul>
    </section>
  );
}

function Card({ o, canWrite, dragging, setDragging, categories, translated, onMove }: {
  o: Obligation; canWrite: boolean; dragging: boolean; setDragging: (id: string | null) => void; categories: Category[];
  translated?: string | null; onMove: (id: string, categoryId: string | null) => void;
}) {
  return (
    <li draggable={canWrite}
      onDragStart={(e) => { e.dataTransfer.setData(DRAG_TYPE, o.id); e.dataTransfer.effectAllowed = "move"; setDragging(o.id); }}
      onDragEnd={() => setDragging(null)}
      className={clsx("group rounded-[12px] border border-line bg-bg p-3 text-sm", canWrite && "cursor-grab active:cursor-grabbing", dragging && "opacity-40")}>
      <div className="flex items-start gap-2">
        {canWrite && <GripVertical size={14} className="mt-0.5 shrink-0 text-ink-faint" aria-hidden />}
        <div className="min-w-0 flex-1">
          <Bilingual original={o.title} translated={translated} className="font-medium leading-snug" />
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-faint">
            <span className="inline-flex items-center gap-1"><CalendarDays size={12} aria-hidden /> {o.due_date ? fmtDate(o.due_date) : t("No fixed date")}</span>
            {o.document_name && <span className="inline-flex min-w-0 items-center gap-1"><FileText size={12} aria-hidden /> <span className="truncate">{o.document_name}</span></span>}
            {o.category_source === "llm" && <span className="inline-flex items-center gap-1" title={t("sorted by AI")}><Sparkles size={12} aria-label={t("sorted by AI")} /></span>}
            {o.category_source === "user" && <span className="inline-flex items-center gap-1" title={t("placed by you")}><Hand size={12} aria-label={t("placed by you")} /></span>}
          </div>
        </div>
      </div>
      {canWrite && (
        // Keyboard and touch users move items here (drag and drop needs a mouse).
        <label className="mt-2 flex items-center gap-2 text-xs text-ink-faint">
          <span className="shrink-0">{t("Move to")}</span>
          <select className="min-w-0 flex-1 rounded-md border border-line bg-transparent px-1.5 py-0.5 text-xs text-ink-soft hover:border-accent"
            value={o.category_id ?? UNSORTED} onChange={(e) => onMove(o.id, e.target.value === UNSORTED ? null : e.target.value)}>
            {categories.map((c) => <option key={c.id} value={c.id}>{categoryLabel(c.name)}</option>)}
            <option value={UNSORTED}>{t("Unsorted")}</option>
          </select>
        </label>
      )}
    </li>
  );
}

function NewCategory({ onAdd, busy }: { onAdd: (name: string) => void; busy: boolean }) {
  const [name, setName] = useState("");
  return (
    <form className="card flex min-h-[180px] flex-col justify-center gap-2 border-dashed p-4"
      onSubmit={(e) => { e.preventDefault(); const n = name.trim(); if (n) { onAdd(n); setName(""); } }}>
      <label className="label" htmlFor="new-category">{t("New category")}</label>
      <input id="new-category" className="input" value={name} maxLength={40} placeholder={t("e.g. Volunteering")} onChange={(e) => setName(e.target.value)} />
      <button className="btn btn-primary self-start" disabled={busy || !name.trim()}><Plus size={16} aria-hidden /> {t("Add category")}</button>
    </form>
  );
}
