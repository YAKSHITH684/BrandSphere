"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { API_BASE } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { AlertBanner } from "@/components/ui";

const DEMO_ACCOUNTS = [
  {
    label: "Startup Demo",
    desc: "KiteFlow Studio · Standard user",
    email: "demo@brandsphere.app",
    password: "BrandSphereDemo!23",
  },
  {
    label: "Consultant Demo",
    desc: "Northstar Advisory · Standard user",
    email: "consultant@brandsphere.app",
    password: "ConsultantDemo!23",
  },
  {
    label: "Admin Demo",
    desc: "BrandSphere HQ · Admin panel",
    email: "admin@brandsphere.app",
    password: "AdminDemo!23",
  },
];

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Wake sleeping free-tier backends immediately while /login renders from CDN
  useEffect(() => {
    void fetch(`${API_BASE}/api/health`).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const quickSignIn = async (demoEmail: string, demoPassword: string) => {
    setEmail(demoEmail);
    setPassword(demoPassword);
    setError("");
    setSubmitting(true);
    try {
      await login(demoEmail, demoPassword);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <div className="card w-full max-w-md p-8">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-lg font-bold text-white">
            B
          </div>
          <div>
            <h1 className="text-xl font-semibold text-slate-900">BrandSphere</h1>
            <p className="text-xs text-slate-500">AI-assisted marketing strategy workspace</p>
          </div>
        </div>

        <AlertBanner kind="error" message={error} onClose={() => setError("")} />

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="founder@company.com"
            />
          </div>
          <div>
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          </div>
          <button type="submit" disabled={submitting} className="btn-primary w-full">
            {submitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <p className="mt-5 text-center text-sm text-slate-600">
          New to BrandSphere?{" "}
          <Link href="/register" className="font-medium text-indigo-600 hover:text-indigo-700">
            Create an account
          </Link>
        </p>

        <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-3.5">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-700">Quick Demo Logins</span>
            <span className="text-[10px] text-slate-500">Click to sign in</span>
          </div>
          <div className="space-y-1.5">
            {DEMO_ACCOUNTS.map((acct) => (
              <button
                key={acct.email}
                type="button"
                disabled={submitting}
                onClick={() => void quickSignIn(acct.email, acct.password)}
                className="flex w-full items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-2 text-left transition hover:border-indigo-300 hover:bg-indigo-50/40 disabled:opacity-50"
              >
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-slate-900">{acct.label}</div>
                  <div className="truncate text-[11px] text-slate-500">{acct.desc}</div>
                </div>
                <span className="ml-2 shrink-0 text-[11px] font-medium text-indigo-600">
                  Enter →
                </span>
              </button>
            ))}
          </div>
          <p className="mt-2 text-center text-[10px] text-slate-400">
            Seeded locally via <code className="rounded bg-white px-1 py-0.5">python seed_demo.py</code>
          </p>
        </div>

        <p className="mt-4 text-center text-[11px] text-slate-400">
          All AI actions are user-initiated via Groq. Publishing and scheduling remain strictly manual.
        </p>
      </div>
    </div>
  );
}
