"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, EmptyState, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { Competitor } from "@/types";

export default function CompetitorsPage() {
  const { activeWorkspace } = useAuth();
  const [items, setItems] = useState<Competitor[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    name: "",
    website_url: "",
    description: "",
    products_services: "",
    positioning: "",
    target_audience: "",
    messaging: "",
    strengths: "",
    weaknesses: "",
    differentiation_opportunity: "",
    source_url: "",
    retrieved_date: "",
  });
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    setItems(await apiFetch<Competitor[]>("/api/competitors"));
  }, [activeWorkspace]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/api/competitors", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          website_url: form.website_url || null,
          source_url: form.source_url || null,
          retrieved_date: form.retrieved_date || null,
        }),
      });
      setForm({
        name: "", website_url: "", description: "", products_services: "", positioning: "",
        target_audience: "", messaging: "", strengths: "", weaknesses: "",
        differentiation_opportunity: "", source_url: "", retrieved_date: "",
      });
      setShowForm(false);
      setMsg("Competitor added.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save competitor.");
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this competitor record?")) return;
    await apiFetch(`/api/competitors/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Competitor Intelligence"
        description="Manually track competitors, positioning, strengths, weaknesses, and differentiation opportunities. No automated scraping."
        actions={
          <button onClick={() => setShowForm(!showForm)} className="btn-primary">
            <Plus className="h-4 w-4" />
            {showForm ? "Cancel" : "Add competitor"}
          </button>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      {showForm && (
        <form onSubmit={handleSubmit} className="card mb-6 space-y-4 p-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div>
              <label>Competitor name</label>
              <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            </div>
            <div>
              <label>Website URL</label>
              <input value={form.website_url} onChange={(e) => setForm({ ...form, website_url: e.target.value })} placeholder="https://..." />
            </div>
            <div>
              <label>Retrieved date</label>
              <input type="date" value={form.retrieved_date} onChange={(e) => setForm({ ...form, retrieved_date: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label>Products / Services</label>
              <textarea rows={2} value={form.products_services} onChange={(e) => setForm({ ...form, products_services: e.target.value })} />
            </div>
            <div>
              <label>Positioning</label>
              <textarea rows={2} value={form.positioning} onChange={(e) => setForm({ ...form, positioning: e.target.value })} />
            </div>
            <div>
              <label>Target audience</label>
              <textarea rows={2} value={form.target_audience} onChange={(e) => setForm({ ...form, target_audience: e.target.value })} />
            </div>
            <div>
              <label>Messaging</label>
              <textarea rows={2} value={form.messaging} onChange={(e) => setForm({ ...form, messaging: e.target.value })} />
            </div>
            <div>
              <label>Strengths</label>
              <textarea rows={2} value={form.strengths} onChange={(e) => setForm({ ...form, strengths: e.target.value })} />
            </div>
            <div>
              <label>Weaknesses</label>
              <textarea rows={2} value={form.weaknesses} onChange={(e) => setForm({ ...form, weaknesses: e.target.value })} />
            </div>
          </div>
          <div>
            <label>Differentiation opportunity</label>
            <textarea rows={2} value={form.differentiation_opportunity} onChange={(e) => setForm({ ...form, differentiation_opportunity: e.target.value })} />
          </div>
          <div className="flex justify-end">
            <button type="submit" className="btn-primary">Save competitor</button>
          </div>
        </form>
      )}

      {items.length === 0 ? (
        <EmptyState
          title="No competitors tracked yet"
          description="Add competitors manually to compare messaging, strengths, weaknesses, and positioning side by side."
        />
      ) : (
        <div className="card overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Competitor</th>
                <th className="px-4 py-3">Positioning</th>
                <th className="px-4 py-3">Strengths</th>
                <th className="px-4 py-3">Weaknesses</th>
                <th className="px-4 py-3">Differentiation</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((c) => (
                <tr key={c.id} className="align-top">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-900">{c.name}</div>
                    {c.website_url && (
                      <a href={c.website_url} target="_blank" rel="noreferrer" className="text-xs text-indigo-600 underline">
                        {c.website_url}
                      </a>
                    )}
                    <div className="mt-1"><ProvenanceBadge sourceType={c.source_type} /></div>
                  </td>
                  <td className="px-4 py-3 text-slate-700">{c.positioning || "—"}</td>
                  <td className="px-4 py-3 text-slate-700">{c.strengths || "—"}</td>
                  <td className="px-4 py-3 text-slate-700">{c.weaknesses || "—"}</td>
                  <td className="px-4 py-3 text-slate-700">{c.differentiation_opportunity || "—"}</td>
                  <td className="px-4 py-3 text-right">
                    <button onClick={() => handleDelete(c.id)} className="btn-danger py-1" aria-label="Delete competitor">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
