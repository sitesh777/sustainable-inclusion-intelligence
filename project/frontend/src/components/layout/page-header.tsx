import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

/** Consistent page masthead used by every route. */
export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  children,
  className,
}: {
  eyebrow: string;
  title: string;
  description?: string;
  actions?: ReactNode;
  children?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "mb-6 flex flex-col gap-4 sm:mb-8 sm:flex-row sm:items-end sm:justify-between",
        className,
      )}
    >
      <div className="min-w-0 max-w-2xl">
        <p className="flex items-center gap-2 text-2xs font-semibold uppercase tracking-[0.16em] text-brand">
          <span className="h-px w-5 bg-brand/50" aria-hidden="true" />
          {eyebrow}
        </p>
        <h1 className="mt-2.5 text-2xl font-semibold tracking-[-0.03em] text-fg sm:text-3xl">
          {title}
        </h1>
        {description && (
          <p className="mt-2 text-sm leading-relaxed text-muted">
            {description}
          </p>
        )}
        {children}
      </div>
      {actions && (
        <div className="flex flex-wrap items-center gap-2 sm:shrink-0">
          {actions}
        </div>
      )}
    </div>
  );
}
