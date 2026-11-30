import { useSyncExternalStore } from "react";

/** What the companion needs to know about the agent panel (design: "Data flow"). Only AgentPanel writes. */
export interface AgentActivity {
  working: boolean;
  typing: boolean;
  lastOutcome: "verified" | "unsure" | "error" | null;
  /** ms timestamp of the last answer or error; 0 when none. */
  outcomeAt: number;
  /** ms timestamp of the last agent event or input change. */
  activeAt: number;
}

let state: AgentActivity = { working: false, typing: false, lastOutcome: null, outcomeAt: 0, activeAt: Date.now() };
const listeners = new Set<() => void>();

export const agentBus = {
  get: (): AgentActivity => state,
  set(patch: Partial<AgentActivity>): void {
    state = { ...state, ...patch, activeAt: Date.now() };
    listeners.forEach((fn) => fn());
  },
  subscribe(fn: () => void): () => void {
    listeners.add(fn);
    return () => listeners.delete(fn);
  },
  /** Tests only. */
  reset(): void {
    state = { working: false, typing: false, lastOutcome: null, outcomeAt: 0, activeAt: Date.now() };
    listeners.forEach((fn) => fn());
  },
};

export function useAgentActivity(): AgentActivity {
  return useSyncExternalStore(agentBus.subscribe, agentBus.get, agentBus.get);
}
