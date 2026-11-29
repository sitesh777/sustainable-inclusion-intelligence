"use client";

import { motion, useReducedMotion } from "framer-motion";
import type { ReactNode } from "react";
import { useEffect, useRef, useState } from "react";
import { cn } from "@/lib/cn";
import { placeholderKeys } from "@/lib/keys";
import { EASE } from "@/lib/motion";

/* Skeleton --------------------------------------------------------------- */

export function Skeleton({
  className,
  style,
}: {
  className?: string;
  style?: React.CSSProperties;
}) {
  return (
    <div
      aria-hidden="true"
      style={style}
      className={cn("sii-skeleton rounded-sm", className)}
    />
  );
}

export function SkeletonText({
  lines = 3,
  className,
}: {
  lines?: number;
  className?: string;
}) {
  return (
    <div className={cn("grid gap-2", className)} aria-hidden="true">
      {placeholderKeys(lines).map((key, index) => (
        <Skeleton
          key={key}
          className="h-3"
          style={{ width: index === lines - 1 ? "62%" : "100%" }}
        />
      ))}
    </div>
  );
}

/* Progress --------------------------------------------------------------- */

export function Progress({
  value,
  tone = "brand",
  className,
  label,
}: {
  /** 0–100 */
  value: number;
  tone?: "brand" | "success" | "warning" | "danger";
  className?: string;
  label?: string;
}) {
  const reduced = useReducedMotion();
  const clamped = Math.max(0, Math.min(100, value));
  const toneClass = {
    brand: "bg-brand",
    success: "bg-success",
    warning: "bg-warning",
    danger: "bg-danger",
  }[tone];

  return (
    <div
      role="progressbar"
      aria-valuenow={Math.round(clamped)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label}
      className={cn(
        "h-1.5 w-full overflow-hidden rounded-full bg-sunken",
        className,
      )}
    >
      <motion.div
        className={cn("h-full rounded-full", toneClass)}
        initial={reduced ? false : { width: 0 }}
        animate={{ width: `${clamped}%` }}
        transition={{ duration: reduced ? 0 : 0.7, ease: EASE }}
      />
    </div>
  );
}

/* Animated number -------------------------------------------------------- */

export function AnimatedNumber({
  value,
  decimals = 0,
  duration = 900,
  className,
  prefix,
  suffix,
}: {
  value: number;
  decimals?: number;
  duration?: number;
  className?: string;
  prefix?: ReactNode;
  suffix?: ReactNode;
}) {
  const reduced = useReducedMotion();
  const [display, setDisplay] = useState(reduced ? value : 0);
  const fromRef = useRef(reduced ? value : 0);

  useEffect(() => {
    if (reduced || !Number.isFinite(value)) {
      setDisplay(value);
      fromRef.current = value;
      return;
    }
    const from = fromRef.current;
    const delta = value - from;
    if (delta === 0) return;
    let frame = 0;
    const start = performance.now();

    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - (1 - progress) ** 3;
      const next = from + delta * eased;
      setDisplay(next);
      if (progress < 1) {
        frame = requestAnimationFrame(tick);
      } else {
        fromRef.current = value;
      }
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, duration, reduced]);

  return (
    <span className={cn("tabular", className)}>
      {prefix}
      {display.toLocaleString(undefined, {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      })}
      {suffix}
    </span>
  );
}
