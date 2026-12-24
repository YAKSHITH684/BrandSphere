"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Sparkles, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { Campaign, PerformanceRecord, PerformanceSummary } from "@/types";

export default function AnalyticsPage() {
  const { activeWorkspace } = useAuth();
  const [records, setRecords] = useState<PerformanceRecord[]>([]);
  const [summary, setSummary] = useState<PerformanceSummary | null>(null);
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [platformFilter, setPlatformFilter] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [aiAnalysis, setAiAnalysis] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [form, setForm] = useState({
    title: "",
    platform: "LinkedIn",
    recorded_date: new Date().toISOString().slice(0, 10),
    campaign_id: "",
    impressions: 0,
    reach: 0,
    likes: 0,
    comments: 0,
    shares: 0,
    clicks: 0,
    link_visits: 0,
    conversions: 0,
    notes: "",
  });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    const qs = platformFilter ? `?platform=${encodeURIComponent(platformFilter)}` : "";
    const [recs, sum, camps] = await Promise.all([
      apiFetch<PerformanceRecord[]>(`/api/performance${qs}`),
      apiFetch<PerformanceSummary>(`/api/performance/summary${qs}`),
      apiFetch<Campaign[]>("/api/campaigns"),
    ]);
    setRecords(recs);
    setSummary(sum);
    setCampaigns(camps);
  }, [activeWorkspace, platformFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/api/performance", {
        method: "POST",
        body: JSON.stringify({ ...form, campaign_id: form.campaign_id || null }),
      });
      setShowForm(false);
      setForm({ ...form, title: "", impressions: 0, reach: 0, likes: 0, comments: 0, shares: 0, clicks: 0, link_visits: 0, conversions: 0, notes: "" });
      setMsg("Manual metrics saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save metrics.");
    }
  };

  const handleAnalyze = async () => {
    setAnalyzing(true);
    setError("");
    try {
      const res = await apiFetch<{ analysis: string }>("/api/performance/analyze", {
        method: "POST",
        body: JSON.stringify({ platform: platformFilter || null }),
      });
      setAiAnalysis(res.analysis);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this metrics entry?")) return;
    await apiFetch(`/api/performance/${id}`, { method: "DELETE" });
    await load();
  };

  const numField = (key: keyof typeof form, label: string) => (
    <div>
      <label>{label}</label>
      <input
        type="number"
        min={0}
        value={form[key] as number}
        onChange={(e) => setForm({ ...form, [key]: Math.max(0, Number(e.target.value) || 0) })}
      />
    </div>
  );

  return (
    <div>
      <PageHeader
        title="Performance Analytics"
        description="Manually enter post & campaign metrics to track progress. No automatic social API analytics collection in MVP."
        actions={
          <>
            <button onClick={handleAnalyze} disabled={analyzing || records.length === 0} className="btn-secondary">
              <Sparkles className="h-4 w-4 text-indigo-600" />
              {analyzing ? "Analyzing..." : "Ask Groq for Insights"}
            </button>
            <button onClick={() => setShowForm(!showForm)} className="btn-primary">
              <Plus className="h-4 w-4" />
              {showForm ? "Cancel" : "Log metrics"}
            </button>
          </>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      {showForm && (
        <form onSubmit={handleSubmit} className="card mb-6 space-y-4 p-5">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
            <div className="md:col-span-2">
              <label>Post / entry title</label>
              <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="LinkedIn Launch Post" />
            </div>
            <div>
              <label>Platform</label>
              <select value={form.platform} onChange={(e) => setForm({ ...form, platform: e.target.value })}>
                {["LinkedIn", "Instagram", "Facebook", "X", "YouTube Shorts", "Newsletter", "Blog"].map((p) => <option key={p}>{p}</option>)}
              </select>
            </div>
            <div>
              <label>Date</label>
              <input type="date" required value={form.recorded_date} onChange={(e) => setForm({ ...form, recorded_date: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
            {numField("impressions", "Impressions")}
            {numField("reach", "Reach")}
            {numField("likes", "Likes")}
            {numField("comments", "Comments")}
            {numField("shares", "Shares")}
            {numField("clicks", "Clicks")}
            {numField("link_visits", "Link Visits")}
            {numField("conversions", "Conversions")}
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <div>
              <label>Campaign (optional)</label>
              <select value={form.campaign_id} onChange={(e) => setForm({ ...form, campaign_id: e.target.value })}>
                <option value="">None</option>
                {campaigns.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div className="md:col-span-2">
              <label>Notes</label>
              <input value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="What seemed to drive results?" />
            </div>
          </div>
          <div className="flex justify-end">
            <button type="submit" className="btn-primary">Save manual entry</button>
          </div>
        </form>
      )}

      {summary && (
        <>
          <div className="mb-4 flex items-center justify-between gap-2">
            <span className="text-xs text-slate-500">{summary.source_note}</span>
            <select value={platformFilter} onChange={(e) => setPlatformFilter(e.target.value)} className="w-44 py-1.5 text-xs">
              <option value="">All platforms</option>
              {["LinkedIn", "Instagram", "Facebook", "X", "Newsletter", "Blog"].map((p) => <option key={p}>{p}</option>)}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <div className="card p-4">
              <div className="text-xs text-slate-500">Impressions</div>
              <div className="mt-1 text-2xl font-semibold">{summary.totals.impressions.toLocaleString()}</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Engagements</div>
              <div className="mt-1 text-2xl font-semibold">{summary.totals.engagements.toLocaleString()}</div>
              <div className="text-xs text-slate-500">{summary.totals.engagement_rate}% rate</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Clicks</div>
              <div className="mt-1 text-2xl font-semibold">{summary.totals.clicks.toLocaleString()}</div>
              <div className="text-xs text-slate-500">{summary.totals.ctr}% CTR</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Conversions / Leads</div>
              <div className="mt-1 text-2xl font-semibold">{summary.totals.conversions.toLocaleString()}</div>
            </div>
          </div>

          {summary.by_platform.length > 0 && (
            <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div className="card p-5">
                <h2 className="mb-4 text-sm font-semibold text-slate-900">By Platform (Impressions & Engagements)</h2>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={summary.by_platform}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="platform" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="impressions" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="engagements" fill="#10b981" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
              <div className="card p-5">
                <h2 className="mb-4 text-sm font-semibold text-slate-900">Timeline Trend</h2>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={summary.timeline}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="impressions" stroke="#4f46e5" strokeWidth={2} />
                      <Line type="monotone" dataKey="clicks" stroke="#f59e0b" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {aiAnalysis && (
        <div className="card mt-6 border-indigo-200 bg-indigo-50/40 p-5">
          <div className="mb-2 flex items-center gap-2">
            <h2 className="text-sm font-semibold text-indigo-900">AI Performance Recommendations</h2>
            <ProvenanceBadge sourceType="ai_suggestion" />
          </div>
          <div className="whitespace-pre-wrap text-sm text-slate-700">{aiAnalysis}</div>
        </div>
      )}

      <div className="card mt-6 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Platform</th>
              <th className="px-4 py-3 text-right">Imp.</th>
              <th className="px-4 py-3 text-right">Reach</th>
              <th className="px-4 py-3 text-right">Likes</th>
              <th className="px-4 py-3 text-right">Clicks</th>
              <th className="px-4 py-3 text-right">Conv.</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {records.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-4 py-8 text-center text-slate-400">No performance entries recorded yet.</td>
              </tr>
            ) : (
              records.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-2.5 text-xs text-slate-500">{r.recorded_date}</td>
                  <td className="px-4 py-2.5 font-medium text-slate-900">{r.title}</td>
                  <td className="px-4 py-2.5 text-slate-600">{r.platform}</td>
                  <td className="px-4 py-2.5 text-right">{r.impressions.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right">{r.reach.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right">{r.likes.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right">{r.clicks.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right">{r.conversions.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right">
                    <button onClick={() => handleDelete(r.id)} className="text-slate-400 hover:text-rose-600" aria-label="Delete">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
