"use client";

import React, { useCallback, useEffect, useState } from "react";
import { BookOpen, Search, Trash2, Upload } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, EmptyState, PageHeader } from "@/components/ui";
import type { KnowledgeDocument, RetrievedChunk } from "@/types";

export default function KnowledgeBasePage() {
  const { activeWorkspace } = useAuth();
  const [docs, setDocs] = useState<KnowledgeDocument[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [docType, setDocType] = useState("product_catalogue");
  const [uploading, setUploading] = useState(false);

  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<RetrievedChunk[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeWorkspace) return;
    setDocs(await apiFetch<KnowledgeDocument[]>("/api/knowledge/documents"));
  }, [activeWorkspace]);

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
      fd.append("doc_type", docType);
      const doc = await apiFetch<KnowledgeDocument>("/api/knowledge/documents", { method: "POST", body: fd });
      setFile(null);
      setTitle("");
      setMsg(`Indexed "${doc.title}" into ${doc.chunk_count} chunk(s) using ${doc.embedding_provider}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to index document.");
    } finally {
      setUploading(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    setError("");
    try {
      const res = await apiFetch<RetrievedChunk[]>("/api/knowledge/search", {
        method: "POST",
        body: JSON.stringify({ query, top_k: 5 }),
      });
      setHits(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setSearching(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this document and all its indexed chunks?")) return;
    await apiFetch(`/api/knowledge/documents/${id}`, { method: "DELETE" });
    setHits(null);
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Knowledge Base (RAG)"
        description="Upload company docs, catalogues, FAQs, or guidelines (PDF, DOCX, TXT). Strictly isolated per workspace for grounded Groq answers."
      />

      <AlertBanner kind="success" message={msg} onClose={() => setMsg("")} />
      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <form onSubmit={handleUpload} className="card mb-6 grid grid-cols-1 gap-3 p-5 md:grid-cols-12 md:items-end">
        <div className="md:col-span-4">
          <label>Document (PDF, DOCX, TXT)</label>
          <input type="file" required accept=".pdf,.docx,.txt" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </div>
        <div className="md:col-span-3">
          <label>Display title</label>
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="2026 Product Catalogue" />
        </div>
        <div className="md:col-span-3">
          <label>Document type</label>
          <select value={docType} onChange={(e) => setDocType(e.target.value)}>
            <option value="company_profile">Company Profile</option>
            <option value="product_catalogue">Product Catalogue</option>
            <option value="service_description">Service Description</option>
            <option value="brand_guidelines">Brand Guidelines</option>
            <option value="marketing_report">Marketing Report</option>
            <option value="faq">FAQ / Support</option>
          </select>
        </div>
        <div className="md:col-span-2">
          <button type="submit" disabled={uploading || !file} className="btn-primary w-full">
            <Upload className="h-4 w-4" />
            {uploading ? "Indexing..." : "Upload"}
          </button>
        </div>
      </form>

      {/* Retrieval Tester */}
      <div className="card mb-6 p-5">
        <h2 className="text-sm font-semibold text-slate-900">Test Workspace Retrieval</h2>
        <form onSubmit={handleSearch} className="mt-2 flex gap-2">
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Ask a question or search phrases from uploaded documents..." />
          <button type="submit" disabled={searching} className="btn-secondary shrink-0">
            <Search className="h-4 w-4" />
            {searching ? "Searching..." : "Retrieve"}
          </button>
        </form>
        {hits !== null && (
          <div className="mt-4 space-y-2">
            {hits.length === 0 ? (
              <p className="text-xs text-slate-500">No matching excerpts found in this workspace&apos;s knowledge base.</p>
            ) : (
              hits.map((h) => (
                <div key={h.chunk_id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                  <div className="flex items-center justify-between font-semibold text-slate-800">
                    <span>[Doc: {h.document_title}, Chunk #{h.chunk_index}]</span>
                    <span className="text-indigo-600">Score: {h.score.toFixed(3)}</span>
                  </div>
                  <p className="mt-1 whitespace-pre-wrap text-slate-700">{h.text}</p>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      {docs.length === 0 ? (
        <EmptyState title="No knowledge base documents yet" description="Upload business documents so the AI Content Studio and Assistant can cite real workspace facts." />
      ) : (
        <div className="card divide-y divide-slate-100">
          {docs.map((d) => (
            <div key={d.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
              <div className="flex items-center gap-3 min-w-0">
                <BookOpen className="h-5 w-5 shrink-0 text-indigo-600" />
                <div className="min-w-0">
                  <div className="truncate text-sm font-semibold text-slate-900">{d.title}</div>
                  <div className="text-xs text-slate-500">
                    {d.original_filename} · {d.chunk_count} chunk(s) · {(d.size_bytes / 1024).toFixed(1)} KB · {d.embedding_provider}
                  </div>
                </div>
              </div>
              <button onClick={() => handleDelete(d.id)} className="btn-danger py-1.5">
                <Trash2 className="h-3.5 w-3.5" /> Delete
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
