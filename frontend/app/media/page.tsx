"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, Eye, FileText, Trash2, Upload } from "lucide-react";
import { apiFetch, downloadAuthedFile, fetchAuthedBlobUrl } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, EmptyState, PageHeader } from "@/components/ui";
import type { MediaAsset } from "@/types";

export default function MediaLibraryPage() {
  const { activeWorkspace } = useAuth();
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [search, setSearch] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("brand");
  const [tags, setTags] = useState("");
  const [uploading, setUploading] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<{ url: string; name: string; isImage: boolean } | null>(null);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    const qs = search.trim() ? `?q=${encodeURIComponent(search.trim())}` : "";
    setAssets(await apiFetch<MediaAsset[]>(`/api/media${qs}`));
  }, [activeWorkspace, search]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError("");
    setMsg("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("title", title || file.name);
      fd.append("category", category);
      fd.append("tags", tags);
      await apiFetch("/api/media/upload", { method: "POST", body: fd });
      setFile(null);
      setTitle("");
      setTags("");
      setMsg("File uploaded safely.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handlePreview = async (asset: MediaAsset) => {
    try {
      const url = await fetchAuthedBlobUrl(`/api/media/${asset.id}/file`);
      setPreviewUrl({ url, name: asset.title, isImage: asset.mime_type.startsWith("image/") });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Preview unavailable.");
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this file permanently?")) return;
    await apiFetch(`/api/media/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Media Library"
        description="Upload and organize marketing assets (PNG, JPG, WEBP, PDF, DOCX, TXT). Groq text generation does not create images."
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <form onSubmit={handleUpload} className="card mb-6 grid grid-cols-1 gap-3 p-5 md:grid-cols-12 md:items-end">
        <div className="md:col-span-3">
          <label>File (max 10 MB)</label>
          <input
            type="file"
            required
            accept=".png,.jpg,.jpeg,.webp,.pdf,.docx,.txt"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
        </div>
        <div className="md:col-span-3">
          <label>Title</label>
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Launch banner" />
        </div>
        <div className="md:col-span-2">
          <label>Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="brand">Brand</option>
            <option value="campaign">Campaign</option>
            <option value="social">Social</option>
            <option value="document">Document</option>
            <option value="general">General</option>
          </select>
        </div>
        <div className="md:col-span-2">
          <label>Tags</label>
          <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="q1, hero" />
        </div>
        <div className="md:col-span-2">
          <button type="submit" disabled={uploading || !file} className="btn-primary w-full">
            <Upload className="h-4 w-4" />
            {uploading ? "Uploading..." : "Upload"}
          </button>
        </div>
      </form>

      <div className="mb-4 max-w-sm">
        <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by title, filename, or tag..." />
      </div>

      {assets.length === 0 ? (
        <EmptyState title="No assets in library" description="Upload images or documents to keep your campaign materials organized." />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {assets.map((a) => (
            <div key={a.id} className="card p-4 flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <FileText className="h-4 w-4 shrink-0 text-slate-400" />
                    <div className="truncate text-sm font-semibold text-slate-900">{a.title}</div>
                  </div>
                  <span className="badge border border-slate-200 bg-slate-50 text-slate-600 uppercase">{a.extension}</span>
                </div>
                <div className="mt-1 truncate text-xs text-slate-500">
                  {a.original_filename} · {(a.size_bytes / 1024).toFixed(1)} KB
                </div>
                <div className="mt-2 flex flex-wrap gap-1">
                  <span className="badge bg-indigo-50 text-indigo-700">{a.category}</span>
                  {a.tags.map((t) => <span key={t} className="badge bg-slate-100 text-slate-600">{t}</span>)}
                </div>
              </div>
              <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-3">
                <button onClick={() => handlePreview(a)} className="btn-secondary flex-1 py-1 text-xs">
                  <Eye className="h-3.5 w-3.5" /> Preview
                </button>
                <button onClick={() => downloadAuthedFile(`/api/media/${a.id}/file`, a.original_filename)} className="btn-secondary py-1 px-2 text-xs" title="Download">
                  <Download className="h-3.5 w-3.5" />
                </button>
                <button onClick={() => handleDelete(a.id)} className="btn-danger py-1 px-2" title="Delete">
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {previewUrl && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4" onClick={() => { URL.revokeObjectURL(previewUrl.url); setPreviewUrl(null); }}>
          <div className="card max-h-[85vh] w-full max-w-3xl overflow-auto p-4" onClick={(e) => e.stopPropagation()}>
            <div className="mb-3 flex items-center justify-between">
              <div className="text-sm font-semibold">{previewUrl.name}</div>
              <button onClick={() => { URL.revokeObjectURL(previewUrl.url); setPreviewUrl(null); }} className="btn-secondary py-1 text-xs">
                Close
              </button>
            </div>
            {previewUrl.isImage ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={previewUrl.url} alt={previewUrl.name} className="mx-auto max-h-[70vh] rounded-lg" />
            ) : (
              <iframe src={previewUrl.url} title={previewUrl.name} className="h-[70vh] w-full rounded-lg border" />
            )}
          </div>
        </div>
      )}
    </div>
  );
}
