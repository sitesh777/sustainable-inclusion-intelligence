"use client";

import { ChevronRight, PanelLeft, Sparkles } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { ButtonLink } from "@/components/ui/button";
import { cn } from "@/lib/cn";
import { findNav } from "@/lib/nav";

/** Sticky workspace bar: mobile nav trigger, breadcrumb, theme, CTA. */
export function Topbar({ onOpenNav }: { onOpenNav: () => void }) {
  const pathname = usePathname();
  const current = findNav(pathname);
  const title = current?.label ?? "Methodology";

  return (
    <header
      className={cn(
        "sticky top-0 z-30 flex h-16 shrink-0 items-center gap-3 border-b border-line px-4 sm:px-6",
        "bg-[var(--topbar)] backdrop-blur-xl lg:px-8",
      )}
    >
      <button
        type="button"
        onClick={onOpenNav}
        aria-label="Open navigation"
        className="grid size-10 place-items-center rounded-md border border-line bg-surface text-muted shadow-xs transition-colors hover:text-fg lg:hidden"
      >
        <PanelLeft className="size-4.5" aria-hidden="true" />
      </button>

      <nav aria-label="Breadcrumb" className="min-w-0 flex-1">
        <ol className="flex items-center gap-1.5 text-xs">
          <li className="hidden shrink-0 items-center gap-1.5 sm:flex">
            <Link
              href="/"
              className="text-subtle transition-colors hover:text-fg"
            >
              Workspace
            </Link>
            <ChevronRight
              className="size-3 text-line-strong"
              aria-hidden="true"
            />
          </li>
          <li className="min-w-0">
            <span
              aria-current="page"
              className="block truncate font-medium text-fg"
            >
              {title}
            </span>
          </li>
        </ol>
        <p className="hidden text-2xs text-subtle sm:block">
          Sustainable Inclusion Intelligence
        </p>
      </nav>

      <Link
        href="/about"
        className="hidden text-xs font-medium text-muted transition-colors hover:text-fg sm:block"
      >
        Methodology
      </Link>

      <ThemeToggle />

      <ButtonLink
        href="/individual"
        size="sm"
        variant="primary"
        icon={<Sparkles className="size-3.5" />}
        className="hidden sm:inline-flex"
      >
        Run assessment
      </ButtonLink>
    </header>
  );
}
