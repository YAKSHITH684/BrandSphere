"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Copy, Plus, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, StatusBadge } from "@/components/ui";
import type { CalendarItem, Campaign, ContentStatus } from "@/types";

function addDays(base: Date, days: number): Date {
  const d = new Date(base);
  d.setDate(d.getDate() + days);
  return d;
}

function toIsoDate(d: Date): string {
  return d.toISOString().slice(0, 10);
}

export default function ContentPlannerPage() {
  const { activeWorkspace } = useAuth();
  const [items, setItems] = useState<CalendarItem[]>([]);
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [view, setView] = useState<"3day" | "week" | "month">("3day");
  const [anchorDate, setAnchorDate] = useState<string>(toIsoDate(new Date()));
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    title: "",
    platform: "LinkedIn",
    content_pillar: "",
    category: "Educational",
    planned_date: toIsoDate(new Date()),
    planned_time: "09:30",
    campaign_id: "",
    status: "draft" as ContentStatus,
    notes: "",
  });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    const [plans, camps] = await Promise.all([
      apiFetch<CalendarItem[]>("/api/content-plans"),
      apiFetch<Campaign[]>("/api/campaigns"),
    ]);
    setItems(plans);
    setCampaigns(camps);
  }, [activeWorkspace]);

  useEffect(() => {
    void load();
  }, [load]);

  const visibleDays = useMemo(() => {
    const start = new Date(`${anchorDate}T00:00:00`);
    const count = view === "3day" ? 3 : view === "week" ? 7 : 30;
    return Array.from({ length: count }, (_, i) => addDays(start, i));
  }, [anchorDate, view]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/api/content-plans", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          campaign_id: form.campaign_id || null,
          planned_time: form.planned_time || null,
        }),
      });
      setShowForm(false);
      setForm({ ...form, title: "", notes: "" });
      setMsg("Planned item saved. Dates never trigger automatic publishing.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save planned item.");
    }
  };

  const handleStatus = async (id: string, status: ContentStatus) => {
    await apiFetch(`/api/content-plans/${id}`, { method: "PUT", body: JSON.stringify({ status }) });
    await load();
  };

  const handleDuplicate = async (id: string) => {
    await apiFetch(`/api/content-plans/${id}/duplicate`, { method: "POST" });
    await load();
  };

  const handleDelete = async (id: string) => {
    await apiFetch(`/api/content-plans/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Content Planner"
        description="Manual 3-day, weekly, and monthly planning calendar. No date or time triggers background jobs or automatic posting."
        actions={
          <>
            <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5">
              {(["3day", "week", "month"] as const).map((v) => (
                <button
                  key={v}
                  onClick={() => setView(v)}
                  className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                    view === v ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  {v === "3day" ? "3-Day" : v === "week" ? "Weekly" : "Monthly"}
                </button>
              ))}
            </div>
            <button onClick={() => setShowForm(!showForm)} className="btn-primary">
              <Plus className="h-4 w-4" />
              {showForm ? "Cancel" : "Plan content"}
            </button>
          </>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <div className="mb-4 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 text-xs text-slate-600">
          <span className="font-medium">Start date:</span>
          <input type="date" value={anchorDate} onChange={(e) => setAnchorDate(e.target.value)} className="w-auto py-1.5 text-xs" />
        </div>
        <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-[11px] font-medium text-emerald-700">
          Manual publishing only
        </span>
      </div>

      {showForm && (
        <form onSubmit={handleAdd} className="card mb-6 grid grid-cols-1 gap-4 p-5 md:grid-cols-4">
          <div className="md:col-span-2">
            <label>Title</label>
            <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Founder lesson carousel" />
          </div>
          <div>
            <label>Platform</label>
            <select value={form.platform} onChange={(e) => setForm({ ...form, platform: e.target.value })}>
              {["LinkedIn", "Instagram", "X", "Facebook", "YouTube Shorts", "Newsletter", "Blog"].map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </div>
          <div>
            <label>Category</label>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {["Educational", "Promotional", "Thought Leadership", "Case Study", "Behind the Scenes"].map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label>Planned date (manual)</label>
            <input type="date" required value={form.planned_date} onChange={(e) => setForm({ ...form, planned_date: e.target.value })} />
          </div>
          <div>
            <label>Planned time (optional)</label>
            <input type="time" value={form.planned_time} onChange={(e) => setForm({ ...form, planned_time: e.target.value })} />
          </div>
          <div>
            <label>Content pillar</label>
            <input value={form.content_pillar} onChange={(e) => setForm({ ...form, content_pillar: e.target.value })} placeholder="Customer stories" />
          </div>
          <div>
            <label>Campaign (optional)</label>
            <select value={form.campaign_id} onChange={(e) => setForm({ ...form, campaign_id: e.target.value })}>
              <option value="">None</option>
              {campaigns.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div className="md:col-span-3">
            <label>Notes</label>
            <input value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Key angle, visual asset needed, CTA idea..." />
          </div>
          <div className="flex items-end">
            <button type="submit" className="btn-primary w-full">Save plan</button>
          </div>
        </form>
      )}

      <div className={`grid gap-3 ${view === "3day" ? "grid-cols-1 md:grid-cols-3" : view === "week" ? "grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7" : "grid-cols-2 sm:grid-cols-3 lg:grid-cols-5"}`}>
        {visibleDays.map((day) => {
          const iso = toIsoDate(day);
          const dayItems = items.filter((it) => it.planned_date === iso);
          const label = day.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
          return (
            <div key={iso} className="card min-h-[150px] p-3 flex flex-col">
              <div className="mb-2 border-b border-slate-100 pb-1.5 text-xs font-semibold text-slate-700">{label}</div>
              <div className="flex-1 space-y-2">
                {dayItems.length === 0 ? (
                  <p className="text-[11px] text-slate-300">No items</p>
                ) : (
                  dayItems.map((it) => (
                    <div key={it.id} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                      <div className="font-semibold text-slate-900">{it.title}</div>
                      <div className="mt-0.5 text-[11px] text-slate-500">
                        {it.platform}{it.planned_time ? ` · ${it.planned_time}` : ""}
                      </div>
                      <div className="mt-1.5"><StatusBadge status={it.status} /></div>
                      <div className="mt-2 flex items-center justify-between gap-1">
                        <select
                          value={it.status}
                          onChange={(e) => handleStatus(it.id, e.target.value as ContentStatus)}
                          className="py-0.5 px-1 text-[10px]"
                        >
                          <option value="draft">Draft</option>
                          <option value="review">Review</option>
                          <option value="approved">Approved</option>
                          <option value="manually_published">Manually Published</option>
                          <option value="archived">Archived</option>
                        </select>
                        <button onClick={() => handleDuplicate(it.id)} className="text-slate-400 hover:text-slate-700" title="Duplicate">
                          <Copy className="h-3 w-3" />
                        </button>
                        <button onClick={() => handleDelete(it.id)} className="text-slate-400 hover:text-rose-600" title="Delete">
                          <Trash2 className="h-3 w-3" />
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
