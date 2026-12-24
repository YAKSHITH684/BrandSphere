"use client";

import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader } from "@/components/ui";
import type { BusinessProfile } from "@/types";

const PLATFORMS = ["LinkedIn", "Instagram", "X", "Facebook", "YouTube Shorts", "TikTok", "Newsletter", "Blog"];

export default function BusinessProfilePage() {
  const { activeWorkspace } = useAuth();
  const [form, setForm] = useState({
    business_name: "",
    business_type: "startup",
    industry: "",
    domain: "",
    website_url: "",
    description: "",
    target_audience: "",
    geographic_market: "",
    business_goals: "",
    usp: "",
    competitors_summary: "",
    preferred_platforms: [] as string[],
    brand_tone: "",
    language: "English",
  });
  const [completeness, setCompleteness] = useState(0);
  const [missing, setMissing] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!activeWorkspace) return;
    apiFetch<BusinessProfile>(`/api/workspaces/${activeWorkspace.id}/business-profile`)
      .then((p) => {
        setForm({
          business_name: p.business_name,
          business_type: p.business_type,
          industry: p.industry,
          domain: p.domain,
          website_url: p.website_url || "",
          description: p.description,
          target_audience: p.target_audience,
          geographic_market: p.geographic_market,
          business_goals: p.business_goals,
          usp: p.usp,
          competitors_summary: p.competitors_summary,
          preferred_platforms: p.preferred_platforms || [],
          brand_tone: p.brand_tone,
          language: p.language || "English",
        });
        setCompleteness(p.completeness_percent);
        setMissing(p.missing_fields || []);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load profile."));
  }, [activeWorkspace]);

  const togglePlatform = (platform: string) => {
    setForm((prev) => ({
      ...prev,
      preferred_platforms: prev.preferred_platforms.includes(platform)
        ? prev.preferred_platforms.filter((p) => p !== platform)
        : [...prev.preferred_platforms, platform],
    }));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWorkspace) return;
    setSaving(true);
    setMsg("");
    setError("");
    try {
      const updated = await apiFetch<BusinessProfile>(
        `/api/workspaces/${activeWorkspace.id}/business-profile`,
        {
          method: "PUT",
          body: JSON.stringify({ ...form, website_url: form.website_url || null }),
        }
      );
      setCompleteness(updated.completeness_percent);
      setMissing(updated.missing_fields || []);
      setMsg("Business profile saved. This context will personalize your AI requests.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Business Profile"
        description="Define your startup or consultancy profile. Saved details personalize Groq drafts, SWOT, and brand guidelines."
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <div className="card mb-6 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-sm font-medium text-slate-900">Profile completeness: {completeness}%</div>
            {missing.length > 0 && (
              <div className="mt-0.5 text-xs text-slate-500">Missing: {missing.join(", ")}</div>
            )}
          </div>
          <div className="h-2.5 w-full max-w-xs rounded-full bg-slate-100">
            <div className="h-2.5 rounded-full bg-indigo-600 transition-all" style={{ width: `${completeness}%` }} />
          </div>
        </div>
      </div>

      <form onSubmit={handleSave} className="card space-y-5 p-6">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label>Business or consultant name</label>
            <input value={form.business_name} onChange={(e) => setForm({ ...form, business_name: e.target.value })} placeholder="Acme Strategy Lab" />
          </div>
          <div>
            <label>Business type</label>
            <select value={form.business_type} onChange={(e) => setForm({ ...form, business_type: e.target.value })}>
              <option value="startup">Startup</option>
              <option value="consultancy">Consultancy</option>
              <option value="small_business">Small business</option>
              <option value="individual_consultant">Individual consultant</option>
            </select>
          </div>
          <div>
            <label>Industry</label>
            <input value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} placeholder="B2B SaaS, Healthcare, Retail..." />
          </div>
          <div>
            <label>Domain / Focus</label>
            <input value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value })} placeholder="RevOps, Product Marketing..." />
          </div>
          <div>
            <label>Website URL (optional)</label>
            <input value={form.website_url} onChange={(e) => setForm({ ...form, website_url: e.target.value })} placeholder="https://example.com" />
          </div>
          <div>
            <label>Geographic market</label>
            <input value={form.geographic_market} onChange={(e) => setForm({ ...form, geographic_market: e.target.value })} placeholder="North America, India, EU..." />
          </div>
        </div>

        <div>
          <label>Product or service description</label>
          <textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="What do you offer and what problem does it solve?" />
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label>Target audience</label>
            <textarea rows={3} value={form.target_audience} onChange={(e) => setForm({ ...form, target_audience: e.target.value })} placeholder="Founders, marketing leads, SMB owners..." />
          </div>
          <div>
            <label>Business goals</label>
            <textarea rows={3} value={form.business_goals} onChange={(e) => setForm({ ...form, business_goals: e.target.value })} placeholder="Grow inbound leads, build authority..." />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label>Unique selling proposition (USP)</label>
            <textarea rows={2} value={form.usp} onChange={(e) => setForm({ ...form, usp: e.target.value })} placeholder="Why should customers pick you?" />
          </div>
          <div>
            <label>Key competitors summary (optional)</label>
            <textarea rows={2} value={form.competitors_summary} onChange={(e) => setForm({ ...form, competitors_summary: e.target.value })} placeholder="List main alternatives (detailed records go in Competitors)" />
          </div>
        </div>

        <div>
          <label>Preferred social platforms</label>
          <div className="mt-1 flex flex-wrap gap-2">
            {PLATFORMS.map((p) => {
              const selected = form.preferred_platforms.includes(p);
              return (
                <button
                  type="button"
                  key={p}
                  onClick={() => togglePlatform(p)}
                  className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                    selected
                      ? "border-indigo-600 bg-indigo-50 text-indigo-700"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  {p}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label>Brand tone</label>
            <input value={form.brand_tone} onChange={(e) => setForm({ ...form, brand_tone: e.target.value })} placeholder="Warm, direct, authoritative..." />
          </div>
          <div>
            <label>Primary language</label>
            <input value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })} placeholder="English" />
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary">
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save profile"}
          </button>
        </div>
      </form>
    </div>
  );
}
