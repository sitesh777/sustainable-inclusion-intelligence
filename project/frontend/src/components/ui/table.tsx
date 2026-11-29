"use client";

import { ArrowDown, ArrowUp, ChevronsUpDown } from "lucide-react";
import { type ReactNode, useMemo, useState } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/cn";
import { placeholderKeys } from "@/lib/keys";

export type SortDir = "asc" | "desc";

export type Column<T> = {
  key: string;
  header: ReactNode;
  render: (row: T) => ReactNode;
  /** Presence of this function makes the column sortable. */
  sortValue?: (row: T) => number | string | null | undefined;
  align?: "left" | "right" | "center";
  hideBelow?: "sm" | "md" | "lg";
  headerClassName?: string;
  cellClassName?: string;
};

const hideMap = {
  sm: "hidden sm:table-cell",
  md: "hidden md:table-cell",
  lg: "hidden lg:table-cell",
} as const;

const alignMap = {
  left: "text-left",
  right: "text-right",
  center: "text-center",
} as const;

type DataTableProps<T> = {
  rows: T[];
  columns: Column<T>[];
  rowKey: (row: T) => string;
  loading?: boolean;
  skeletonRows?: number;
  empty?: ReactNode;
  onRowClick?: (row: T) => void;
  isRowActive?: (row: T) => boolean;
  initialSort?: { key: string; dir: SortDir };
  className?: string;
  maxHeight?: string;
  caption?: string;
};

export function DataTable<T>({
  rows,
  columns,
  rowKey,
  loading = false,
  skeletonRows = 8,
  empty,
  onRowClick,
  isRowActive,
  initialSort,
  className,
  maxHeight = "62vh",
  caption,
}: DataTableProps<T>) {
  const [sort, setSort] = useState<{ key: string; dir: SortDir } | null>(
    initialSort ?? null,
  );

  const sorted = useMemo(() => {
    if (!sort) return rows;
    const column = columns.find((c) => c.key === sort.key);
    if (!column?.sortValue) return rows;
    const factor = sort.dir === "asc" ? 1 : -1;
    return [...rows].sort((a, b) => {
      const left = column.sortValue?.(a);
      const right = column.sortValue?.(b);
      // Missing values always sink to the bottom.
      if (left == null && right == null) return 0;
      if (left == null) return 1;
      if (right == null) return -1;
      if (typeof left === "number" && typeof right === "number") {
        return (left - right) * factor;
      }
      return String(left).localeCompare(String(right)) * factor;
    });
  }, [rows, columns, sort]);

  function toggleSort(key: string) {
    setSort((current) => {
      if (current?.key !== key) return { key, dir: "asc" };
      if (current.dir === "asc") return { key, dir: "desc" };
      return null;
    });
  }

  return (
    <div
      className={cn("relative w-full overflow-auto", className)}
      style={{ maxHeight }}
    >
      <table className="w-full border-collapse text-left text-sm">
        {caption && <caption className="sr-only">{caption}</caption>}
        <thead className="sticky top-0 z-10">
          <tr>
            {columns.map((column) => {
              const active = sort?.key === column.key;
              return (
                <th
                  key={column.key}
                  scope="col"
                  aria-sort={
                    active
                      ? sort?.dir === "asc"
                        ? "ascending"
                        : "descending"
                      : column.sortValue
                        ? "none"
                        : undefined
                  }
                  className={cn(
                    "border-b border-line bg-sunken/95 px-2 py-2.5 backdrop-blur-sm first:pl-3 last:pr-3 sm:px-3 sm:first:pl-4 sm:last:pr-4",
                    "text-2xs font-semibold uppercase tracking-[0.09em] text-subtle",
                    alignMap[column.align ?? "left"],
                    column.hideBelow && hideMap[column.hideBelow],
                    column.headerClassName,
                  )}
                >
                  {column.sortValue ? (
                    <button
                      type="button"
                      onClick={() => toggleSort(column.key)}
                      className={cn(
                        "inline-flex items-center gap-1 rounded-sm transition-colors hover:text-fg",
                        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
                        active && "text-fg",
                        column.align === "right" && "flex-row-reverse",
                      )}
                    >
                      {column.header}
                      {active ? (
                        sort?.dir === "asc" ? (
                          <ArrowUp className="size-3" aria-hidden="true" />
                        ) : (
                          <ArrowDown className="size-3" aria-hidden="true" />
                        )
                      ) : (
                        <ChevronsUpDown
                          className="size-3 opacity-40"
                          aria-hidden="true"
                        />
                      )}
                    </button>
                  ) : (
                    column.header
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {loading
            ? placeholderKeys(skeletonRows).map((key) => (
                <tr key={key} className="border-b border-line">
                  {columns.map((column) => (
                    <td
                      key={column.key}
                      className={cn(
                        "px-3 py-3 first:pl-4 last:pr-4",
                        column.hideBelow && hideMap[column.hideBelow],
                      )}
                    >
                      <Skeleton className="h-3.5" />
                    </td>
                  ))}
                </tr>
              ))
            : sorted.map((row) => {
                const active = isRowActive?.(row) ?? false;
                return (
                  <tr
                    key={rowKey(row)}
                    onClick={onRowClick ? () => onRowClick(row) : undefined}
                    tabIndex={onRowClick ? 0 : undefined}
                    onKeyDown={
                      onRowClick
                        ? (event) => {
                            if (event.key === "Enter" || event.key === " ") {
                              event.preventDefault();
                              onRowClick(row);
                            }
                          }
                        : undefined
                    }
                    className={cn(
                      "border-b border-line/70 transition-colors duration-150 last:border-0",
                      onRowClick &&
                        "cursor-pointer hover:bg-sunken/70 focus-visible:bg-sunken/70 focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand",
                      active && "bg-brand-soft/60",
                    )}
                  >
                    {columns.map((column) => (
                      <td
                        key={column.key}
                        className={cn(
                          "px-2 py-2.5 text-muted first:pl-3 last:pr-3 sm:px-3 sm:first:pl-4 sm:last:pr-4",
                          alignMap[column.align ?? "left"],
                          column.hideBelow && hideMap[column.hideBelow],
                          column.cellClassName,
                        )}
                      >
                        {column.render(row)}
                      </td>
                    ))}
                  </tr>
                );
              })}
        </tbody>
      </table>
      {!loading && sorted.length === 0 && empty}
    </div>
  );
}
