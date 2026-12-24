"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, FilePlus2, Save, Trash2 } from "lucide-react";
import { apiFetch, downloadAuthedFile } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { Report } from "@/types";

const REPORT_TYPES = [
  { value: "market_research", label: "Market Research" },
  { value: "competitor_comparison", label: "Competitor Comparison" },
  { value: "swot", label: "SWOT Analysis" },
  { value: "brand_strategy", label: "Brand Strategy" },
  { value: "campaign_plan", label: "Campaign Plan" },
  { value: "content_plan", label: "Content Plan" },
  { value: "content_performance", label: "Content Performance" },
];

export default function ReportsPage() {
  const { activeWorkspace } = useAuth();
  const [reports, setReports] = useState<Report[]>([]);
  const [selected, setSelected] = useState<Report | null>(null);
  const [reportType, setReportType] = useState("market_research");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [useAi, setUseAi] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    setReports(await apiFetch<Report[]>("/api/reports"));
  }, [activeWorkspace]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError("");
    setMsg("");
    try {
      const rep = await apiFetch<Report>("/api/reports/generate", {
        method: "POST",
        body: JSON.stringify({
          report_type: reportType,
          date_from: dateFrom || null,
          date_to: dateTo || null,
          use_ai: useAi,
        }),
      });
      setReports((prev) => [rep, ...prev]);
      setSelected(rep);
      setMsg("Report draft compiled. You can edit it below and export to PDF.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Report generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const handleSave = async () => {
    if (!selected) return;
    setSaving(true);
    try {
      const updated = await apiFetch<Report>(`/api/reports/${selected.id}`, {
        method: "PUT",
        body: JSON.stringify({
          title: selected.title,
          content_markdown: selected.content_markdown,
          is_draft: selected.is_draft,
        }),
      });
      setSelected(updated);
      setReports((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      setMsg("Report saved.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this report?")) return;
    await apiFetch(`/api/reports/${id}`, { method: "DELETE" });
    setReports((prev) => prev.filter((r) => r.id !== id));
    if (selected?.id === id) setSelected(null);
  };

  return (
    <div>
      <PageHeader
        title="Reports & Export"
        description="Compile structured marketing reports from saved workspace records, optionally polish with Groq, edit, and export to PDF."
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <form onSubmit={handleGenerate} className="card mb-6 grid grid-cols-1 gap-3 p-5 md:grid-cols-12 md:items-end">
        <div className="md:col-span-3">
          <label>Report type</label>
          <select value={reportType} onChange={(e) => setReportType(e.target.value)}>
            {REPORT_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </select>
        </div>
        <div className="md:col-span-2">
          <label>From (optional)</label>
          <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </div>
        <div className="md:col-span-2">
          <label>To (optional)</label>
          <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </div>
        <div className="md:col-span-3 flex items-center pb-2">
          <label className="flex items-center gap-2 text-xs font-medium text-slate-700 mb-0">
            <input type="checkbox" className="h-4 w-4 w-auto" checked={useAi} onChange={(e) => setUseAi(e.target.checked)} />
            Add Groq executive summary
          </label>
        </div>
        <div className="md:col-span-2">
          <button type="submit" disabled={generating} className="btn-primary w-full">
            <FilePlus2 className="h-4 w-4" />
            {generating ? "Building..." : "Generate"}
          </button>
        </div>
      </form>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="card p-4 lg:col-span-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Saved Reports ({reports.length})</h2>
          <div className="space-y-2">
            {reports.length === 0 ? (
              <p className="text-xs text-slate-400">No reports generated yet.</p>
            ) : (
              reports.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setSelected(r)}
                  className={`w-full rounded-lg border p-3 text-left transition ${
                    selected?.id === r.id ? "border-indigo-500 bg-indigo-50/50" : "border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  <div className="truncate text-sm font-medium text-slate-900">{r.title}</div>
                  <div className="mt-1 flex items-center gap-2">
                    <span className="text-[11px] text-slate-500 capitalize">{r.report_type.replace(/_/g, " ")}</span>
                    <ProvenanceBadge sourceType={r.source_type} />
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-8">
          {!selected ? (
            <div className="card flex min-h-[320px] items-center justify-center p-8 text-sm text-slate-500">
              Select a report to edit and export as PDF.
            </div>
          ) : (
            <div className="card space-y-4 p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <ProvenanceBadge sourceType={selected.source_type} />
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => downloadAuthedFile(`/api/reports/${selected.id}/pdf`, `${selected.title.replace(/\s+/g, "-")}.pdf`)}
                    className="btn-secondary py-1.5 text-xs"
                  >
                    <Download className="h-3.5 w-3.5" /> Export PDF
                  </button>
                  <button onClick={() => handleDelete(selected.id)} className="btn-danger py-1.5">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
              <div>
                <label>Report title</label>
                <input value={selected.title} onChange={(e) => setSelected({ ...selected, title: e.target.value })} />
              </div>
              <div>
                <label>Report content (Markdown)</label>
                <textarea
                  rows={14}
                  className="font-mono text-xs"
                  value={selected.content_markdown}
                  onChange={(e) => setSelected({ ...selected, content_markdown: e.target.value })}
                />
              </div>
              {selected.sources?.length > 0 && (
                <div className="rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
                  <strong>Included sources:</strong>
                  <ul className="mt-1 list-inside list-disc">
                    {selected.sources.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
              )}
              <div className="flex justify-end">
                <button onClick={handleSave} disabled={saving} className="btn-primary">
                  <Save className="h-4 w-4" />
                  {saving ? "Saving..." : "Save edits"}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
