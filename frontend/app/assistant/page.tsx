"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Send, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner, PageHeader, ProvenanceBadge } from "@/components/ui";
import type { ChatConversation, ChatMessage } from "@/types";

const STARTERS = [
  "Suggest 4 content pillars for my business.",
  "Explain the strengths and weaknesses in my SWOT analysis.",
  "Draft a LinkedIn post using my saved brand voice.",
  "Summarize my uploaded product catalogue.",
];

export default function AssistantPage() {
  const { activeWorkspace } = useAuth();
  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [useKb, setUseKb] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const loadConversations = useCallback(async () => {
    if (!activeWorkspace) return;
    setConversations(await apiFetch<ChatConversation[]>("/api/assistant/conversations"));
  }, [activeWorkspace]);

  useEffect(() => {
    void loadConversations();
  }, [loadConversations]);

  const openConversation = async (id: string) => {
    setActiveConvId(id);
    setMessages(await apiFetch<ChatMessage[]>(`/api/assistant/conversations/${id}/messages`));
  };

  const startNew = () => {
    setActiveConvId(null);
    setMessages([]);
    setError("");
  };

  const handleDeleteConv = async (id: string) => {
    await apiFetch(`/api/assistant/conversations/${id}`, { method: "DELETE" });
    setConversations((prev) => prev.filter((c) => c.id !== id));
    if (activeConvId === id) startNew();
  };

  const handleSend = async (text?: string) => {
    const content = (text ?? input).trim();
    if (!content) return;
    setSending(true);
    setError("");
    try {
      const res = await apiFetch<{
        conversation_id: string;
        user_message: ChatMessage;
        assistant_message: ChatMessage;
      }>("/api/assistant/chat", {
        method: "POST",
        body: JSON.stringify({
          conversation_id: activeConvId,
          message: content,
          use_knowledge_base: useKb,
        }),
      });
      setActiveConvId(res.conversation_id);
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      setInput("");
      await loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Assistant request failed.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="AI Marketing Assistant"
        description="Ask strategy, content, or document questions grounded in your workspace and RAG knowledge base. Never publishes or acts autonomously."
        actions={
          <button onClick={startNew} className="btn-secondary">
            <Plus className="h-4 w-4" /> New chat
          </button>
        }
      />

      <AlertBanner kind="error" message={error} onClose={() => setError("")} />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="card p-4 lg:col-span-3">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">Conversations</h2>
          <div className="space-y-1.5">
            {conversations.length === 0 ? (
              <p className="text-xs text-slate-400">No conversations yet.</p>
            ) : (
              conversations.map((c) => (
                <div
                  key={c.id}
                  className={`flex items-center justify-between gap-1 rounded-lg px-2.5 py-2 text-xs transition ${
                    activeConvId === c.id ? "bg-indigo-50 text-indigo-700 font-medium" : "text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  <button onClick={() => openConversation(c.id)} className="flex-1 truncate text-left">
                    {c.title}
                  </button>
                  <button onClick={() => handleDeleteConv(c.id)} className="text-slate-400 hover:text-rose-600" aria-label="Delete conversation">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="card flex h-[600px] flex-col lg:col-span-9">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <h3 className="text-base font-semibold text-slate-900">Ask anything about your brand & marketing</h3>
                <p className="mt-1 max-w-md text-xs text-slate-500">
                  BrandSphere attaches your saved business profile, brand guidelines, SWOT, and relevant knowledge base chunks.
                </p>
                <div className="mt-5 grid max-w-xl grid-cols-1 gap-2 sm:grid-cols-2">
                  {STARTERS.map((s) => (
                    <button
                      key={s}
                      onClick={() => handleSend(s)}
                      className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-left text-xs text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/40"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div
                    className={`max-w-[82%] rounded-xl px-4 py-3 text-sm ${
                      m.role === "user"
                        ? "bg-indigo-600 text-white"
                        : "border border-slate-200 bg-slate-50 text-slate-800"
                    }`}
                  >
                    <div className="whitespace-pre-wrap">{m.content}</div>
                    {m.role === "assistant" && (
                      <div className="mt-2 flex flex-wrap items-center gap-1.5 border-t border-slate-200 pt-2">
                        <ProvenanceBadge sourceType="ai_suggestion" />
                        {m.citations?.map((c, idx) => (
                          <span key={idx} className="badge border border-slate-200 bg-white text-slate-600">
                            {c.document_title} (#{c.chunk_index})
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void handleSend();
            }}
            className="border-t border-slate-200 p-4 space-y-2"
          >
            <label className="flex items-center gap-2 text-xs text-slate-600 mb-0">
              <input type="checkbox" className="h-3.5 w-3.5 w-auto" checked={useKb} onChange={(e) => setUseKb(e.target.checked)} />
              Include Knowledge Base (RAG) citations when available
            </label>
            <div className="flex gap-2">
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask a marketing question or request a draft..."
                disabled={sending}
              />
              <button type="submit" disabled={sending || !input.trim()} className="btn-primary shrink-0">
                <Send className="h-4 w-4" />
                {sending ? "Sending..." : "Send"}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
