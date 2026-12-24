"use client";

import React, { useEffect, useState } from "react";
import { Database, Plus, Save } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader } from "@/components/ui";
import type { User } from "@/types";

interface ConfigStatus {
  groq_configured: boolean;
  groq_model: string;
  database_mode: string;
  embedding_provider: string;
  max_upload_size_mb: number;
  automation_enabled: boolean;
  auto_publishing_enabled: boolean;
}

export default function SettingsPage() {
  const { user, activeWorkspace, refreshUser, refreshWorkspaces, selectWorkspace } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [wsName, setWsName] = useState("");
  const [wsType, setWsType] = useState("consultancy");
  const [status, setStatus] = useState<ConfigStatus | null>(null);
  const [adminUsers, setAdminUsers] = useState<User[]>([]);
  const [seeding, setSeeding] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setFullName(user?.full_name || "");
    apiFetch<ConfigStatus>("/api/config/status").then(setStatus).catch(() => {});
    if (user?.role === "admin") {
      apiFetch<User[]>("/api/admin/users").then(setAdminUsers).catch(() => {});
    }
  }, [user]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await apiFetch("/api/auth/me", {
        method: "PUT",
        body: JSON.stringify({
          full_name: fullName,
          current_password: currentPassword || undefined,
          new_password: newPassword || undefined,
        }),
      });
      setCurrentPassword("");
      setNewPassword("");
      await refreshUser();
      setMsg("Account updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update account.");
    }
  };

  const handleCreateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const ws = await apiFetch<{ id: string }>("/api/workspaces", {
        method: "POST",
        body: JSON.stringify({ name: wsName, workspace_type: wsType }),
      });
      setWsName("");
      await refreshWorkspaces();
      selectWorkspace(ws.id);
      setMsg("New workspace created and activated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create workspace.");
    }
  };

  const handleLoadSampleData = async () => {
    if (!activeWorkspace) return;
    setSeeding(true);
    setError("");
    setMsg("");
    try {
      const res = await apiFetch<{ message: string }>(`/api/workspaces/${activeWorkspace.id}/seed-examples`, {
        method: "POST",
      });
      setMsg(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load sample data.");
    } finally {
      setSeeding(false);
    }
  };

  const toggleUserActive = async (target: User) => {
    const updated = await apiFetch<User>(`/api/admin/users/${target.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !target.is_active }),
    });
    setAdminUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings"
        description="Manage your account, create additional workspaces, and inspect non-secret backend status."
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <form onSubmit={handleSaveProfile} className="card space-y-4 p-6">
          <h2 className="text-base font-semibold text-slate-900">Account Profile</h2>
          <div>
            <label>Email</label>
            <input disabled value={user?.email || ""} className="bg-slate-50 text-slate-500" />
          </div>
          <div>
            <label>Full name</label>
            <input required value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label>Current password (to change)</label>
              <input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
            </div>
            <div>
              <label>New password</label>
              <input type="password" minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
            </div>
          </div>
          <button type="submit" className="btn-primary">
            <Save className="h-4 w-4" /> Save account
          </button>
        </form>

        <div className="space-y-6">
          <form onSubmit={handleCreateWorkspace} className="card space-y-4 p-6">
            <h2 className="text-base font-semibold text-slate-900">Create Additional Workspace</h2>
            <p className="text-xs text-slate-500">Useful for consultants managing multiple client brands in strict isolation.</p>
            <div>
              <label>Workspace name</label>
              <input required value={wsName} onChange={(e) => setWsName(e.target.value)} placeholder="Client Brand Name" />
            </div>
            <div>
              <label>Type</label>
              <select value={wsType} onChange={(e) => setWsType(e.target.value)}>
                <option value="startup">Startup</option>
                <option value="consultancy">Consultancy</option>
                <option value="small_business">Small business</option>
                <option value="individual_consultant">Individual consultant</option>
              </select>
            </div>
            <button type="submit" className="btn-secondary">
              <Plus className="h-4 w-4" /> Create workspace
            </button>
          </form>

          <div className="card p-6">
            <h2 className="text-base font-semibold text-slate-900">Sample Data (Active Workspace)</h2>
            <p className="mt-1 text-xs text-slate-500">
              Populate empty sections of <strong>{activeWorkspace?.name || "this workspace"}</strong> with the sample KiteFlow Studio records. Safe to run repeatedly — existing records are never overwritten.
            </p>
            <button onClick={handleLoadSampleData} disabled={seeding || !activeWorkspace} className="btn-secondary mt-3">
              <Database className="h-4 w-4" />
              {seeding ? "Loading sample data..." : "Load sample data"}
            </button>
          </div>

          {status && (
            <div className="card p-6">
              <h2 className="text-base font-semibold text-slate-900">Platform Status</h2>
              <dl className="mt-3 space-y-2 text-sm">
                <div className="flex justify-between"><dt className="text-slate-500">Groq configured</dt><dd className="font-medium">{status.groq_configured ? "Yes" : "No (set backend/.env)"}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-500">Groq model</dt><dd className="font-mono text-xs">{status.groq_model}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-500">Database mode</dt><dd className="font-medium">{status.database_mode}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-500">Embeddings</dt><dd className="font-medium">{status.embedding_provider}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-500">Max upload</dt><dd className="font-medium">{status.max_upload_size_mb} MB</dd></div>
                <div className="flex justify-between"><dt className="text-slate-500">Automation / Auto-publish</dt><dd className="font-medium text-emerald-700">Disabled</dd></div>
              </dl>
            </div>
          )}
        </div>
      </div>

      {user?.role === "admin" && (
        <div className="card p-6">
          <h2 className="mb-3 text-base font-semibold text-slate-900">Admin: User Accounts</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Name</th>
                  <th className="py-2">Email</th>
                  <th className="py-2">Role</th>
                  <th className="py-2">Status</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {adminUsers.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2 font-medium">{u.full_name}</td>
                    <td className="py-2 text-slate-600">{u.email}</td>
                    <td className="py-2 capitalize">{u.role}</td>
                    <td className="py-2">{u.is_active ? "Active" : "Inactive"}</td>
                    <td className="py-2 text-right">
                      {u.id !== user.id && (
                        <button onClick={() => toggleUserActive(u)} className="btn-secondary py-1 text-xs">
                          {u.is_active ? "Deactivate" : "Reactivate"}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
