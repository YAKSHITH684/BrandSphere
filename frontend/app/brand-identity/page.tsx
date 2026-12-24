"use client";

import React, { useEffect, useState } from "react";
import { Save, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { BrandGuideline, SourceType } from "@/types";

export default function BrandIdentityPage() {
  const { activeWorkspace } = useAuth();
  const [form, setForm] = useState({
    brand_name: "",
    tagline: "",
    mission: "",
    vision: "",
    positioning_statement: "",
    usp: "",
    brand_personality: "",
    voice_and_tone: "",
    preferred_vocabulary: "",
    words_to_avoid: "",
    color_palette: "",
    typography: "",
    guideline_document: "",
    source_type: "user_provided" as SourceType,
  });
  const [saving, setSaving] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!activeWorkspace) return;
    apiFetch<BrandGuideline>("/api/brand")
      .then((b) => {
        setForm({
          brand_name: b.brand_name,
          tagline: b.tagline,
          mission: b.mission,
          vision: b.vision,
          positioning_statement: b.positioning_statement,
          usp: b.usp,
          brand_personality: b.brand_personality,
          voice_and_tone: b.voice_and_tone,
          preferred_vocabulary: (b.preferred_vocabulary || []).join(", "),
          words_to_avoid: (b.words_to_avoid || []).join(", "),
          color_palette: b.color_palette,
          typography: b.typography,
          guideline_document: b.guideline_document,
          source_type: b.source_type,
        });
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load brand guidelines."));
  }, [activeWorkspace]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    setError("");
    try {
      await apiFetch("/api/brand", {
        method: "PUT",
        body: JSON.stringify({
          ...form,
          preferred_vocabulary: form.preferred_vocabulary.split(",").map((x) => x.trim()).filter(Boolean),
          words_to_avoid: form.words_to_avoid.split(",").map((x) => x.trim()).filter(Boolean),
          is_draft: false,
        }),
      });
      setMsg("Brand guidelines saved for reuse in AI Content Studio.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save brand guidelines.");
    } finally {
      setSaving(false);
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    setError("");
    setMsg("");
    try {
      const res = await apiFetch<{ draft: Record<string, unknown> }>("/api/brand/generate", {
        method: "POST",
        body: JSON.stringify({ include_name_suggestions: !form.brand_name }),
      });
      const d = res.draft;
      setForm({
        brand_name: String(d.brand_name || form.brand_name),
        tagline: String(d.tagline || ""),
        mission: String(d.mission || ""),
        vision: String(d.vision || ""),
        positioning_statement: String(d.positioning_statement || ""),
        usp: String(d.usp || ""),
        brand_personality: String(d.brand_personality || ""),
        voice_and_tone: String(d.voice_and_tone || ""),
        preferred_vocabulary: Array.isArray(d.preferred_vocabulary) ? d.preferred_vocabulary.join(", ") : "",
        words_to_avoid: Array.isArray(d.words_to_avoid) ? d.words_to_avoid.join(", ") : "",
        color_palette: String(d.color_palette || ""),
        typography: String(d.typography || ""),
        guideline_document: String(d.guideline_document || ""),
        source_type: "ai_suggestion",
      });
      setMsg("AI brand draft loaded into the editor. Review, tweak, and click Save guidelines to persist.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Brand generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Brand Identity"
        description="Define your positioning, voice, vocabulary, colors, and typography. Automatically used by AI Content Studio."
        actions={
          <button onClick={handleGenerate} disabled={generating} className="btn-secondary">
            <Sparkles className="h-4 w-4 text-indigo-600" />
            {generating ? "Drafting..." : "AI Draft Guidelines"}
          </button>
        }
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <form onSubmit={handleSave} className="card space-y-5 p-6">
        <div className="flex items-center justify-between">
          <span className="text-sm font-semibold text-slate-900">Brand Guideline Sheet</span>
          <ProvenanceBadge sourceType={form.source_type} />
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label>Brand name</label>
            <input value={form.brand_name} onChange={(e) => setForm({ ...form, brand_name: e.target.value })} />
          </div>
          <div>
            <label>Tagline / Slogan</label>
            <input value={form.tagline} onChange={(e) => setForm({ ...form, tagline: e.target.value })} />
          </div>
          <div>
            <label>Mission</label>
            <textarea rows={2} value={form.mission} onChange={(e) => setForm({ ...form, mission: e.target.value })} />
          </div>
          <div>
            <label>Vision</label>
            <textarea rows={2} value={form.vision} onChange={(e) => setForm({ ...form, vision: e.target.value })} />
          </div>
          <div>
            <label>Positioning statement</label>
            <textarea rows={2} value={form.positioning_statement} onChange={(e) => setForm({ ...form, positioning_statement: e.target.value })} />
          </div>
          <div>
            <label>USP</label>
            <textarea rows={2} value={form.usp} onChange={(e) => setForm({ ...form, usp: e.target.value })} />
          </div>
          <div>
            <label>Brand personality</label>
            <input value={form.brand_personality} onChange={(e) => setForm({ ...form, brand_personality: e.target.value })} placeholder="Calm, sharp, reliable..." />
          </div>
          <div>
            <label>Brand voice and tone</label>
            <input value={form.voice_and_tone} onChange={(e) => setForm({ ...form, voice_and_tone: e.target.value })} placeholder="Confident without hype, concise..." />
          </div>
          <div>
            <label>Preferred vocabulary (comma-separated)</label>
            <input value={form.preferred_vocabulary} onChange={(e) => setForm({ ...form, preferred_vocabulary: e.target.value })} placeholder="clarity, workflow, practical" />
          </div>
          <div>
            <label>Words to avoid (comma-separated)</label>
            <input value={form.words_to_avoid} onChange={(e) => setForm({ ...form, words_to_avoid: e.target.value })} placeholder="synergy, disrupt, revolutionary" />
          </div>
          <div>
            <label>Color palette notes</label>
            <input value={form.color_palette} onChange={(e) => setForm({ ...form, color_palette: e.target.value })} placeholder="Primary Indigo #4F46E5, Slate #0F172A, Canvas #F7F8FA" />
          </div>
          <div>
            <label>Typography recommendations</label>
            <input value={form.typography} onChange={(e) => setForm({ ...form, typography: e.target.value })} placeholder="Inter for UI, JetBrains Mono for metrics" />
          </div>
        </div>

        <div>
          <label>Guideline document (markdown)</label>
          <textarea rows={6} value={form.guideline_document} onChange={(e) => setForm({ ...form, guideline_document: e.target.value })} placeholder="Full editorial rules, visual dos and don'ts..." />
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary">
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save guidelines"}
          </button>
        </div>
      </form>
    </div>
  );
}
