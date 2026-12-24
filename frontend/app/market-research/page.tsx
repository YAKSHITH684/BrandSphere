"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Sparkles, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, EmptyState, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { ResearchItem, SourceType } from "@/types";

const CATEGORIES = [
  { value: "industry_overview", label: "Industry Overview" },
  { value: "market_analysis", label: "Domain & Market Analysis" },
  { value: "persona", label: "Audience / Persona" },
  { value: "pain_points", label: "Customer Pain Points" },
  { value: "opportunities", label: "Market Opportunities" },
  { value: "trends", label: "Trends & Topics" },
];

export default function MarketResearchPage() {
  const { activeWorkspace } = useAuth();
  const [items, setItems] = useState<ResearchItem[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("industry_overview");
  const [content, setContent] = useState("");
  const [sourceType, setSourceType] = useState<SourceType>("user_provided");
  const [sourceUrl, setSourceUrl] = useState("");
  const [retrievedDate, setRetrievedDate] = useState("");
  const [isHypothesis, setIsHypothesis] = useState(false);
  const [tags, setTags] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    try {
      setItems(await apiFetch<ResearchItem[]>("/api/research"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load research.");
    }
  }, [activeWorkspace]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await apiFetch("/api/research", {
        method: "POST",
        body: JSON.stringify({
          title,
          category,
          content,
          source_type: sourceType,
          source_urls: sourceUrl.trim() ? [sourceUrl.trim()] : [],
          retrieved_date: retrievedDate || null,
          is_hypothesis: isHypothesis,
          tags: tags.split(",").map((t) => t.trim()).filter(Boolean),
        }),
      });
      setTitle("");
      setContent("");
      setSourceUrl("");
      setRetrievedDate("");
      setIsHypothesis(false);
      setTags("");
      setShowForm(false);
      setMsg("Research note saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save research note.");
    }
  };

  const handleSummarize = async (item: ResearchItem) => {
    setBusyId(item.id);
    setError("");
    try {
      await apiFetch("/api/research/ai-summary", {
        method: "POST",
        body: JSON.stringify({ research_id: item.id, text: item.content }),
      });
      setMsg("AI summary added as a draft suggestion.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI summary failed.");
    } finally {
      setBusyId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this research note?")) return;
    await apiFetch(`/api/research/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Market Research"
        description="Organize industry notes, personas, pain points, and source URLs. Groq summarizes only what you provide — no fabricated live data."
        actions={
          <button onClick={() => setShowForm(!showForm)} className="btn-primary">
            <Plus className="h-4 w-4" />
            {showForm ? "Cancel" : "Add research note"}
          </button>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      {showForm && (
        <form onSubmit={handleCreate} className="card mb-6 space-y-4 p-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label>Title</label>
              <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="2026 Buyer Interview Summary" />
            </div>
            <div>
              <label>Category</label>
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                {CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label>Provenance</label>
              <select value={sourceType} onChange={(e) => setSourceType(e.target.value as SourceType)}>
                <option value="user_provided">User-provided notes</option>
                <option value="verified_research">Verified external source</option>
              </select>
            </div>
            <div>
              <label>Retrieved date (for external claims)</label>
              <input type="date" value={retrievedDate} onChange={(e) => setRetrievedDate(e.target.value)} />
            </div>
            <div>
              <label>Source URL (optional)</label>
              <input value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} placeholder="https://..." />
            </div>
            <div>
              <label>Tags (comma-separated)</label>
              <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="interviews, SMB, pricing" />
            </div>
          </div>
          <div>
            <label>Findings / Research Notes</label>
            <textarea rows={5} required value={content} onChange={(e) => setContent(e.target.value)} placeholder="Paste notes, quotes, or observations..." />
          </div>
          <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
            <input type="checkbox" className="h-4 w-4 w-auto" checked={isHypothesis} onChange={(e) => setIsHypothesis(e.target.checked)} />
            Mark as hypothesis / uncertain statement requiring verification
          </label>
          <div className="flex justify-end">
            <button type="submit" className="btn-primary">Save note</button>
          </div>
        </form>
      )}

      {items.length === 0 ? (
        <EmptyState
          title="No market research notes yet"
          description="Save industry observations, customer interviews, or verified reports with URLs and retrieval dates."
        />
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <div key={item.id} className="card p-5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{item.title}</h3>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <span className="badge border border-slate-200 bg-slate-50 text-slate-600 capitalize">
                      {item.category.replace(/_/g, " ")}
                    </span>
                    <ProvenanceBadge sourceType={item.source_type} isHypothesis={item.is_hypothesis} />
                    {item.retrieved_date && (
                      <span className="text-xs text-slate-500">Retrieved {item.retrieved_date}</span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleSummarize(item)}
                    disabled={busyId === item.id}
                    className="btn-secondary text-xs py-1.5"
                  >
                    <Sparkles className="h-3.5 w-3.5 text-indigo-600" />
                    {busyId === item.id ? "Summarizing..." : "AI Summarize"}
                  </button>
                  <button onClick={() => handleDelete(item.id)} className="btn-danger py-1.5" aria-label="Delete">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              <p className="mt-3 whitespace-pre-wrap text-sm text-slate-700">{item.content}</p>

              {item.source_urls?.length > 0 && (
                <div className="mt-3 text-xs text-slate-500">
                  Sources:{" "}
                  {item.source_urls.map((u) => (
                    <a key={u} href={u} target="_blank" rel="noreferrer" className="mr-3 text-indigo-600 underline">
                      {u}
                    </a>
                  ))}
                </div>
              )}

              {item.ai_summary && (
                <div className="mt-4 rounded-lg border border-indigo-100 bg-indigo-50/50 p-4">
                  <div className="mb-1 flex items-center gap-2">
                    <span className="text-xs font-semibold text-indigo-800">AI Summary</span>
                    <ProvenanceBadge sourceType="ai_suggestion" />
                  </div>
                  <p className="whitespace-pre-wrap text-sm text-slate-700">{item.ai_summary}</p>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
