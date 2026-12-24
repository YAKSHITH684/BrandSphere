"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Mic,
  MicOff,
  Send,
  Square,
  Volume2,
  VolumeX,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { ProvenanceBadge } from "@/components/ui";
import type { ChatMessage } from "@/types";

interface BrowserSpeechRecognition {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechRecognitionCtor = new () => BrowserSpeechRecognition;

const QUICK_PROMPTS = [
  "Summarize our business positioning in 2 lines.",
  "Suggest 3 LinkedIn post ideas for this week.",
  "What does our uploaded product guide say about pricing?",
];

function stripForSpeech(text: string): string {
  return text
    .replace(/\[Doc:[^\]]+\]/g, "")
    .replace(/[#*_`>]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function DashboardAssistant() {
  const { activeWorkspace } = useAuth();
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  // Voice Agent state (browser Web Speech API — zero extra keys or servers)
  const [voiceSupported, setVoiceSupported] = useState(true);
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [transcript, setTranscript] = useState("");
  const [lastVoiceReply, setLastVoiceReply] = useState("");
  const recognitionRef = useRef<BrowserSpeechRecognition | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const w = window as unknown as {
      SpeechRecognition?: SpeechRecognitionCtor;
      webkitSpeechRecognition?: SpeechRecognitionCtor;
    };
    setVoiceSupported(Boolean(w.SpeechRecognition || w.webkitSpeechRecognition));
    return () => {
      recognitionRef.current?.stop();
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // Reset quick chat when switching workspaces so context stays strictly isolated
  useEffect(() => {
    setConversationId(null);
    setMessages([]);
    setTranscript("");
    setLastVoiceReply("");
    setError("");
  }, [activeWorkspace?.id]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const stopSpeaking = () => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeaking(false);
  };

  const speakText = (rawText: string) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    stopSpeaking();
    const clean = stripForSpeech(rawText).slice(0, 600);
    if (!clean) return;
    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.rate = 1.02;
    utterance.onstart = () => setSpeaking(true);
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utterance);
  };

  const sendMessage = async (text: string, fromVoice = false) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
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
          conversation_id: conversationId,
          message: trimmed,
          use_knowledge_base: true,
        }),
      });
      setConversationId(res.conversation_id);
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      if (!fromVoice) setInput("");
      if (fromVoice) {
        setLastVoiceReply(res.assistant_message.content);
        if (autoSpeak) speakText(res.assistant_message.content);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach AI assistant.");
    } finally {
      setSending(false);
    }
  };

  const toggleListening = () => {
    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }

    const w = window as unknown as {
      SpeechRecognition?: SpeechRecognitionCtor;
      webkitSpeechRecognition?: SpeechRecognitionCtor;
    };
    const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Ctor) {
      setVoiceSupported(false);
      return;
    }

    stopSpeaking();
    setError("");
    setTranscript("");

    const recognition = new Ctor();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const spoken = event.results?.[0]?.[0]?.transcript || "";
      setTranscript(spoken);
      if (spoken.trim()) {
        void sendMessage(spoken, true);
      }
    };
    recognition.onerror = (event) => {
      setListening(false);
      if (event.error === "not-allowed") {
        setError("Microphone permission was denied. Allow mic access in your browser or use the chat box.");
      } else {
        setError("Voice capture stopped. Try speaking again or type in the chat box.");
      }
    };
    recognition.onend = () => {
      setListening(false);
    };

    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  };

  return (
    <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Simple Chat Box */}
      <div className="card flex flex-col p-5 lg:col-span-7">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Quick AI Chat Box (Demo)</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Ask questions about {activeWorkspace?.name || "this workspace"} using Groq + uploaded RAG docs.
            </p>
          </div>
          <Link
            href="/assistant"
            className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-indigo-600 hover:underline"
          >
            Full assistant <ArrowRight className="h-3 w-3" />
          </Link>
        </div>

        <div className="mt-3 h-52 space-y-2.5 overflow-y-auto rounded-lg border border-slate-100 bg-slate-50 p-3">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <p className="text-xs text-slate-500">Pick a quick demo question or type your own:</p>
              <div className="mt-3 flex flex-wrap justify-center gap-1.5">
                {QUICK_PROMPTS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    disabled={sending}
                    onClick={() => void sendMessage(q, false)}
                    className="rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] text-slate-700 transition hover:border-indigo-300 hover:bg-indigo-50/50 disabled:opacity-50"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m) => (
              <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[85%] rounded-lg px-3 py-2 text-xs ${
                    m.role === "user"
                      ? "bg-indigo-600 text-white"
                      : "border border-slate-200 bg-white text-slate-800"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{m.content}</div>
                  {m.role === "assistant" && (
                    <div className="mt-1.5 flex flex-wrap items-center gap-1">
                      <ProvenanceBadge sourceType="ai_suggestion" />
                      {m.citations?.map((c, idx) => (
                        <span key={idx} className="badge border border-slate-200 bg-slate-50 text-[10px] text-slate-600">
                          {c.document_title} #{c.chunk_index}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {error && <p className="mt-2 text-xs text-rose-600">{error}</p>}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void sendMessage(input, false);
          }}
          className="mt-3 flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about strategy, brand voice, or uploaded docs..."
            disabled={sending}
          />
          <button type="submit" disabled={sending || !input.trim()} className="btn-primary shrink-0">
            <Send className="h-4 w-4" />
            {sending ? "..." : "Send"}
          </button>
        </form>
      </div>

      {/* Simple Voice Agent */}
      <div className="card flex flex-col justify-between p-5 lg:col-span-5">
        <div>
          <div className="flex items-start justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Voice Agent (Demo)</h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Click the mic, ask one question, and hear the reply aloud.
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                if (autoSpeak) stopSpeaking();
                setAutoSpeak(!autoSpeak);
              }}
              className="btn-secondary px-2.5 py-1 text-[11px]"
              title="Toggle spoken reply"
            >
              {autoSpeak ? <Volume2 className="h-3.5 w-3.5 text-indigo-600" /> : <VolumeX className="h-3.5 w-3.5 text-slate-400" />}
              {autoSpeak ? "Voice on" : "Muted"}
            </button>
          </div>

          <div className="mt-4 flex flex-col items-center justify-center rounded-lg border border-slate-100 bg-slate-50 px-4 py-5 text-center">
            <button
              type="button"
              onClick={toggleListening}
              disabled={!voiceSupported || sending}
              className={`flex h-16 w-16 items-center justify-center rounded-full shadow-sm transition ${
                listening
                  ? "bg-rose-600 text-white ring-4 ring-rose-200 hover:bg-rose-700"
                  : "bg-indigo-600 text-white hover:bg-indigo-700"
              } disabled:cursor-not-allowed disabled:opacity-50`}
              aria-label={listening ? "Stop listening" : "Start voice question"}
            >
              {listening ? <MicOff className="h-7 w-7" /> : <Mic className="h-7 w-7" />}
            </button>

            <div className="mt-3 text-xs font-medium text-slate-800">
              {!voiceSupported
                ? "Voice input not supported in this browser (use Chrome/Edge or the chat box)."
                : listening
                  ? "Listening... speak now, then pause."
                  : sending
                    ? "Thinking with Groq..."
                    : speaking
                      ? "Speaking reply..."
                      : "Tap microphone to ask a question"}
            </div>

            {speaking && (
              <button type="button" onClick={stopSpeaking} className="btn-secondary mt-2 py-1 text-xs">
                <Square className="h-3 w-3" /> Stop speaking
              </button>
            )}

            {transcript && (
              <div className="mt-3 w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-left text-[11px] text-slate-700">
                <span className="font-semibold text-slate-500">You said: </span>
                {transcript}
              </div>
            )}

            {lastVoiceReply && (
              <div className="mt-2 max-h-24 w-full overflow-y-auto rounded-md border border-indigo-100 bg-indigo-50/50 px-3 py-2 text-left text-[11px] text-slate-700">
                <span className="font-semibold text-indigo-700">Reply: </span>
                {lastVoiceReply}
              </div>
            )}
          </div>
        </div>

        <p className="mt-3 rounded-lg bg-slate-50 px-3 py-2 text-[11px] leading-relaxed text-slate-500">
          <strong className="text-slate-700">How it works:</strong> Browser Web Speech API turns your
          voice into text → calls <code className="rounded bg-white px-1">/api/assistant/chat</code>{" "}
          (Groq + RAG) → reads the draft answer back aloud. User-initiated only.
        </p>
      </div>
    </div>
  );
}
