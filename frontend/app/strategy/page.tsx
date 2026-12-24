"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Sparkles, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, EmptyState, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { MarketingStrategy } from "@/types";

export default function StrategyPage() {
  const { activeWorkspace } = useAuth();
  const [items, setItems] = useState<MarketingStrategy[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [goalFocus, setGoalFocus] = useState("");
  const [budgetContext, setBudgetContext] = useState("");
  const [generating, setGenerating] = useState(false);
  const [form, setForm] = useState({
    title: "",
    objectives: "",
    target_audience: "",
    positioning_messages: "",
    recommended_channels: "",
    content_pillars: "",
    campaign_ideas: "",
    budget_plan: "",
    kpis: "",
    manual_timeline: "",
  });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    setItems(await apiFetch<MarketingStrategy[]>("/api/strategy"));
  }, [activeWorkspace]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/api/strategy", {
        method: "POST",
        body: JSON.stringify({
          title: form.title,
          objectives: form.objectives,
          target_audience: form.target_audience,
          positioning_messages: form.positioning_messages,
          recommended_channels: form.recommended_channels.split(",").map((x) => x.trim()).filter(Boolean),
          content_pillars: form.content_pillars.split(",").map((x) => x.trim()).filter(Boolean),
          campaign_ideas: form.campaign_ideas.split("\n").map((x) => x.trim()).filter(Boolean),
          budget_plan: form.budget_plan,
          kpis: form.kpis.split(",").map((x) => x.trim()).filter(Boolean),
          manual_timeline: form.manual_timeline,
          source_type: "user_provided",
        }),
      });
      setShowForm(false);
      setMsg("Marketing strategy saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save strategy.");
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    setError("");
    setMsg("");
    try {
      await apiFetch("/api/strategy/generate", {
        method: "POST",
        body: JSON.stringify({ goal_focus: goalFocus, budget_context: budgetContext }),
      });
      setGoalFocus("");
      setBudgetContext("");
      setMsg("AI strategy draft created. Review and adjust to fit your reality.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI strategy generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this strategy?")) return;
    await apiFetch(`/api/strategy/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Marketing Strategy"
        description="Plan objectives, channels, content pillars, budgets, KPIs, and manual timelines. BrandSphere suggests — it never executes campaigns."
        actions={
          <button onClick={() => setShowForm(!showForm)} className="btn-secondary">
            <Plus className="h-4 w-4" />
            {showForm ? "Cancel" : "Add manual strategy"}
          </button>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <div className="card mb-6 p-5">
        <h2 className="text-sm font-semibold text-slate-900">Request AI-Drafted Strategy (Groq)</h2>
        <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-12 md:items-end">
          <div className="md:col-span-6">
            <label>Primary goal focus</label>
            <input value={goalFocus} onChange={(e) => setGoalFocus(e.target.value)} placeholder="Book 20 discovery calls in Q1 via LinkedIn & content" />
          </div>
          <div className="md:col-span-3">
            <label>Budget context</label>
            <input value={budgetContext} onChange={(e) => setBudgetContext(e.target.value)} placeholder="$500/mo lean organic" />
          </div>
          <div className="md:col-span-3">
            <button onClick={handleGenerate} disabled={generating} className="btn-primary w-full">
              <Sparkles className="h-4 w-4" />
              {generating ? "Generating..." : "Generate Strategy Draft"}
            </button>
          </div>
        </div>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="card mb-6 space-y-4 p-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label>Strategy title</label>
              <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            </div>
            <div>
              <label>Budget plan</label>
              <input value={form.budget_plan} onChange={(e) => setForm({ ...form, budget_plan: e.target.value })} />
            </div>
            <div>
              <label>Objectives</label>
              <textarea rows={2} value={form.objectives} onChange={(e) => setForm({ ...form, objectives: e.target.value })} />
            </div>
            <div>
              <label>Target audience</label>
              <textarea rows={2} value={form.target_audience} onChange={(e) => setForm({ ...form, target_audience: e.target.value })} />
            </div>
            <div>
              <label>Recommended channels (comma-separated)</label>
              <input value={form.recommended_channels} onChange={(e) => setForm({ ...form, recommended_channels: e.target.value })} placeholder="LinkedIn, Newsletter, Instagram" />
            </div>
            <div>
              <label>Content pillars (comma-separated)</label>
              <input value={form.content_pillars} onChange={(e) => setForm({ ...form, content_pillars: e.target.value })} placeholder="Educational guides, Case studies, Founder POV" />
            </div>
            <div>
              <label>KPIs (comma-separated)</label>
              <input value={form.kpis} onChange={(e) => setForm({ ...form, kpis: e.target.value })} placeholder="Profile visits, Discovery calls, Saves" />
            </div>
            <div>
              <label>Campaign ideas (one per line)</label>
              <textarea rows={2} value={form.campaign_ideas} onChange={(e) => setForm({ ...form, campaign_ideas: e.target.value })} />
            </div>
          </div>
          <div>
            <label>Positioning & key messages</label>
            <textarea rows={2} value={form.positioning_messages} onChange={(e) => setForm({ ...form, positioning_messages: e.target.value })} />
          </div>
          <div>
            <label>Manual timeline</label>
            <textarea rows={2} value={form.manual_timeline} onChange={(e) => setForm({ ...form, manual_timeline: e.target.value })} placeholder="Week 1-2: foundation... (planning only)" />
          </div>
          <div className="flex justify-end">
            <button type="submit" className="btn-primary">Save strategy</button>
          </div>
        </form>
      )}

      {items.length === 0 ? (
        <EmptyState title="No marketing strategies yet" description="Create one manually or generate a starting draft with Groq using your business profile." />
      ) : (
        <div className="space-y-4">
          {items.map((s) => (
            <div key={s.id} className="card p-6">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="text-lg font-semibold text-slate-900">{s.title}</h3>
                  <div className="mt-1"><ProvenanceBadge sourceType={s.source_type} /></div>
                </div>
                <button onClick={() => handleDelete(s.id)} className="btn-danger py-1" aria-label="Delete strategy">
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <div className="mt-4 grid grid-cols-1 gap-4 text-sm md:grid-cols-2">
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-400">Objectives</div>
                  <p className="mt-1 text-slate-700">{s.objectives || "—"}</p>
                </div>
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-400">Target Audience</div>
                  <p className="mt-1 text-slate-700">{s.target_audience || "—"}</p>
                </div>
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-400">Channels</div>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {s.recommended_channels.map((c) => (
                      <span key={c} className="badge bg-slate-100 text-slate-700">{c}</span>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-400">Content Pillars</div>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {s.content_pillars.map((p) => (
                      <span key={p} className="badge bg-indigo-50 text-indigo-700">{p}</span>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-400">KPIs</div>
                  <ul className="mt-1 list-inside list-disc text-slate-700">
                    {s.kpis.map((k) => <li key={k}>{k}</li>)}
                  </ul>
                </div>
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-400">Budget & Manual Timeline</div>
                  <p className="mt-1 text-slate-700">{s.budget_plan || "—"}</p>
                  {s.manual_timeline && <p className="mt-1 whitespace-pre-wrap text-xs text-slate-500">{s.manual_timeline}</p>}
                </div>
              </div>
              {s.campaign_ideas.length > 0 && (
                <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm">
                  <div className="text-xs font-semibold uppercase text-slate-400">Campaign Ideas</div>
                  <ul className="mt-1 list-inside list-disc text-slate-700">
                    {s.campaign_ideas.map((idea) => <li key={idea}>{idea}</li>)}
                  </ul>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
