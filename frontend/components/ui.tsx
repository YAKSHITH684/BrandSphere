import React from "react";
import type { ContentStatus, SourceType } from "@/types";

export function ProvenanceBadge({ sourceType, isHypothesis = false }: { sourceType: SourceType; isHypothesis?: boolean }) {
  if (isHypothesis) {
    return <span className="badge bg-amber-50 text-amber-700 border border-amber-200">Hypothesis</span>;
  }
  if (sourceType === "verified_research") {
    return <span className="badge bg-emerald-50 text-emerald-700 border border-emerald-200">Verified source</span>;
  }
  if (sourceType === "ai_suggestion") {
    return <span className="badge bg-indigo-50 text-indigo-700 border border-indigo-200">AI suggestion (draft)</span>;
  }
  return <span className="badge bg-slate-100 text-slate-700 border border-slate-200">User provided</span>;
}

export function StatusBadge({ status }: { status: ContentStatus | string }) {
  const styles: Record<string, string> = {
    draft: "bg-slate-100 text-slate-700 border-slate-200",
    review: "bg-amber-50 text-amber-700 border-amber-200",
    approved: "bg-sky-50 text-sky-700 border-sky-200",
    manually_published: "bg-emerald-50 text-emerald-700 border-emerald-200",
    archived: "bg-zinc-100 text-zinc-500 border-zinc-200",
    planning: "bg-indigo-50 text-indigo-700 border-indigo-200",
    active: "bg-emerald-50 text-emerald-700 border-emerald-200",
    completed: "bg-slate-100 text-slate-700 border-slate-200",
  };
  const label = status.replace(/_/g, " ");
  return (
    <span className={`badge border capitalize ${styles[status] || styles.draft}`}>
      {label}
    </span>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
        <p className="mt-1 text-sm text-slate-500">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function AlertBanner({
  kind = "info",
  message,
  onClose,
}: {
  kind?: "info" | "error" | "success" | "warning";
  message: string;
  onClose?: () => void;
}) {
  if (!message) return null;
  const styles = {
    info: "border-slate-200 bg-slate-50 text-slate-700",
    error: "border-rose-200 bg-rose-50 text-rose-700",
    success: "border-emerald-200 bg-emerald-50 text-emerald-700",
    warning: "border-amber-200 bg-amber-50 text-amber-800",
  };
  return (
    <div className={`mb-4 flex items-center justify-between gap-3 rounded-lg border px-4 py-2.5 text-sm ${styles[kind]}`}>
      <span>{message}</span>
      {onClose && (
        <button onClick={onClose} className="text-xs font-medium underline opacity-80 hover:opacity-100">
          Dismiss
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="card flex flex-col items-center justify-center px-6 py-12 text-center">
      <h3 className="text-base font-medium text-slate-900">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-slate-500">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
