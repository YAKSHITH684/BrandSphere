"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Copy, Plus, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, EmptyState, PageHeader, StatusBadge } from "@/components/ui";
import type { Campaign } from "@/types";

export default function CampaignsPage() {
  const { activeWorkspace } = useAuth();
  const [items, setItems] = useState<Campaign[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    name: "",
    objective: "",
    product_service: "",
    target_audience: "",
    main_message: "",
    channel: "LinkedIn",
    planned_start_date: "",
    planned_end_date: "",
    budget_estimate: "",
    kpis: "",
    notes: "",
    status: "planning" as Campaign["status"],
  });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    setItems(await apiFetch<Campaign[]>("/api/campaigns"));
  }, [activeWorkspace]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/api/campaigns", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          planned_start_date: form.planned_start_date || null,
          planned_end_date: form.planned_end_date || null,
        }),
      });
      setShowForm(false);
      setForm({
        name: "", objective: "", product_service: "", target_audience: "", main_message: "",
        channel: "LinkedIn", planned_start_date: "", planned_end_date: "", budget_estimate: "",
        kpis: "", notes: "", status: "planning",
      });
      setMsg("Campaign saved. Dates are planning metadata only and trigger zero automation.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save campaign.");
    }
  };

  const handleStatusChange = async (id: string, status: Campaign["status"]) => {
    await apiFetch(`/api/campaigns/${id}`, { method: "PUT", body: JSON.stringify({ status }) });
    await load();
  };

  const handleDuplicate = async (id: string) => {
    await apiFetch(`/api/campaigns/${id}/duplicate`, { method: "POST" });
    setMsg("Campaign duplicated.");
    await load();
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this campaign?")) return;
    await apiFetch(`/api/campaigns/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Campaign Manager"
        description="Plan campaigns, objectives, messaging, and budgets. Dates are planning references only — no automated jobs or publishing."
        actions={
          <button onClick={() => setShowForm(!showForm)} className="btn-primary">
            <Plus className="h-4 w-4" />
            {showForm ? "Cancel" : "New campaign"}
          </button>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      {showForm && (
        <form onSubmit={handleSubmit} className="card mb-6 space-y-4 p-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div>
              <label>Campaign name</label>
              <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Q1 Product Launch" />
            </div>
            <div>
              <label>Primary channel / platform</label>
              <input value={form.channel} onChange={(e) => setForm({ ...form, channel: e.target.value })} placeholder="LinkedIn, Instagram..." />
            </div>
            <div>
              <label>Product / service</label>
              <input value={form.product_service} onChange={(e) => setForm({ ...form, product_service: e.target.value })} />
            </div>
            <div>
              <label>Planned start date (planning only)</label>
              <input type="date" value={form.planned_start_date} onChange={(e) => setForm({ ...form, planned_start_date: e.target.value })} />
            </div>
            <div>
              <label>Planned end date (planning only)</label>
              <input type="date" value={form.planned_end_date} onChange={(e) => setForm({ ...form, planned_end_date: e.target.value })} />
            </div>
            <div>
              <label>Budget estimate</label>
              <input value={form.budget_estimate} onChange={(e) => setForm({ ...form, budget_estimate: e.target.value })} placeholder="$1,500" />
            </div>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label>Objective</label>
              <textarea rows={2} value={form.objective} onChange={(e) => setForm({ ...form, objective: e.target.value })} />
            </div>
            <div>
              <label>Target audience</label>
              <textarea rows={2} value={form.target_audience} onChange={(e) => setForm({ ...form, target_audience: e.target.value })} />
            </div>
            <div>
              <label>Main message</label>
              <textarea rows={2} value={form.main_message} onChange={(e) => setForm({ ...form, main_message: e.target.value })} />
            </div>
            <div>
              <label>Success metrics / KPIs</label>
              <textarea rows={2} value={form.kpis} onChange={(e) => setForm({ ...form, kpis: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end">
            <button type="submit" className="btn-primary">Create campaign</button>
          </div>
        </form>
      )}

      {items.length === 0 ? (
        <EmptyState title="No campaigns yet" description="Create your first campaign to link content plans, drafts, media, and manually recorded performance." />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {items.map((c) => (
            <div key={c.id} className="card p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{c.name}</h3>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <StatusBadge status={c.status} />
                    <span className="text-xs text-slate-500">{c.channel || "Multi-channel"}</span>
                    {c.budget_estimate && <span className="text-xs text-slate-500">· {c.budget_estimate}</span>}
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button onClick={() => handleDuplicate(c.id)} className="btn-secondary py-1 px-2 text-xs" title="Duplicate">
                    <Copy className="h-3.5 w-3.5" />
                  </button>
                  <button onClick={() => handleDelete(c.id)} className="btn-danger py-1 px-2" title="Delete">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
              <p className="mt-3 text-sm text-slate-700">{c.objective || c.main_message || "No objective written yet."}</p>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
                <span>
                  Dates: {c.planned_start_date || "TBD"} → {c.planned_end_date || "TBD"}
                </span>
                <select
                  value={c.status}
                  onChange={(e) => handleStatusChange(c.id, e.target.value as Campaign["status"])}
                  className="w-auto py-1 text-xs"
                >
                  <option value="planning">Planning</option>
                  <option value="active">Active</option>
                  <option value="completed">Completed</option>
                  <option value="archived">Archived</option>
                </select>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
