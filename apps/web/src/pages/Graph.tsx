import { useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import { forceCollide, forceLink, forceManyBody, forceSimulation, forceX, forceY, type SimulationLinkDatum, type SimulationNodeDatum } from "d3-force";
import { Maximize2, Minimize2, Minus, Plus, Scan } from "lucide-react";
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { CategoryFilterBar } from "../components/CategoryFilter";
import { Empty, PageHeader, Spinner } from "../components/ui";
import { api } from "../lib/api";
import { useCategoryQuery, useTranslations, useWorkspaceId } from "../lib/hooks";
import { t } from "../lib/i18n";
import type { GraphEdge, GraphNode } from "../lib/types";

type N = GraphNode & SimulationNodeDatum & { r: number; label2: string };
type L = SimulationLinkDatum<N> & { type: GraphEdge["type"]; message?: string };
interface Layout { nodes: N[]; links: L[]; neighbours: Map<string, Set<string>>; bounds: { x0: number; y0: number; x1: number; y1: number } }
interface View { k: number; x: number; y: number }

const COLOR: Record<string, string> = { document: "var(--ink-soft)", entity: "var(--ok)", obligation: "var(--accent)" };
const FONT = 13; // on-screen px at any zoom (DESIGN.md: nothing under 13px)
const K_MIN = 0.3;
const K_MAX = 3;
const LABELS_AT = 0.95; // below this zoom only documents, at-risk items (and programs from 0.75) are labelled

/** Rough on-screen width of a label at 13px: CJK characters are about twice as wide as Latin ones. */
function textWidth(s: string): number {
  let w = 0;
  for (const ch of s) w += /[\u2e80-\u9fff\uff00-\uffef]/.test(ch) ? FONT : FONT * 0.56;
  return w;
}

function clip(s: string, maxWidth: number): string {
  if (textWidth(s) <= maxWidth) return s;
  let out = "";
  for (const ch of s) {
    if (textWidth(out + ch + "…") > maxWidth) break;
    out += ch;
  }
  return out.trimEnd() + "…";
}

/** Split a label into at most `lines` lines of about `width` px. */
function wrap(s: string, width: number, lines: number): string[] {
  const words = /[\u2e80-\u9fff]/.test(s) ? [...s] : s.split(/\s+/);
  const joiner = /[\u2e80-\u9fff]/.test(s) ? "" : " ";
  const out: string[] = [];
  let cur = "";
  for (const w of words) {
    const next = cur ? cur + joiner + w : w;
    if (textWidth(next) > width && cur) {
      out.push(cur);
      cur = w;
      if (out.length === lines) break;
    } else cur = next;
  }
  if (out.length < lines && cur) out.push(cur);
  const shown = out.join(joiner);
  if (shown.length < s.length && out.length) out[out.length - 1] = clip(out[out.length - 1]! + "…", width);
  return out;
}

const LABEL_WIDTH: Record<GraphNode["type"], number> = { document: 160, obligation: 170, entity: 150 };

function buildLayout(data: { nodes: GraphNode[]; edges: GraphEdge[] }, labels: Record<string, string | null>): Layout {
  const nodes: N[] = data.nodes.map((n) => ({
    ...n,
    r: n.type === "document" ? 15 : n.type === "obligation" ? 9 : 7,
    label2: (n.type === "obligation" && labels[n.label]) || n.label,
  }));
  const ids = new Set(nodes.map((n) => n.id));
  const links: L[] = data.edges.filter((e) => ids.has(e.source) && ids.has(e.target)).map((e) => ({ ...e }));
  const neighbours = new Map<string, Set<string>>(nodes.map((n) => [n.id, new Set<string>()]));
  for (const l of links) {
    neighbours.get(l.source as string)?.add(l.target as string);
    neighbours.get(l.target as string)?.add(l.source as string);
  }
  // Roomy on purpose: strong repulsion and a collision radius that leaves space for each node's label.
  const sim = forceSimulation(nodes)
    .force("link", forceLink<N, L>(links).id((d) => d.id)
      .distance((l) => (l.type === "depends_on" ? 160 : l.type === "conflicts" ? 170 : l.type === "states" ? 140 : 180))
      .strength((l) => (l.type === "conflicts" ? 0.15 : l.type === "mentions" ? 0.25 : 0.6)))
    .force("charge", forceManyBody<N>().strength((n) => (n.type === "document" ? -1100 : -650)).distanceMax(700))
    .force("collide", forceCollide<N>((n) => Math.max(n.r + 10, Math.min(textWidth(n.label2), LABEL_WIDTH[n.type]) * 0.5 + 6)).strength(1).iterations(3))
    .force("x", forceX(0).strength(0.035))
    .force("y", forceY(0).strength(0.05))
    .stop();
  for (let i = 0; i < 420; i++) sim.tick();
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const n of nodes) {
    const half = Math.min(textWidth(n.label2), LABEL_WIDTH[n.type]) / 2;
    x0 = Math.min(x0, n.x! - half); x1 = Math.max(x1, n.x! + half);
    y0 = Math.min(y0, n.y! - n.r - 4); y1 = Math.max(y1, n.y! + n.r + 34);
  }
  return { nodes, links, neighbours, bounds: { x0, y0, x1, y1 } };
}

function fit(layout: Layout, w: number, h: number): View {
  const { x0, y0, x1, y1 } = layout.bounds;
  const pad = 40;
  const k = Math.max(K_MIN, Math.min(1.25, (w - pad * 2) / Math.max(1, x1 - x0), (h - pad * 2) / Math.max(1, y1 - y0)));
  return { k, x: w / 2 - k * (x0 + x1) / 2, y: h / 2 - k * (y0 + y1) / 2 };
}

export function GraphPage() {
  const wsId = useWorkspaceId();
  const q = useCategoryQuery(wsId);
  const { data, isLoading } = useQuery({
    queryKey: ["graph", wsId, q || "all"],
    queryFn: () => api<{ nodes: GraphNode[]; edges: GraphEdge[] }>(`/workspaces/${wsId}/graph${q}`),
    placeholderData: (prev, prevQuery) => (prevQuery?.queryKey[1] === wsId ? prev : undefined),
  });
  const titles = useTranslations(wsId, data?.nodes.filter((n) => n.type === "obligation").map((n) => n.label) ?? []);
  const layout = useMemo(() => (data ? buildLayout(data, titles.map) : null), [data, titles.map]);
  const [full, setFull] = useState(false);

  if (isLoading || !data) return <Spinner />;
  const header = <PageHeader title={t("Context graph")} subtitle={t("Documents, the obligations they state, the programs they share, and the dependencies between them. Red dashed lines are conflicts.")} />;
  if (!data.nodes.length) {
    return <div className="space-y-4">{header}<CategoryFilterBar wsId={wsId} /><Empty title={t("No graph yet")}>{t("Upload documents to see how they connect.")}</Empty></div>;
  }
  return (
    <div className="space-y-4">
      {header}
      <CategoryFilterBar wsId={wsId} />
      <GraphLegend />
      {layout && <GraphCanvas layout={layout} wsId={wsId} full={false} onToggleFull={() => setFull(true)} />}
      <p className="text-sm text-ink-faint">{t("Drag to move around. Pinch, or hold Ctrl/⌘ and scroll, to zoom; zoom in to read every label. Open the full-screen view for the whole picture.")}</p>
      {full && layout && createPortal(
        <div className="fixed inset-0 z-[60] flex flex-col gap-3 bg-bg p-4 md:p-6" role="dialog" aria-modal="true" aria-label={t("Context graph")}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-[22px] font-medium tracking-tight">{t("Context graph")}</h2>
            <GraphLegend />
          </div>
          <GraphCanvas layout={layout} wsId={wsId} full onToggleFull={() => setFull(false)} />
        </div>,
        document.body,
      )}
    </div>
  );
}

function GraphLegend() {
  return (
    <div className="flex flex-wrap gap-4 text-sm text-ink-soft">
      <Legend color={COLOR.document!} label={t("Document")} square />
      <Legend color={COLOR.obligation!} label={t("Obligation")} />
      <Legend color="var(--danger)" label={t("At risk")} />
      <Legend color={COLOR.entity!} label={t("Program / organization")} />
      <span className="inline-flex items-center gap-1.5"><span className="h-0.5 w-6 bg-accent" /> {t("depends on")}</span>
      <span className="inline-flex items-center gap-1.5"><span className="h-0.5 w-6 border-t-2 border-dashed border-danger" /> {t("conflict")}</span>
    </div>
  );
}

function Legend({ color, label, square = false }: { color: string; label: string; square?: boolean }) {
  return <span className="inline-flex items-center gap-1.5"><span className={clsx("h-3 w-3", square ? "rounded-[3px] border-2" : "rounded-full")} style={square ? { borderColor: color } : { background: color }} /> {label}</span>;
}

function GraphCanvas({ layout, wsId, full, onToggleFull }: { layout: Layout; wsId: string; full: boolean; onToggleFull: () => void }) {
  const navigate = useNavigate();
  const box = useRef<HTMLDivElement>(null);
  const svg = useRef<SVGSVGElement>(null);
  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  // The view is the fitted one until the reader zooms or pans; new data or a new canvas size fits again.
  const [manual, setManual] = useState<{ view: View; layout: Layout; size: { w: number; h: number } } | null>(null);
  const fitted = useMemo(() => (size ? fit(layout, size.w, size.h) : null), [layout, size]);
  const view = manual && manual.layout === layout && manual.size === size ? manual.view : fitted;
  const setView = useCallback((next: (v: View) => View) => {
    if (view && size) setManual({ view: next(view), layout, size });
  }, [view, size, layout]);
  const [hover, setHover] = useState<N | null>(null);
  const [panning, setPanning] = useState(false);
  const drag = useRef<{ px: number; py: number; vx: number; vy: number; moved: boolean } | null>(null);

  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    const measure = () => setSize({ w: el.clientWidth, h: el.clientHeight });
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const zoomAt = useCallback((factor: number, cx?: number, cy?: number) => {
    if (!size) return;
    setView((v) => {
      const k = Math.max(K_MIN, Math.min(K_MAX, v.k * factor));
      const px = cx ?? size.w / 2, py = cy ?? size.h / 2;
      return { k, x: px - ((px - v.x) * k) / v.k, y: py - ((py - v.y) * k) / v.k };
    });
  }, [size, setView]);

  // Wheel zoom needs a non-passive listener. Inline, only pinch / Ctrl+scroll zooms so the page still scrolls.
  useEffect(() => {
    const el = svg.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      if (!full && !e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      const r = el.getBoundingClientRect();
      zoomAt(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0025)), e.clientX - r.left, e.clientY - r.top);
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [full, zoomAt]);

  useEffect(() => {
    if (!full) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onToggleFull(); };
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKey);
    return () => { window.removeEventListener("keydown", onKey); document.body.style.overflow = overflow; };
  }, [full, onToggleFull]);

  const onPointerDown = (e: ReactPointerEvent) => {
    if (!view || e.button !== 0) return;
    drag.current = { px: e.clientX, py: e.clientY, vx: view.x, vy: view.y, moved: false };
  };
  const onPointerMove = (e: ReactPointerEvent) => {
    const d = drag.current;
    if (!d) return;
    const dx = e.clientX - d.px, dy = e.clientY - d.py;
    if (!d.moved) {
      if (Math.hypot(dx, dy) < 4) return;
      // Capture only once it is a drag, so a plain click still reaches the node under the pointer.
      d.moved = true;
      (e.currentTarget as Element).setPointerCapture(e.pointerId);
      setPanning(true);
      setHover(null);
    }
    setView((v) => ({ ...v, x: d.vx + dx, y: d.vy + dy }));
  };
  const onPointerUp = () => {
    setPanning(false);
    window.setTimeout(() => { drag.current = null; }, 0); // the click that follows a drag must still see it
  };
  const open = (n: N) => {
    if (drag.current?.moved) return;
    if (n.type === "document") navigate(`/w/${wsId}/documents/${n.id}`);
  };

  const k = view?.k ?? 1;
  const focus = hover ? layout.neighbours.get(hover.id) : undefined;
  const dim = (id: string) => hover != null && id !== hover.id && !focus?.has(id);
  const inConflict = useMemo(() => new Set(layout.links.filter((l) => l.type === "conflicts").flatMap((l) => [(l.source as N).id, (l.target as N).id])), [layout]);
  // Labels are a fixed 13px on screen, so their room between nodes grows and shrinks with the zoom: shorter labels
  // in the overview, longer ones (up to two lines) when zoomed in, the full text on hover.
  const labelWidth = (n: N) => LABEL_WIDTH[n.type] * Math.max(0.8, k);
  const showLabel = (n: N) =>
    k >= LABELS_AT || n.type === "document" || (n.type === "entity" && k >= 0.75) ||
    n.risk === "high" || n.risk === "overdue" || inConflict.has(n.id) || hover?.id === n.id || !!focus?.has(n.id);

  return (
    <div ref={box} className={clsx("card relative select-none overflow-hidden", full ? "min-h-0 flex-1" : "h-[min(72vh,720px)] min-h-[480px]")}>
      <div className="absolute right-3 top-3 z-[1] flex flex-col gap-1.5">
        <CtrlButton label={t("Zoom in")} onClick={() => zoomAt(1.3)}><Plus size={16} /></CtrlButton>
        <CtrlButton label={t("Zoom out")} onClick={() => zoomAt(1 / 1.3)}><Minus size={16} /></CtrlButton>
        <CtrlButton label={t("Fit to screen")} onClick={() => setManual(null)}><Scan size={16} /></CtrlButton>
        <CtrlButton label={full ? t("Exit full screen") : t("Full screen")} onClick={onToggleFull}>{full ? <Minimize2 size={16} /> : <Maximize2 size={16} />}</CtrlButton>
      </div>
      {size && view && (
        <svg ref={svg} width={size.w} height={size.h} className={clsx("block touch-none", panning ? "cursor-grabbing" : "cursor-grab")} role="img" aria-label={t("Context graph")}
          onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerCancel={onPointerUp}>
          <g transform={`translate(${view.x},${view.y}) scale(${k})`}>
            {layout.links.map((l, i) => {
              const s = l.source as N, tg = l.target as N;
              const dx = tg.x! - s.x!, dy = tg.y! - s.y!;
              const len = Math.hypot(dx, dy) || 1;
              const end = l.type === "depends_on" ? tg.r + 3 / k + 6 / k : 0;
              const stroke = l.type === "conflicts" ? "var(--danger)" : l.type === "depends_on" ? "var(--accent)" : "var(--line-strong)";
              const faded = hover != null && s.id !== hover.id && tg.id !== hover.id;
              return (
                <g key={i} opacity={faded ? 0.12 : 1}>
                  <line x1={s.x} y1={s.y} x2={tg.x! - (dx / len) * end} y2={tg.y! - (dy / len) * end} stroke={stroke}
                    strokeWidth={(l.type === "depends_on" || l.type === "conflicts" ? 2 : 1) / k} strokeDasharray={l.type === "conflicts" ? `${6 / k} ${4 / k}` : undefined} />
                  {l.type === "depends_on" && <Arrow x={tg.x! - (dx / len) * (tg.r + 3 / k)} y={tg.y! - (dy / len) * (tg.r + 3 / k)} angle={Math.atan2(dy, dx)} k={k} />}
                </g>
              );
            })}
            {layout.nodes.map((n) => {
              const risky = n.risk === "high" || n.risk === "overdue";
              const lines = showLabel(n) ? (hover?.id === n.id ? wrap(n.label2, 260 * Math.max(1, k), 4) : k >= 1.5 ? wrap(n.label2, labelWidth(n), 2) : [clip(n.label2, labelWidth(n))]) : [];
              return (
                <g key={n.id} transform={`translate(${n.x},${n.y})`} opacity={dim(n.id) ? 0.18 : 1} className={n.type === "document" ? "cursor-pointer" : undefined}
                  onPointerEnter={() => !panning && setHover(n)} onPointerLeave={() => setHover(null)} onClick={() => open(n)}>
                  {n.type === "document"
                    ? <rect x={-11} y={-14} width={22} height={28} rx={3} fill="var(--bg-elev)" stroke={COLOR.document} strokeWidth={2 / k} />
                    : <circle r={n.r} fill={n.type === "obligation" ? (risky ? "var(--danger)" : COLOR.obligation) : COLOR.entity}
                        stroke={n.critical ? "var(--ink)" : "var(--bg-elev)"} strokeWidth={(n.critical ? 2.5 : 1.5) / k} />}
                  {lines.length > 0 && (
                    <text y={n.r + 6 + FONT / k} textAnchor="middle" fontSize={FONT / k} fill={hover?.id === n.id ? "var(--ink)" : "var(--ink-soft)"}
                      fontWeight={hover?.id === n.id ? 500 : 400} stroke="var(--bg-elev)" strokeWidth={4 / k} strokeLinejoin="round" paintOrder="stroke">
                      {lines.map((line, i) => <tspan key={i} x={0} dy={i === 0 ? 0 : (FONT * 1.25) / k}>{line}</tspan>)}
                    </text>
                  )}
                </g>
              );
            })}
          </g>
        </svg>
      )}
      {hover && (
        <div className="pointer-events-none absolute left-3 top-3 max-w-sm rounded-lg border border-line bg-elev p-2.5 text-sm shadow">
          <b className="font-medium">{hover.label2}</b>
          {hover.label2 !== hover.label && <div className="text-ink-faint" lang="en">{hover.label}</div>}
          <div className="mt-0.5 text-xs text-ink-faint">{t(hover.type.charAt(0).toUpperCase() + hover.type.slice(1))}{hover.kind ? ` · ${t(hover.kind.charAt(0).toUpperCase() + hover.kind.slice(1))}` : ""}{hover.due ? ` · ${t("due {date}", { date: hover.due })}` : ""}</div>
        </div>
      )}
    </div>
  );
}

function Arrow({ x, y, angle, k }: { x: number; y: number; angle: number; k: number }) {
  const s = 7 / k;
  return <path d={`M 0 0 L ${-s * 1.4} ${-s * 0.7} L ${-s * 1.4} ${s * 0.7} z`} transform={`translate(${x},${y}) rotate(${(angle * 180) / Math.PI})`} fill="var(--accent)" />;
}

function CtrlButton({ label, onClick, children }: { label: string; onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" className="btn btn-outline h-9 w-9 justify-center bg-elev p-0" onClick={onClick} aria-label={label} title={label}>
      {children}
    </button>
  );
}
