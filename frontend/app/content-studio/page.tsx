"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, CheckCircle2, Copy, Save, Sparkles, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, ProvenanceBadge, StatusBadge } from "@/components/ui";
import type { Campaign, ContentDraft, ContentStatus } from "@/types";

const PLATFORMS = ["LinkedIn", "Instagram", "Facebook", "X", "Short-form Video Script", "Product Description"];
const TYPES = [
  "LinkedIn post",
  "Instagram caption",
  "Instagram carousel outline",
  "Facebook post",
  "X post",
  "Short-form video script",
  "Promotional copy",
  "Educational content",
  "Thought-leadership post",
  "Product/service description",
];

export default function ContentStudioPage() {
  const { activeWorkspace } = useAuth();
  const [drafts, setDrafts] = useState<ContentDraft[]>([]);
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [selected, setSelected] = useState<ContentDraft | null>(null);
  const [copied, setCopied] = useState(false);

  // Generation form
  const [platform, setPlatform] = useState("LinkedIn");
  const [contentType, setContentType] = useState("LinkedIn post");
  const [topic, setTopic] = useState("");
  const [campaignId, setCampaignId] = useState("");
  const [objective, setObjective] = useState("Educate and drive engagement");
  const [tone, setTone] = useState("");
  const [length, setLength] = useState<"short" | "medium" | "long">("medium");
  const [productDetails, setProductDetails] = useState("");
  const [useKb, setUseKb] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    const [dList, cList] = await Promise.all([
      apiFetch<ContentDraft[]>("/api/content"),
      apiFetch<Campaign[]>("/api/campaigns"),
    ]);
    setDrafts(dList);
    setCampaigns(cList);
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
      const draft = await apiFetch<ContentDraft>("/api/content/generate", {
        method: "POST",
        body: JSON.stringify({
          platform,
          content_type: contentType,
          topic,
          campaign_id: campaignId || null,
          objective,
          tone,
          length,
          product_details: productDetails,
          use_knowledge_base: useKb,
          num_alternatives: 2,
          save_draft: true,
        }),
      });
      setDrafts((prev) => [draft, ...prev]);
      setSelected(draft);
      setMsg("Draft generated via Groq. Review, edit, and publish manually outside BrandSphere.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveEdit = async () => {
    if (!selected) return;
    setSaving(true);
    setError("");
    try {
      const updated = await apiFetch<ContentDraft>(`/api/content/${selected.id}`, {
        method: "PUT",
        body: JSON.stringify({
          title: selected.title,
          body: selected.body,
          cta: selected.cta,
          hashtags: selected.hashtags,
          status: selected.status,
        }),
      });
      setSelected(updated);
      setDrafts((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      setMsg("Draft updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save draft.");
    } finally {
      setSaving(false);
    }
  };

  const handleReview = async () => {
    if (!selected) return;
    setReviewing(true);
    setError("");
    try {
      const updated = await apiFetch<ContentDraft>(`/api/content/${selected.id}/review`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      setSelected(updated);
      setDrafts((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      setMsg("Qualitative brand-guideline review completed.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Quality review failed.");
    } finally {
      setReviewing(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this draft?")) return;
    await apiFetch(`/api/content/${id}`, { method: "DELETE" });
    setDrafts((prev) => prev.filter((d) => d.id !== id));
    if (selected?.id === id) setSelected(null);
  };

  const handleCopy = async () => {
    if (!selected) return;
    const text = [
      selected.body,
      selected.cta,
      selected.hashtags.map((h) => `#${h.replace(/^#/, "")}`).join(" "),
    ]
      .filter(Boolean)
      .join("\n\n");
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div>
      <PageHeader
        title="AI Content Studio"
        description="Generate brand-aware social drafts on demand via Groq, evaluate quality, edit, copy, and publish manually outside the platform."
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Request form + Draft list */}
        <div className="space-y-6 lg:col-span-5">
          <form onSubmit={handleGenerate} className="card space-y-3 p-5">
            <h2 className="text-sm font-semibold text-slate-900">Generate New Draft (User-Initiated)</h2>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label>Platform</label>
                <select value={platform} onChange={(e) => setPlatform(e.target.value)}>
                  {PLATFORMS.map((p) => <option key={p}>{p}</option>)}
                </select>
              </div>
              <div>
                <label>Length</label>
                <select value={length} onChange={(e) => setLength(e.target.value as "short" | "medium" | "long")}>
                  <option value="short">Short</option>
                  <option value="medium">Medium</option>
                  <option value="long">Long</option>
                </select>
              </div>
            </div>
            <div>
              <label>Content format</label>
              <select value={contentType} onChange={(e) => setContentType(e.target.value)}>
                {TYPES.map((t) => <option key={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label>Topic or hook</label>
              <input required value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="3 mistakes startups make on LinkedIn" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label>Campaign (optional)</label>
                <select value={campaignId} onChange={(e) => setCampaignId(e.target.value)}>
                  <option value="">None</option>
                  {campaigns.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div>
                <label>Tone override</label>
                <input value={tone} onChange={(e) => setTone(e.target.value)} placeholder="Use brand voice" />
              </div>
            </div>
            <div>
              <label>Objective</label>
              <input value={objective} onChange={(e) => setObjective(e.target.value)} />
            </div>
            <div>
              <label>Product / context notes (optional)</label>
              <textarea rows={2} value={productDetails} onChange={(e) => setProductDetails(e.target.value)} placeholder="Any specifics to highlight..." />
            </div>
            <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
              <input type="checkbox" className="h-4 w-4 w-auto" checked={useKb} onChange={(e) => setUseKb(e.target.checked)} />
              Retrieve context from uploaded Knowledge Base (RAG)
            </label>
            <button type="submit" disabled={generating} className="btn-primary w-full">
              <Sparkles className="h-4 w-4" />
              {generating ? "Generating with Groq..." : "Generate Draft"}
            </button>
          </form>

          <div className="card p-4">
            <h2 className="mb-3 text-sm font-semibold text-slate-900">Saved Drafts ({drafts.length})</h2>
            <div className="max-h-96 space-y-2 overflow-y-auto pr-1">
              {drafts.length === 0 ? (
                <p className="text-xs text-slate-400">No drafts saved yet.</p>
              ) : (
                drafts.map((d) => (
                  <button
                    key={d.id}
                    onClick={() => setSelected(d)}
                    className={`w-full rounded-lg border p-3 text-left transition ${
                      selected?.id === d.id
                        ? "border-indigo-500 bg-indigo-50/50"
                        : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <div className="truncate text-sm font-medium text-slate-900">{d.title}</div>
                    <div className="mt-1 flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] text-slate-500">{d.platform}</span>
                      <StatusBadge status={d.status} />
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Right: Editor & Quality Review */}
        <div className="lg:col-span-7">
          {!selected ? (
            <div className="card flex h-full min-h-[360px] items-center justify-center p-8 text-center text-sm text-slate-500">
              Select a saved draft or generate a new one using Groq to edit, copy, and run a brand-voice review.
            </div>
          ) : (
            <div className="card space-y-4 p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <ProvenanceBadge sourceType={selected.source_type} />
                  <StatusBadge status={selected.status} />
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button onClick={handleCopy} className="btn-secondary py-1.5 text-xs">
                    {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                    {copied ? "Copied" : "Copy"}
                  </button>
                  <button onClick={handleReview} disabled={reviewing} className="btn-secondary py-1.5 text-xs">
                    <CheckCircle2 className="h-3.5 w-3.5 text-indigo-600" />
                    {reviewing ? "Reviewing..." : "Quality Review"}
                  </button>
                  <button onClick={() => handleDelete(selected.id)} className="btn-danger py-1.5">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <label>Draft title</label>
                  <input value={selected.title} onChange={(e) => setSelected({ ...selected, title: e.target.value })} />
                </div>
                <div>
                  <label>Status</label>
                  <select
                    value={selected.status}
                    onChange={(e) => setSelected({ ...selected, status: e.target.value as ContentStatus })}
                  >
                    <option value="draft">Draft</option>
                    <option value="review">In Review</option>
                    <option value="approved">Approved</option>
                    <option value="manually_published">Manually Published</option>
                    <option value="archived">Archived</option>
                  </select>
                </div>
              </div>

              <div>
                <label>Content body</label>
                <textarea
                  rows={8}
                  value={selected.body}
                  onChange={(e) => setSelected({ ...selected, body: e.target.value })}
                />
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label>Call to action</label>
                  <input value={selected.cta} onChange={(e) => setSelected({ ...selected, cta: e.target.value })} />
                </div>
                <div>
                  <label>Hashtags (comma-separated)</label>
                  <input
                    value={selected.hashtags.join(", ")}
                    onChange={(e) =>
                      setSelected({
                        ...selected,
                        hashtags: e.target.value.split(",").map((h) => h.trim().replace(/^#/, "")).filter(Boolean),
                      })
                    }
                  />
                </div>
              </div>

              <div className="flex justify-end">
                <button onClick={handleSaveEdit} disabled={saving} className="btn-primary">
                  <Save className="h-4 w-4" />
                  {saving ? "Saving..." : "Save changes"}
                </button>
              </div>

              {selected.alternatives?.length > 0 && (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <div className="mb-2 text-xs font-semibold uppercase text-slate-500">Alternative Drafts</div>
                  <div className="space-y-2">
                    {selected.alternatives.map((alt, i) => (
                      <div key={i} className="rounded border border-slate-200 bg-white p-3 text-xs text-slate-700">
                        <div className="whitespace-pre-wrap">{alt}</div>
                        <button
                          onClick={() => setSelected({ ...selected, body: alt })}
                          className="mt-2 font-medium text-indigo-600 hover:underline"
                        >
                          Use this version
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {selected.quality_review && (
                <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-4 text-sm">
                  <div className="mb-2 flex items-center gap-2">
                    <span className="font-semibold text-indigo-900">Qualitative Quality Review</span>
                    <ProvenanceBadge sourceType="ai_suggestion" />
                  </div>
                  {selected.quality_review.overall_assessment && (
                    <p className="text-slate-700">{selected.quality_review.overall_assessment}</p>
                  )}
                  {selected.quality_review.brand_voice_notes && (
                    <p className="mt-2 text-xs text-slate-600">
                      <strong>Brand voice:</strong> {selected.quality_review.brand_voice_notes}
                    </p>
                  )}
                  {selected.quality_review.issues && selected.quality_review.issues.length > 0 && (
                    <ul className="mt-3 space-y-1.5 text-xs text-slate-700">
                      {selected.quality_review.issues.map((issue, idx) => (
                        <li key={idx} className="rounded bg-white p-2 border border-indigo-100">
                          <strong>{issue.area}:</strong> {issue.finding} — <span className="text-indigo-700">{issue.suggestion}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                  {selected.quality_review.improved_version && (
                    <button
                      onClick={() =>
                        setSelected({
                          ...selected,
                          body: selected.quality_review?.improved_version || selected.body,
                        })
                      }
                      className="btn-secondary mt-3 text-xs py-1.5"
                    >
                      Apply suggested rewrite
                    </button>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
