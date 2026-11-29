import { AlertTriangle, type LucideIcon, RotateCcw } from "lucide-react";
import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";

/** Centred empty state for zero-result surfaces. */
export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  className,
}: {
  icon?: LucideIcon;
  title: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div
      role="status"
      className={cn(
        "flex flex-col items-center justify-center gap-2 px-6 py-12 text-center",
        className,
      )}
    >
      {Icon && (
        <span className="mb-1 grid size-10 place-items-center rounded-lg border border-line bg-sunken text-subtle">
          <Icon className="size-4.5" aria-hidden="true" />
        </span>
      )}
      <p className="text-sm font-medium text-fg">{title}</p>
      {description && (
        <p className="max-w-sm text-xs leading-relaxed text-muted">
          {description}
        </p>
      )}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

/** Error surface with a retry affordance. */
export function ErrorState({
  title = "Something went wrong",
  description,
  onRetry,
  className,
}: {
  title?: string;
  description?: string;
  onRetry?: () => void;
  className?: string;
}) {
  return (
    <div
      role="alert"
      className={cn(
        "flex flex-col items-start gap-2 rounded-lg border border-danger/30 bg-danger-soft px-4 py-3.5",
        className,
      )}
    >
      <p className="flex items-center gap-2 text-xs font-semibold text-danger">
        <AlertTriangle className="size-4" aria-hidden="true" />
        {title}
      </p>
      {description && (
        <p className="text-xs leading-relaxed text-danger/90">{description}</p>
      )}
      {onRetry && (
        <Button
          size="sm"
          variant="secondary"
          onClick={onRetry}
          icon={<RotateCcw className="size-3.5" />}
          className="mt-1"
        >
          Try again
        </Button>
      )}
    </div>
  );
}

/** Neutral inline notice for scope/limitation copy. */
export function Notice({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: "neutral" | "brand" | "warning";
  className?: string;
}) {
  const tones = {
    neutral: "border-line bg-sunken/60 text-muted",
    brand: "border-brand-line bg-brand-soft text-brand",
    warning: "border-warning/25 bg-warning-soft text-warning",
  } as const;

  return (
    <div
      className={cn(
        "rounded-md border px-3.5 py-2.5 text-xs leading-relaxed",
        tones[tone],
        className,
      )}
    >
      {children}
    </div>
  );
}
