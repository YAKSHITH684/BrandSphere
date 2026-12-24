"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Sparkles, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { SwotItem } from "@/types";

const QUADRANTS: { key: SwotItem["category"]; label: string; accent: string }[] = [
  { key: "strength", label: "Strengths", accent: "border-t-emerald-500" },
  { key: "weakness", label: "Weaknesses", accent: "border-t-amber-500" },
  { key: "opportunity", label: "Opportunities", accent: "border-t-indigo-500" },
  { key: "threat", label: "Threats", accent: "border-t-rose-500" },
];

export default function SwotPage() {
  const { activeWorkspace } = useAuth();
  const [items, setItems] = useState<SwotItem[]>([]);
  const [category, setCategory] = useState<SwotItem["category"]>("strength");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [impact, setImpact] = useState<SwotItem["impact_level"]>("medium");
  const [generating, setGenerating] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    setItems(await apiFetch<SwotItem[]>("/api/swot"));
  }, [activeWorkspace]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/api/swot", {
        method: "POST",
        body: JSON.stringify({ category, title, description, impact_level: impact, source_type: "user_provided" }),
      });
      setTitle("");
      setDescription("");
      setMsg("SWOT item added.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add SWOT item.");
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    setError("");
    setMsg("");
    try {
      await apiFetch("/api/swot/generate", {
        method: "POST",
        body: JSON.stringify({ save_items: true }),
      });
      setMsg("AI-assisted SWOT draft items created. Review and edit them carefully — they are suggestions, not verified facts.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI SWOT generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const handleDelete = async (id: string) => {
    await apiFetch(`/api/swot/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div>
      <PageHeader
        title="SWOT Analysis"
        description="Build your Strengths, Weaknesses, Opportunities, and Threats manually or request an editable first draft from Groq."
        actions={
          <button onClick={handleGenerate} disabled={generating} className="btn-primary">
            <Sparkles className="h-4 w-4" />
            {generating ? "Generating..." : "AI Draft SWOT"}
          </button>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <form onSubmit={handleAdd} className="card mb-6 grid grid-cols-1 gap-3 p-4 md:grid-cols-12 md:items-end">
        <div className="md:col-span-2">
          <label>Quadrant</label>
          <select value={category} onChange={(e) => setCategory(e.target.value as SwotItem["category"])}>
            <option value="strength">Strength</option>
            <option value="weakness">Weakness</option>
            <option value="opportunity">Opportunity</option>
            <option value="threat">Threat</option>
          </select>
        </div>
        <div className="md:col-span-3">
          <label>Title</label>
          <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Clear positioning" />
        </div>
        <div className="md:col-span-4">
          <label>Explanation</label>
          <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Short supporting note" />
        </div>
        <div className="md:col-span-1">
          <label>Impact</label>
          <select value={impact} onChange={(e) => setImpact(e.target.value as SwotItem["impact_level"])}>
            <option value="low">Low</option>
            <option value="medium">Med</option>
            <option value="high">High</option>
          </select>
        </div>
        <div className="md:col-span-2">
          <button type="submit" className="btn-secondary w-full">
            <Plus className="h-4 w-4" /> Add
          </button>
        </div>
      </form>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {QUADRANTS.map((q) => {
          const subset = items.filter((i) => i.category === q.key);
          return (
            <div key={q.key} className={`card border-t-4 ${q.accent} p-5`}>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-base font-semibold text-slate-900">{q.label}</h2>
                <span className="text-xs text-slate-500">{subset.length} item(s)</span>
              </div>
              {subset.length === 0 ? (
                <p className="text-xs text-slate-400">No items added yet.</p>
              ) : (
                <div className="space-y-3">
                  {subset.map((item) => (
                    <div key={item.id} className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                      <div className="flex items-start justify-between gap-2">
                        <div className="text-sm font-medium text-slate-900">{item.title}</div>
                        <button onClick={() => handleDelete(item.id)} className="text-slate-400 hover:text-rose-600" aria-label="Remove item">
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      {item.description && <p className="mt-1 text-xs text-slate-600">{item.description}</p>}
                      <div className="mt-2 flex flex-wrap items-center gap-1.5">
                        <span className="badge border border-slate-200 bg-white text-slate-600 capitalize">
                          {item.impact_level} impact
                        </span>
                        <ProvenanceBadge sourceType={item.source_type} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
