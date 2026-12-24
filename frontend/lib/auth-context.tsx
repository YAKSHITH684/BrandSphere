"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  apiFetch,
  getStoredToken,
  getStoredWorkspaceId,
  setStoredToken,
  setStoredWorkspaceId,
} from "@/lib/api";
import type { User, Workspace } from "@/types";

interface AuthContextValue {
  user: User | null;
  workspaces: Workspace[];
  activeWorkspace: Workspace | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    workspace_name: string;
    workspace_type: string;
  }) => Promise<void>;
  logout: () => void;
  selectWorkspace: (workspaceId: string) => void;
  refreshWorkspaces: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeWorkspace, setActiveWorkspace] = useState<Workspace | null>(null);
  const [loading, setLoading] = useState(true);

  const loadSession = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setWorkspaces([]);
      setActiveWorkspace(null);
      setLoading(false);
      return;
    }
    try {
      const [me, wsList] = await Promise.all([
        apiFetch<User>("/api/auth/me", {}, 6000),
        apiFetch<Workspace[]>("/api/workspaces", {}, 6000),
      ]);
      setUser(me);
      setWorkspaces(wsList);
      const savedId = getStoredWorkspaceId();
      const matched = wsList.find((w) => w.id === savedId) || wsList[0] || null;
      setActiveWorkspace(matched);
      setStoredWorkspaceId(matched?.id || null);
    } catch {
      setStoredToken(null);
      setStoredWorkspaceId(null);
      setUser(null);
      setWorkspaces([]);
      setActiveWorkspace(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ access_token: string; user: User; default_workspace_id: string | null }>(
      "/api/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }
    );
    setStoredToken(res.access_token);
    if (res.default_workspace_id) setStoredWorkspaceId(res.default_workspace_id);
    await loadSession();
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    workspace_name: string;
    workspace_type: string;
  }) => {
    const res = await apiFetch<{ access_token: string; user: User; default_workspace_id: string | null }>(
      "/api/auth/register",
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
    setStoredToken(res.access_token);
    if (res.default_workspace_id) setStoredWorkspaceId(res.default_workspace_id);
    await loadSession();
  };

  const logout = () => {
    setStoredToken(null);
    setStoredWorkspaceId(null);
    setUser(null);
    setWorkspaces([]);
    setActiveWorkspace(null);
  };

  const selectWorkspace = (workspaceId: string) => {
    const ws = workspaces.find((w) => w.id === workspaceId) || null;
    if (ws) {
      setStoredWorkspaceId(ws.id);
      setActiveWorkspace(ws);
    }
  };

  const refreshWorkspaces = async () => {
    const wsList = await apiFetch<Workspace[]>("/api/workspaces");
    setWorkspaces(wsList);
    const savedId = getStoredWorkspaceId();
    const matched = wsList.find((w) => w.id === savedId) || wsList[0] || null;
    setActiveWorkspace(matched);
    setStoredWorkspaceId(matched?.id || null);
  };

  const refreshUser = async () => {
    const me = await apiFetch<User>("/api/auth/me");
    setUser(me);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        workspaces,
        activeWorkspace,
        loading,
        login,
        register,
        logout,
        selectWorkspace,
        refreshWorkspaces,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
