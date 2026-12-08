import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import { api, post } from "./api";
import { filterQuery, liveIds, useCategoryFilter } from "./categories";
import { getLang } from "./i18n";
import type { Approval, Categories, DocumentItem, Fact, Member, Meta, Plan, Workspace } from "./types";

export function useWorkspaceId(): string {
  const { wsId } = useParams();
  return wsId ?? "";
}

export const useMeta = () => useQuery({ queryKey: ["meta"], queryFn: () => api<Meta>("/meta"), staleTime: 60_000 });

export const useWorkspaces = (enabled = true) =>
  useQuery({ queryKey: ["workspaces"], queryFn: () => api<Workspace[]>("/workspaces"), enabled });

export function useCategories(wsId: string) {
  return useQuery({ queryKey: ["categories", wsId], queryFn: () => api<Categories>(`/workspaces/${wsId}/categories`), enabled: !!wsId });
}

/** The category ids the reader picked (cleaned of deleted ones) as a query string, e.g. "?categories=a,b". */
export function useCategoryQuery(wsId: string): string {
  const [filter] = useCategoryFilter(wsId);
  const { data } = useCategories(wsId);
  return filterQuery(liveIds(filter, data?.categories));
}

/** The plan for the categories the reader picked; `all` ignores the filter (the Categories board needs everything). */
export function usePlan(wsId: string, { all = false }: { all?: boolean } = {}) {
  const filtered = useCategoryQuery(wsId);
  const q = all ? "" : filtered;
  return useQuery({
    queryKey: ["plan", wsId, q || "all"],
    queryFn: () => api<Plan>(`/workspaces/${wsId}/plan${q}`),
    enabled: !!wsId,
    // Keep this workspace's last plan on screen while a new filter loads (never another workspace's).
    placeholderData: (prev, prevQuery) => (prevQuery?.queryKey[1] === wsId ? prev : undefined),
  });
}

export function useDocuments(wsId: string) {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["documents", wsId],
    queryFn: () => api<DocumentItem[]>(`/workspaces/${wsId}/documents`),
    enabled: !!wsId,
    // Poll while anything is still being processed, then stop.
    refetchInterval: (q) => (q.state.data?.some((d) => d.status === "queued" || d.status === "processing") ? 1500 : false),
  });
  // When documents finish processing, the plan and graph change: refresh them.
  const ready = q.data?.filter((d) => d.status === "ready").length ?? 0;
  const last = useRef(ready);
  useEffect(() => {
    if (ready !== last.current) {
      last.current = ready;
      void qc.invalidateQueries({ queryKey: ["plan", wsId] });
      void qc.invalidateQueries({ queryKey: ["graph", wsId] });
      void qc.invalidateQueries({ queryKey: ["digest", wsId] });
      void qc.invalidateQueries({ queryKey: ["categories", wsId] });
    }
  }, [ready, wsId, qc]);
  return q;
}

export function useApprovals(wsId: string) {
  return useQuery({
    queryKey: ["approvals", wsId],
    queryFn: () => api<Approval[]>(`/workspaces/${wsId}/approvals`),
    enabled: !!wsId,
  });
}

export function useFacts(wsId: string) {
  return useQuery({ queryKey: ["facts", wsId], queryFn: () => api<Fact[]>(`/workspaces/${wsId}/facts`), enabled: !!wsId });
}

export function useMembers(wsId: string) {
  return useQuery({ queryKey: ["members", wsId], queryFn: () => api<Member[]>(`/workspaces/${wsId}/members`), enabled: !!wsId, staleTime: 60_000 });
}

const NO_TRANSLATIONS: Record<string, string | null> = {}; // stable identity, so memoised layouts don't rerun

/** Machine translations of document text into the interface language (cached per workspace on the server).
 * Only runs when the interface is Chinese and a model is available; otherwise returns no translations. */
export function useTranslations(wsId: string, texts: string[], enabled = true) {
  const { data: meta } = useMeta();
  const target = getLang();
  const unique = [...new Set(texts.filter((s) => s.trim()))];
  const on = enabled && target === "zh" && !!meta?.llm_available && unique.length > 0 && !!wsId;
  const q = useQuery({
    queryKey: ["translations", wsId, target, unique],
    enabled: on,
    staleTime: Infinity,
    retry: false,
    queryFn: async () => {
      const out: Record<string, string | null> = {};
      let available = true;
      for (let i = 0; i < unique.length; i += 60) {
        const chunk = unique.slice(i, i + 60);
        const r = await post<{ translations: (string | null)[]; available: boolean }>(`/workspaces/${wsId}/translate`, { texts: chunk, lang: target });
        available &&= r.available;
        chunk.forEach((s, j) => { out[s] = r.translations[j] ?? null; });
      }
      return { map: out, available };
    },
  });
  return { map: q.data?.map ?? NO_TRANSLATIONS, loading: on && q.isFetching, active: on, unavailable: q.data ? !q.data.available : false };
}
