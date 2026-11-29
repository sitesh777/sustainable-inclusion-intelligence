"use client";

import { ChevronDown, Search } from "lucide-react";
import { useId, useMemo, useRef, useState } from "react";
import { cn } from "@/lib/cn";
import { flagEmoji, formatMetric, type MetricConfig } from "./config";
import type { GlobeMarker } from "./use-globe-data";

/** How many matches to render at once; typing narrows the list. */
const MAX_RESULTS = 60;

/**
 * Searchable country picker, kept in sync with the globe. This is the keyboard
 * path into the scene: type to filter, ↑/↓ to move, Enter to fly, Escape to
 * close. No pointer is required at any point.
 */
export function CountryPicker({
  markers,
  selected,
  onSelect,
  metric,
  className,
}: {
  markers: GlobeMarker[];
  selected: GlobeMarker | null;
  onSelect: (iso3: string) => void;
  metric: MetricConfig;
  className?: string;
}) {
  const listId = useId();
  const containerRef = useRef<HTMLDivElement>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);

  const sorted = useMemo(
    () => [...markers].sort((a, b) => a.name.localeCompare(b.name)),
    [markers],
  );

  const matches = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return sorted;
    return sorted.filter(
      (marker) =>
        marker.name.toLowerCase().includes(needle) ||
        marker.iso3.toLowerCase().includes(needle),
    );
  }, [sorted, query]);

  const visible = matches.slice(0, MAX_RESULTS);
  const active = Math.min(activeIndex, Math.max(0, visible.length - 1));

  function commit(marker: GlobeMarker) {
    onSelect(marker.iso3);
    setQuery("");
    setOpen(false);
    setActiveIndex(0);
  }

  return (
    <div
      ref={containerRef}
      className={cn("relative w-full sm:w-64", className)}
    >
      <div className="relative">
        <Search
          className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-subtle"
          aria-hidden="true"
        />
        <input
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-label="Search countries for the globe"
          value={query}
          placeholder={selected ? selected.name : "Search a country…"}
          onChange={(event) => {
            setQuery(event.target.value);
            setActiveIndex(0);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onBlur={(event) => {
            if (!containerRef.current?.contains(event.relatedTarget as Node)) {
              setOpen(false);
            }
          }}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setOpen(true);
              setActiveIndex(Math.min(active + 1, visible.length - 1));
            } else if (event.key === "ArrowUp") {
              event.preventDefault();
              setActiveIndex(Math.max(active - 1, 0));
            } else if (event.key === "Enter" && open && visible[active]) {
              event.preventDefault();
              commit(visible[active]);
            } else if (event.key === "Escape") {
              setOpen(false);
            } else if (event.key === "Home") {
              setActiveIndex(0);
            } else if (event.key === "End") {
              setActiveIndex(Math.max(0, visible.length - 1));
            }
          }}
          className="h-11 w-full rounded-md border border-line bg-surface pl-8 pr-8 text-xs text-fg shadow-xs outline-none transition-colors placeholder:text-subtle/80 hover:border-line-strong focus:border-brand focus:ring-[3px] focus:ring-brand/15"
        />
        <ChevronDown
          className={cn(
            "pointer-events-none absolute right-2.5 top-1/2 size-4 -translate-y-1/2 text-subtle transition-transform",
            open && "rotate-180",
          )}
          aria-hidden="true"
        />
      </div>

      {open && (
        <div
          id={listId}
          className="absolute inset-x-0 top-full z-30 mt-1 max-h-64 overflow-y-auto rounded-md border border-line bg-surface p-1 shadow-pop"
        >
          {visible.length === 0 && (
            <p className="px-2.5 py-3 text-2xs text-subtle">
              No country matches “{query}”.
            </p>
          )}
          <ul className="grid gap-0.5">
            {visible.map((marker, index) => (
              <li key={marker.iso3}>
                <button
                  type="button"
                  tabIndex={-1}
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => commit(marker)}
                  onMouseEnter={() => setActiveIndex(index)}
                  className={cn(
                    "flex min-h-11 w-full items-center gap-2 rounded-sm px-2 text-left text-xs transition-colors",
                    index === active && open
                      ? "bg-sunken text-fg"
                      : "text-muted",
                    marker.iso3 === selected?.iso3 && "font-semibold text-fg",
                  )}
                >
                  <span aria-hidden="true">{flagEmoji(marker.iso2)}</span>
                  <span className="min-w-0 flex-1 truncate">{marker.name}</span>
                  <span className="tabular shrink-0 text-2xs text-subtle">
                    {formatMetric(marker.value, metric)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          {matches.length > MAX_RESULTS && (
            <p className="px-2.5 py-1.5 text-2xs text-subtle">
              Showing {MAX_RESULTS} of {matches.length} — refine the search.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
