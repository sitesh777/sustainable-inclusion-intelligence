"use client";

import { useEffect, useState } from "react";
import { RouteTransition } from "@/components/layout/route-transition";
import { Brand, NavList, Sidebar } from "@/components/layout/sidebar";
import { Topbar } from "@/components/layout/topbar";
import { Drawer } from "@/components/ui/dialog";
import { cn } from "@/lib/cn";

const COLLAPSE_KEY = "sii-sidebar-collapsed";

/** Application frame: rail, mobile drawer, topbar, content, footer. */
export function AppShell({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [navOpen, setNavOpen] = useState(false);

  useEffect(() => {
    try {
      setCollapsed(window.localStorage.getItem(COLLAPSE_KEY) === "1");
    } catch {
      /* ignore */
    }
  }, []);

  function toggleCollapse() {
    setCollapsed((value) => {
      const next = !value;
      try {
        window.localStorage.setItem(COLLAPSE_KEY, next ? "1" : "0");
      } catch {
        /* ignore */
      }
      return next;
    });
  }

  return (
    <div className="min-h-dvh bg-bg">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[90] focus:rounded-md focus:bg-brand focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-brand-fg"
      >
        Skip to content
      </a>

      <Sidebar collapsed={collapsed} onToggleCollapse={toggleCollapse} />

      <Drawer
        open={navOpen}
        onClose={() => setNavOpen(false)}
        title="Navigation"
        hideHeader
      >
        <div className="flex h-full flex-col bg-sidebar">
          <div className="flex h-16 items-center justify-between border-b border-sidebar-line px-4">
            <Brand onNavigate={() => setNavOpen(false)} />
            <button
              type="button"
              onClick={() => setNavOpen(false)}
              className="rounded-md px-2 py-1 text-[11px] font-medium text-sidebar-muted transition-colors hover:text-sidebar-fg"
            >
              Close
            </button>
          </div>
          <div className="flex-1 overflow-y-auto px-2.5 py-5">
            <NavList onNavigate={() => setNavOpen(false)} />
          </div>
          <div className="border-t border-sidebar-line px-4 py-3 text-[10px] text-sidebar-muted">
            Research MVP · v1.0
          </div>
        </div>
      </Drawer>

      <div
        className={cn(
          "flex min-h-dvh flex-col transition-[padding] duration-300 ease-out",
          collapsed ? "lg:pl-[76px]" : "lg:pl-[264px]",
        )}
      >
        <Topbar onOpenNav={() => setNavOpen(true)} />
        <main
          id="main"
          className="flex-1 px-4 pb-14 pt-6 sm:px-6 sm:pt-8 lg:px-8"
        >
          <div className="mx-auto w-full max-w-[1400px]">
            <RouteTransition>{children}</RouteTransition>
          </div>
        </main>
        <footer className="border-t border-line px-4 py-4 sm:px-6 lg:px-8">
          <div className="mx-auto flex w-full max-w-[1400px] flex-col gap-2 text-2xs text-subtle sm:flex-row sm:items-center sm:justify-between">
            <p>
              SII prioritises inclusion opportunity. It is not a credit score or
              lending decision.
            </p>
            <p className="flex items-center gap-3">
              <span className="hidden sm:inline">
                Global Findex · EPI · ND-GAIN · IMF FAS
              </span>
              <a href="/about" className="font-medium text-muted hover:text-fg">
                Scope
              </a>
            </p>
          </div>
        </footer>
      </div>
    </div>
  );
}
