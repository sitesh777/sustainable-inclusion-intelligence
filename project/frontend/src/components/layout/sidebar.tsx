"use client";

import { motion } from "framer-motion";
import { ChevronsLeft, Leaf } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Tooltip } from "@/components/ui/dropdown";
import { cn } from "@/lib/cn";
import { spring } from "@/lib/motion";
import { NAV_GROUPS, type NavItem } from "@/lib/nav";

/* Brand lockup ----------------------------------------------------------- */

export function Brand({
  collapsed = false,
  onNavigate,
}: {
  collapsed?: boolean;
  onNavigate?: () => void;
}) {
  return (
    <Link
      href="/"
      onClick={onNavigate}
      className="flex items-center gap-2.5 rounded-md py-1 transition-colors focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-brand"
      aria-label="SII home"
    >
      <span className="relative grid size-9 shrink-0 place-items-center rounded-[10px] bg-gradient-to-br from-[#12b5a0] to-[#0b6d68] text-white shadow-[0_2px_10px_-2px_rgba(18,181,160,0.7)]">
        <Leaf className="size-4.5" strokeWidth={2.2} aria-hidden="true" />
      </span>
      {!collapsed && (
        <span className="min-w-0 leading-none">
          <span className="block text-base font-semibold tracking-[0.06em] text-sidebar-fg">
            SII
          </span>
          <span className="mt-1 block text-[9px] font-medium uppercase tracking-[0.2em] text-sidebar-muted">
            Intelligence
          </span>
        </span>
      )}
    </Link>
  );
}

/* Single navigation entry ------------------------------------------------ */

function NavLink({
  item,
  active,
  collapsed,
  onNavigate,
}: {
  item: NavItem;
  active: boolean;
  collapsed: boolean;
  onNavigate?: () => void;
}) {
  const Icon = item.icon;

  return (
    <Link
      href={item.href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={cn(
        "group relative flex items-center gap-2.5 rounded-md py-2 text-[13px] font-medium transition-colors duration-150",
        collapsed ? "justify-center px-0" : "px-2.5",
        active ? "text-sidebar-fg" : "text-sidebar-muted hover:text-sidebar-fg",
        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
      )}
    >
      {active && (
        <motion.span
          layoutId="sidebar-active"
          transition={spring}
          className="absolute inset-0 rounded-md border border-white/10 bg-white/[0.08] shadow-[inset_0_1px_0_rgba(255,255,255,0.06)]"
        />
      )}
      <Icon
        className={cn(
          "relative z-10 size-[17px] shrink-0 transition-colors",
          active ? "text-[#4fe0c2]" : "text-sidebar-muted/90",
        )}
        strokeWidth={active ? 2.2 : 1.9}
        aria-hidden="true"
      />
      {!collapsed && (
        <span className="relative z-10 truncate">{item.label}</span>
      )}
      {active && !collapsed && (
        <span className="relative z-10 ml-auto size-1.5 rounded-full bg-[#4fe0c2]" />
      )}
    </Link>
  );
}

/* Nav list --------------------------------------------------------------- */

export function NavList({
  collapsed = false,
  onNavigate,
}: {
  collapsed?: boolean;
  onNavigate?: () => void;
}) {
  const pathname = usePathname();

  return (
    <nav aria-label="Workspace" className="grid gap-5">
      {NAV_GROUPS.map((group) => (
        <div key={group.label} className="grid gap-1">
          {collapsed ? (
            <span className="sr-only">{group.label}</span>
          ) : (
            <span className="px-2.5 pb-1 text-[9px] font-semibold uppercase tracking-[0.16em] text-sidebar-muted/70">
              {group.label}
            </span>
          )}
          {group.items.map((item) => {
            const active = pathname === item.href;

            return collapsed ? (
              <Tooltip key={item.href} content={item.label} side="bottom">
                <NavLink
                  item={item}
                  active={active}
                  collapsed
                  onNavigate={onNavigate}
                />
              </Tooltip>
            ) : (
              <div key={item.href}>
                <NavLink
                  item={item}
                  active={active}
                  collapsed={false}
                  onNavigate={onNavigate}
                />
              </div>
            );
          })}
        </div>
      ))}
    </nav>
  );
}

/* Desktop rail ----------------------------------------------------------- */

export function Sidebar({
  collapsed,
  onToggleCollapse,
}: {
  collapsed: boolean;
  onToggleCollapse: () => void;
}) {
  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-40 hidden flex-col bg-sidebar transition-[width] duration-300 ease-out lg:flex",
        collapsed ? "w-[76px]" : "w-[264px]",
      )}
    >
      <div
        className={cn(
          "flex h-16 items-center border-b border-sidebar-line",
          collapsed ? "justify-center px-3" : "px-4",
        )}
      >
        <Brand collapsed={collapsed} />
      </div>

      <div className="flex-1 overflow-y-auto px-2.5 py-5">
        <NavList collapsed={collapsed} />
      </div>

      <div className="border-t border-sidebar-line p-2.5">
        {!collapsed && (
          <div className="mb-2 flex items-center gap-2 px-2 text-[10px] text-sidebar-muted">
            <span className="relative flex size-1.5">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-emerald-400 opacity-60" />
              <span className="relative inline-flex size-1.5 rounded-full bg-emerald-400" />
            </span>
            <span>Research MVP</span>
            <span className="ml-auto font-medium">v1.0</span>
          </div>
        )}
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className={cn(
            "flex w-full items-center gap-2 rounded-md py-2 text-[11px] font-medium text-sidebar-muted transition-colors hover:bg-white/[0.06] hover:text-sidebar-fg",
            "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
            collapsed ? "justify-center" : "px-2",
          )}
        >
          <ChevronsLeft
            className={cn(
              "size-4 transition-transform duration-300",
              collapsed && "rotate-180",
            )}
            aria-hidden="true"
          />
          {!collapsed && <span>Collapse</span>}
        </button>
      </div>
    </aside>
  );
}
