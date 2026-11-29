"use client";

import { motion, useReducedMotion } from "framer-motion";
import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { spring } from "@/lib/motion";

export type TabItem<T extends string> = {
  value: T;
  label: string;
  icon?: ReactNode;
  count?: number;
};

/* Tabs — underline indicator with shared-layout slide ------------------- */

export function Tabs<T extends string>({
  items,
  value,
  onChange,
  className,
  label,
}: {
  items: TabItem<T>[];
  value: T;
  onChange: (value: T) => void;
  className?: string;
  label: string;
}) {
  return (
    <div
      role="tablist"
      aria-label={label}
      className={cn(
        "flex gap-1 overflow-x-auto border-b border-line",
        className,
      )}
    >
      {items.map((item) => {
        const active = item.value === value;
        return (
          <button
            key={item.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.value)}
            className={cn(
              "relative flex shrink-0 items-center gap-2 px-3 py-2.5 text-xs font-medium transition-colors duration-150",
              "focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand",
              active ? "text-fg" : "text-muted hover:text-fg",
            )}
          >
            {item.icon}
            {item.label}
            {item.count !== undefined && (
              <span className="tabular rounded-full border border-line bg-sunken px-1.5 text-2xs text-subtle">
                {item.count}
              </span>
            )}
            {active && (
              <motion.span
                layoutId={`tab-underline-${label}`}
                className="absolute inset-x-1 -bottom-px h-0.5 rounded-full bg-brand"
                transition={spring}
              />
            )}
          </button>
        );
      })}
    </div>
  );
}

/* Segmented control — pill with sliding thumb --------------------------- */

export function Segmented<T extends string>({
  items,
  value,
  onChange,
  label,
  className,
}: {
  items: TabItem<T>[];
  value: T;
  onChange: (value: T) => void;
  label: string;
  className?: string;
}) {
  const reduced = useReducedMotion();
  return (
    <div
      role="tablist"
      aria-label={label}
      className={cn(
        "inline-flex w-full gap-1 rounded-md border border-line bg-sunken p-1",
        className,
      )}
    >
      {items.map((item) => {
        const active = item.value === value;
        return (
          <button
            key={item.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.value)}
            className={cn(
              "relative flex flex-1 items-center justify-center gap-1.5 rounded-sm px-3 py-2 text-xs font-medium transition-colors duration-150",
              "focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand",
              active ? "text-fg" : "text-muted hover:text-fg",
            )}
          >
            {active && (
              <motion.span
                layoutId={`segmented-thumb-${label}`}
                className="absolute inset-0 rounded-sm border border-line bg-surface shadow-xs"
                transition={reduced ? { duration: 0 } : spring}
              />
            )}
            <span className="relative z-10 inline-flex items-center gap-1.5">
              {item.icon}
              {item.label}
            </span>
          </button>
        );
      })}
    </div>
  );
}
