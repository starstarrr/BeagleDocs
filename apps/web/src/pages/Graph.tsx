import { useQuery } from "@tanstack/react-query";
import { forceCenter, forceCollide, forceLink, forceManyBody, forceSimulation, forceX, forceY, type SimulationLinkDatum, type SimulationNodeDatum } from "d3-force";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Empty, PageHeader, Spinner } from "../components/ui";
import { api } from "../lib/api";
import { useWorkspaceId } from "../lib/hooks";
import type { GraphEdge, GraphNode } from "../lib/types";
import { t } from "../lib/i18n";

type N = GraphNode & SimulationNodeDatum;
type L = SimulationLinkDatum<N> & { type: GraphEdge["type"]; message?: string };
const W = 960;
const H = 620;

const COLOR: Record<string, string> = { document: "var(--ink-soft)", entity: "var(--ok)", obligation: "var(--accent)" };

export function GraphPage() {
  const wsId = useWorkspaceId();
  const navigate = useNavigate();
  const { data, isLoading } = useQuery({
    queryKey: ["graph", wsId],
    queryFn: () => api<{ nodes: GraphNode[]; edges: GraphEdge[] }>(`/workspaces/${wsId}/graph`),
  });
  const [hover, setHover] = useState<N | null>(null);

  // Static force layout computed once per data change (no animation loop: cheap on low-end devices).
  const layout = useMemo(() => {
    if (!data) return null;
    const nodes: N[] = data.nodes.map((n) => ({ ...n }));
    const ids = new Set(nodes.map((n) => n.id));
    const links: L[] = data.edges.filter((e) => ids.has(e.source) && ids.has(e.target)).map((e) => ({ ...e }));
    const sim = forceSimulation(nodes)
      .force("link", forceLink<N, L>(links).id((d) => d.id).distance((l) => (l.type === "depends_on" ? 70 : 95)))
      .force("charge", forceManyBody().strength(-260))
      .force("center", forceCenter(W / 2, H / 2))
      .force("collide", forceCollide(30))
      .force("x", forceX(W / 2).strength(0.07))
      .force("y", forceY(H / 2).strength(0.1))
      .stop();
    for (let i = 0; i < 320; i++) sim.tick();
    return { nodes, links };
  }, [data]);

  if (isLoading || !data) return <Spinner />;
  if (!data.nodes.length) return <><PageHeader title={t("Context graph")} /><Empty title={t("No graph yet")}>{t("Upload documents to see how they connect.")}</Empty></>;

  return (
    <div className="space-y-4">
      <PageHeader title={t("Context graph")} subtitle={t("Documents, the obligations they state, the programs they share, and the dependencies between them. Red dashed lines are conflicts.")} />
      <div className="flex flex-wrap gap-4 text-xs text-ink-soft">
        <Legend color={COLOR.document!} label={t("Document")} />
        <Legend color={COLOR.obligation!} label={t("Obligation")} />
        <Legend color={COLOR.entity!} label={t("Program / organization")} />
        <span className="inline-flex items-center gap-1"><span className="h-0.5 w-6 bg-accent" /> depends on</span>
        <span className="inline-flex items-center gap-1"><span className="h-0.5 w-6 border-t-2 border-dashed border-danger" /> conflict</span>
      </div>
      <div className="card relative overflow-hidden">
        {layout && (
          <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={t("Context graph")}>
            <defs>
              <marker id="arrow" viewBox="0 0 10 10" refX="22" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--accent)" />
              </marker>
            </defs>
            {layout.links.map((l, i) => {
              const s = l.source as N, t = l.target as N;
              const stroke = l.type === "conflicts" ? "var(--danger)" : l.type === "depends_on" ? "var(--accent)" : "var(--line)";
              return <line key={i} x1={s.x} y1={s.y} x2={t.x} y2={t.y} stroke={stroke} strokeWidth={l.type === "depends_on" || l.type === "conflicts" ? 2 : 1}
                strokeDasharray={l.type === "conflicts" ? "5 4" : undefined} markerEnd={l.type === "depends_on" ? "url(#arrow)" : undefined} />;
            })}
            {layout.nodes.map((n) => (
              <g key={n.id} transform={`translate(${n.x},${n.y})`} className="cursor-pointer" onMouseEnter={() => setHover(n)} onMouseLeave={() => setHover(null)}
                onClick={() => n.type === "document" && navigate(`/w/${wsId}/documents/${n.id}`)}>
                {n.type === "document" ? <rect x={-11} y={-14} width={22} height={28} rx={3} fill="var(--bg-elev)" stroke={COLOR.document} strokeWidth={2} />
                  : <circle r={n.type === "obligation" ? 9 : 7} fill={n.type === "obligation" ? (n.risk === "high" || n.risk === "overdue" ? "var(--danger)" : COLOR.obligation) : COLOR.entity}
                    stroke={n.critical ? "var(--ink)" : "none"} strokeWidth={2} />}
                <text y={n.type === "document" ? 28 : 22} textAnchor="middle" fontSize={12} fill="var(--ink-soft)">{n.label.length > 26 ? n.label.slice(0, 24) + "…" : n.label}</text>
              </g>
            ))}
          </svg>
        )}
        {hover && (
          <div className="pointer-events-none absolute left-3 top-3 max-w-xs rounded-lg border border-line bg-elev p-2 text-xs shadow">
            <b>{hover.label}</b><div className="text-ink-faint">{t(hover.type.charAt(0).toUpperCase() + hover.type.slice(1))}{hover.kind ? ` · ${t(hover.kind.charAt(0).toUpperCase() + hover.kind.slice(1))}` : ""}{hover.due ? ` · ${t("due {date}", { date: hover.due })}` : ""}</div>
          </div>
        )}
      </div>
    </div>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return <span className="inline-flex items-center gap-1"><span className="h-3 w-3 rounded-full" style={{ background: color }} /> {label}</span>;
}
