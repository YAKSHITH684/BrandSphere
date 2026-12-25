"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  BookOpen,
  Briefcase,
  Calendar,
  Compass,
  FileText,
  FolderOpen,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Palette,
  PenSquare,
  Search,
  Settings,
  ShieldCheck,
  Target,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";

const NAV_GROUPS = [
  {
    label: "Workspace",
    items: [
      { href: "/", label: "Dashboard", icon: LayoutDashboard },
      { href: "/business-profile", label: "Business Profile", icon: Briefcase },
    ],
  },
  {
    label: "Research & Strategy",
    items: [
      { href: "/market-research", label: "Market Research", icon: Search },
      { href: "/competitors", label: "Competitors", icon: Users },
      { href: "/swot", label: "SWOT Analysis", icon: ShieldCheck },
      { href: "/brand-identity", label: "Brand Identity", icon: Palette },
      { href: "/strategy", label: "Marketing Strategy", icon: Compass },
    ],
  },
  {
    label: "Planning & Content",
    items: [
      { href: "/campaigns", label: "Campaign Manager", icon: Target },
      { href: "/content-planner", label: "Content Planner", icon: Calendar },
      { href: "/content-studio", label: "AI Content Studio", icon: PenSquare },
      { href: "/media", label: "Media Library", icon: FolderOpen },
    ],
  },
  {
    label: "Insights & Knowledge",
    items: [
      { href: "/analytics", label: "Performance", icon: BarChart3 },
      { href: "/reports", label: "Reports & Export", icon: FileText },
      { href: "/knowledge-base", label: "Knowledge Base", icon: BookOpen },
      { href: "/assistant", label: "AI Assistant", icon: MessageSquare },
    ],
  },
  {
    label: "Account",
    items: [{ href: "/settings", label: "Settings", icon: Settings }],
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, workspaces, activeWorkspace, loading, logout, selectWorkspace } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  const normalizedPath =
    pathname && pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname || "/";
  const isAuthPage = normalizedPath === "/login" || normalizedPath === "/register";

  useEffect(() => {
    if (!isAuthPage && !loading && !user) {
      router.replace("/login");
    }
  }, [isAuthPage, loading, user, router]);

  if (isAuthPage) {
    return <div className="min-h-screen bg-[#f7f8fa]">{children}</div>;
  }

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#f7f8fa] text-sm text-slate-500">
        <div>Loading BrandSphere...</div>
        <Link href="/login" className="text-xs font-medium text-indigo-600 hover:underline">
          Go to sign in
        </Link>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#f7f8fa] text-sm text-slate-500">
        <div>Redirecting to sign in...</div>
        <Link href="/login" className="btn-primary text-xs">
          Open Sign In
        </Link>
      </div>
    );
  }

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-4">
        <Link href="/" className="flex items-center gap-2.5" onClick={() => setMobileOpen(false)}>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white">
            B
          </div>
          <div>
            <div className="text-sm font-semibold leading-none text-slate-900">BrandSphere</div>
            <div className="mt-0.5 text-[11px] text-slate-500">Manual AI Strategy</div>
          </div>
        </Link>
        <button className="lg:hidden text-slate-500" onClick={() => setMobileOpen(false)} aria-label="Close menu">
          <X className="h-5 w-5" />
        </button>
      </div>

      {workspaces.length > 0 && (
        <div className="border-b border-slate-100 px-3 py-3">
          <label className="mb-1 block px-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            Active Workspace
          </label>
          <select
            value={activeWorkspace?.id || ""}
            onChange={(e) => selectWorkspace(e.target.value)}
            className="text-xs font-medium"
          >
            {workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name}
              </option>
            ))}
          </select>
        </div>
      )}

      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-4">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <div className="mb-1 px-2 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              {group.label}
            </div>
            <div className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon;
                const active = normalizedPath === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-sm transition ${
                      active
                        ? "bg-indigo-50 font-medium text-indigo-700"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-slate-200 p-3">
        <div className="mb-2 px-1">
          <div className="truncate text-xs font-medium text-slate-900">{user.full_name}</div>
          <div className="truncate text-[11px] text-slate-500">{user.email}</div>
        </div>
        <button
          onClick={() => {
            logout();
            router.push("/login");
          }}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#f7f8fa] flex">
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex lg:w-60 lg:shrink-0 lg:flex-col lg:border-r lg:border-slate-200 lg:bg-white lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 bg-white shadow-xl">{sidebarContent}</aside>
        </div>
      )}

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white/90 px-4 py-2.5 backdrop-blur lg:hidden">
          <button onClick={() => setMobileOpen(true)} className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100" aria-label="Open menu">
            <Menu className="h-5 w-5" />
          </button>
          <span className="text-sm font-semibold text-slate-900">BrandSphere</span>
          <span className="w-8" />
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
