"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Calendar, Database, FolderOpen, PenSquare, Target } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, ProvenanceBadge, StatusBadge } from "@/components/ui";
import { DashboardAssistant } from "@/components/DashboardAssistant";
import type { DashboardSummary } from "@/types";

export default function DashboardPage() {
  const { activeWorkspace } = useAuth();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);

  const loadDashboard = useCallback(async () => {
    if (!activeWorkspace) return;
    setLoading(true);
    try {
      const res = await apiFetch<DashboardSummary>(`/api/workspaces/${activeWorkspace.id}/dashboard`);
      setData(res);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleLoadExamples = async () => {
    if (!activeWorkspace) return;
    setSeeding(true);
    setError("");
    setMsg("");
    try {
      const res = await apiFetch<{ message: string }>(`/api/workspaces/${activeWorkspace.id}/seed-examples`, {
        method: "POST",
      });
      setMsg(res.message);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load sample data.");
    } finally {
      setSeeding(false);
    }
  };

  const isEmptyWorkspace =
    data &&
    data.profile_completeness === 0 &&
    data.counts.research_notes === 0 &&
    data.counts.competitors === 0 &&
    data.counts.active_campaigns === 0 &&
    data.counts.planned_content === 0;

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description={`Workspace overview for ${activeWorkspace?.name || "your business"} — manual planning & user-initiated AI only.`}
        actions={
          <>
            <Link href="/content-studio" className="btn-primary">
              <PenSquare className="h-4 w-4" />
              Open Content Studio
            </Link>
            <Link href="/content-planner" className="btn-secondary">
              <Calendar className="h-4 w-4" />
              Content Planner
            </Link>
          </>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      {isEmptyWorkspace && (
        <div className="mb-6 flex flex-col gap-3 rounded-xl border border-indigo-200 bg-indigo-50/70 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="text-sm font-semibold text-indigo-950">Start with realistic example data</div>
            <p className="mt-0.5 text-xs text-indigo-800">
              Load the sample <strong>KiteFlow Studio</strong> dataset (business profile, research, 3 competitors, SWOT, brand guide, campaigns, 6 planned posts, 3 drafts, metrics for charts, RAG doc, and PDF report) into this workspace.
            </p>
          </div>
          <button onClick={handleLoadExamples} disabled={seeding} className="btn-primary shrink-0">
            <Database className="h-4 w-4" />
            {seeding ? "Loading..." : "Load sample data"}
          </button>
        </div>
      )}

      {data && !data.groq_configured && (
        <AlertBanner
          kind="warning"
          message="Groq API key is not configured on the backend yet. Add GROQ_API_KEY and GROQ_MODEL to backend/.env to enable user-initiated AI generation. All manual features are active."
        />
      )}

      {loading || !data ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="card h-24 animate-pulse bg-slate-100" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Link href="/business-profile" className="card p-5 transition hover:border-indigo-300">
              <div className="text-xs font-medium text-slate-500">Profile Completeness</div>
              <div className="mt-2 flex items-end justify-between">
                <span className="text-2xl font-semibold text-slate-900">{data.profile_completeness}%</span>
                <span className="text-xs font-medium text-indigo-600">Edit profile</span>
              </div>
              <div className="mt-3 h-2 w-full rounded-full bg-slate-100">
                <div
                  className="h-2 rounded-full bg-indigo-600 transition-all"
                  style={{ width: `${data.profile_completeness}%` }}
                />
              </div>
            </Link>

            <Link href="/market-research" className="card p-5 transition hover:border-indigo-300">
              <div className="text-xs font-medium text-slate-500">Research & Competitors</div>
              <div className="mt-2 text-2xl font-semibold text-slate-900">
                {data.counts.research_notes}{" "}
                <span className="text-sm font-normal text-slate-500">notes</span>
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {data.counts.competitors} manually tracked competitor(s)
              </div>
            </Link>

            <Link href="/campaigns" className="card p-5 transition hover:border-indigo-300">
              <div className="text-xs font-medium text-slate-500">Active / Planned Campaigns</div>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-2xl font-semibold text-slate-900">{data.counts.active_campaigns}</span>
                <Target className="h-5 w-5 text-slate-400" />
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {data.counts.planned_content} planned content item(s)
              </div>
            </Link>

            <Link href="/content-studio" className="card p-5 transition hover:border-indigo-300">
              <div className="text-xs font-medium text-slate-500">Drafts Awaiting Review</div>
              <div className="mt-2 text-2xl font-semibold text-slate-900">{data.counts.drafts_awaiting_review}</div>
              <div className="mt-1 text-xs text-slate-500">
                {data.counts.media_assets} media asset(s) · {data.counts.knowledge_documents} KB doc(s)
              </div>
            </Link>
          </div>

          <DashboardAssistant />

          <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
            {/* Manual performance summary */}
            <div className="card p-5 lg:col-span-1">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">Manually Entered Performance</h2>
                <Link href="/analytics" className="text-xs font-medium text-indigo-600 hover:underline">
                  View analytics
                </Link>
              </div>
              <p className="mt-1 text-xs text-slate-500">Totals from user-entered records (no live API polling).</p>
              <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-lg bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Impressions</dt>
                  <dd className="mt-0.5 text-lg font-semibold text-slate-900">
                    {data.performance_totals.impressions.toLocaleString()}
                  </dd>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Reach</dt>
                  <dd className="mt-0.5 text-lg font-semibold text-slate-900">
                    {data.performance_totals.reach.toLocaleString()}
                  </dd>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Engagements</dt>
                  <dd className="mt-0.5 text-lg font-semibold text-slate-900">
                    {data.performance_totals.engagements.toLocaleString()}
                  </dd>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Conversions</dt>
                  <dd className="mt-0.5 text-lg font-semibold text-slate-900">
                    {data.performance_totals.conversions.toLocaleString()}
                  </dd>
                </div>
              </dl>
            </div>

            {/* Drafts awaiting review */}
            <div className="card p-5 lg:col-span-2">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">Recent Content Drafts</h2>
                <Link href="/content-studio" className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline">
                  Manage drafts <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
              {data.recent_drafts.length === 0 ? (
                <p className="mt-6 text-sm text-slate-500">
                  No drafts yet. Create one manually or request a draft in the AI Content Studio.
                </p>
              ) : (
                <div className="mt-3 divide-y divide-slate-100">
                  {data.recent_drafts.map((d) => (
                    <div key={d.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                      <div className="min-w-0">
                        <div className="truncate text-sm font-medium text-slate-900">{d.title}</div>
                        <div className="text-xs text-slate-500">{d.platform}</div>
                      </div>
                      <div className="flex items-center gap-2">
                        <ProvenanceBadge sourceType={d.source_type} />
                        <StatusBadge status={d.status} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Upcoming manual content plan */}
            <div className="card p-5">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">Planned Content (Manual Only)</h2>
                <Link href="/content-planner" className="text-xs font-medium text-indigo-600 hover:underline">
                  Open planner
                </Link>
              </div>
              {data.upcoming_planned_content.length === 0 ? (
                <p className="mt-4 text-sm text-slate-500">No planned items yet.</p>
              ) : (
                <div className="mt-3 divide-y divide-slate-100">
                  {data.upcoming_planned_content.map((item) => (
                    <div key={item.id} className="flex items-center justify-between gap-2 py-2.5 text-sm">
                      <div className="min-w-0">
                        <div className="truncate font-medium text-slate-900">{item.title}</div>
                        <div className="text-xs text-slate-500">
                          {item.planned_date}
                          {item.planned_time ? ` · ${item.planned_time}` : ""} · {item.platform}
                        </div>
                      </div>
                      <StatusBadge status={item.status} />
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Recent assets */}
            <div className="card p-5">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">Recent Media Assets</h2>
                <Link href="/media" className="text-xs font-medium text-indigo-600 hover:underline">
                  Open library
                </Link>
              </div>
              {data.recent_assets.length === 0 ? (
                <p className="mt-4 text-sm text-slate-500">No assets uploaded yet.</p>
              ) : (
                <div className="mt-3 divide-y divide-slate-100">
                  {data.recent_assets.map((a) => (
                    <div key={a.id} className="flex items-center justify-between gap-2 py-2.5 text-sm">
                      <div className="flex min-w-0 items-center gap-2.5">
                        <FolderOpen className="h-4 w-4 shrink-0 text-slate-400" />
                        <div className="truncate font-medium text-slate-900">{a.title}</div>
                      </div>
                      <span className="badge border border-slate-200 bg-slate-50 text-slate-600 uppercase">
                        {a.extension}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
            <span>
              AI Engine: <strong className="text-slate-700">{data.groq_configured ? "Groq configured" : "Pending API key"}</strong>
            </span>
            <span>
              Database: <strong className="text-slate-700">{data.database_mode}</strong>
            </span>
            <span>
              Embeddings: <strong className="text-slate-700">{data.embedding_provider}</strong>
            </span>
            <span>
              Automation / Auto-publishing: <strong className="text-emerald-700">Disabled by design</strong>
            </span>
          </div>
        </>
      )}
    </div>
  );
}
