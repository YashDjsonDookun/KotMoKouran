"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { fetchMe, type UserProfile } from "@/lib/api";
import { clearSession, loadSession, type SessionInfo } from "@/lib/session";

type AuthContextValue = {
  session: SessionInfo | null;
  profile: UserProfile | null;
  refreshSession: () => void;
  refreshProfile: () => void;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<SessionInfo | null>(null);
  const queryClient = useQueryClient();

  const refreshSession = useCallback(() => {
    setSession(loadSession());
  }, []);

  useEffect(() => {
    refreshSession();
  }, [refreshSession]);

  const { data: profile } = useQuery({
    queryKey: ["me"],
    queryFn: fetchMe,
    enabled: !!session,
    retry: false,
  });

  const refreshProfile = useCallback(() => {
    void queryClient.invalidateQueries({ queryKey: ["me"] });
  }, [queryClient]);

  const logout = useCallback(() => {
    clearSession();
    setSession(null);
    queryClient.removeQueries({ queryKey: ["me"] });
  }, [queryClient]);

  const value = useMemo(
    () => ({
      session,
      profile: profile ?? null,
      refreshSession,
      refreshProfile,
      logout,
    }),
    [session, profile, refreshSession, refreshProfile, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
