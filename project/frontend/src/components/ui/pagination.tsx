import { ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "@/lib/cn";

/** Compact pagination with an accessible live summary. */
export function Pagination({
  page,
  totalPages,
  onChange,
  className,
}: {
  page: number;
  totalPages: number;
  onChange: (page: number) => void;
  className?: string;
}) {
  if (totalPages <= 1) return null;
  const pages = pageWindow(page, totalPages);

  return (
    <nav
      aria-label="Pagination"
      className={cn("flex items-center justify-between gap-3", className)}
    >
      <p className="text-2xs text-subtle" aria-live="polite">
        Page <span className="tabular text-fg">{page}</span> of{" "}
        <span className="tabular">{totalPages}</span>
      </p>
      <div className="flex items-center gap-1">
        <button
          type="button"
          onClick={() => onChange(page - 1)}
          disabled={page <= 1}
          aria-label="Previous page"
          className="grid size-9 place-items-center rounded-sm border border-line bg-surface text-muted transition-colors hover:text-fg disabled:pointer-events-none disabled:opacity-40"
        >
          <ChevronLeft className="size-4" />
        </button>
        {pages.map((entry) => {
          if (entry.value === "gap") {
            return (
              <span
                key={entry.id}
                className="px-1 text-2xs text-subtle"
                aria-hidden="true"
              >
                …
              </span>
            );
          }
          const target = entry.value;
          return (
            <button
              key={entry.id}
              type="button"
              onClick={() => onChange(target)}
              aria-current={target === page ? "page" : undefined}
              className={cn(
                "tabular size-9 rounded-sm border text-2xs font-medium transition-colors",
                target === page
                  ? "border-brand bg-brand-soft text-brand"
                  : "border-line bg-surface text-muted hover:text-fg",
              )}
            >
              {target}
            </button>
          );
        })}
        <button
          type="button"
          onClick={() => onChange(page + 1)}
          disabled={page >= totalPages}
          aria-label="Next page"
          className="grid size-9 place-items-center rounded-sm border border-line bg-surface text-muted transition-colors hover:text-fg disabled:pointer-events-none disabled:opacity-40"
        >
          <ChevronRight className="size-4" />
        </button>
      </div>
    </nav>
  );
}

type PageEntry = { id: string; value: number | "gap" };

function pageWindow(page: number, total: number): PageEntry[] {
  if (total <= 7) {
    return Array.from({ length: total }, (_, i) => ({
      id: `page-${i + 1}`,
      value: i + 1,
    }));
  }
  const wanted = new Set<number>([1, total, page - 1, page, page + 1]);
  const sorted = [...wanted]
    .filter((value) => value >= 1 && value <= total)
    .sort((a, b) => a - b);
  const values: (number | "gap")[] = [];
  sorted.forEach((value, index) => {
    if (index > 0 && value - sorted[index - 1] > 1) values.push("gap");
    values.push(value);
  });
  return values.map((value, index) => ({
    id: value === "gap" ? `gap-${index}` : `page-${value}`,
    value,
  }));
}
