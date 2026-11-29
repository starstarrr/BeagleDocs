import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import { api } from "./api";
import type { Approval, DocumentItem, Fact, Member, Meta, Plan, Workspace } from "./types";

export function useWorkspaceId(): string {
  const { wsId } = useParams();
  return wsId ?? "";
}

export const useMeta = () => useQuery({ queryKey: ["meta"], queryFn: () => api<Meta>("/meta"), staleTime: 60_000 });

export const useWorkspaces = (enabled = true) =>
  useQuery({ queryKey: ["workspaces"], queryFn: () => api<Workspace[]>("/workspaces"), enabled });

export function usePlan(wsId: string) {
  return useQuery({ queryKey: ["plan", wsId], queryFn: () => api<Plan>(`/workspaces/${wsId}/plan`), enabled: !!wsId });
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
