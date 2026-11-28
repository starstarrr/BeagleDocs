import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, type ReactNode } from "react";
import { api, ApiError, post } from "./api";
import type { User } from "./types";

interface AuthState {
  user: User | null | undefined;
  loading: boolean;
  signOut: () => Promise<void>;
  refetch: () => Promise<unknown>;
}

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      try {
        return await api<User>("/auth/me");
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) {
          try {
            await post("/auth/refresh");
            return await api<User>("/auth/me");
          } catch {
            return null;
          }
        }
        throw e;
      }
    },
    retry: false,
    staleTime: 5 * 60_000,
  });
  const signOut = async () => {
    await post("/auth/logout");
    qc.clear();
    qc.setQueryData(["me"], null);
  };
  return <Ctx.Provider value={{ user: q.data, loading: q.isLoading, signOut, refetch: q.refetch }}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
}
