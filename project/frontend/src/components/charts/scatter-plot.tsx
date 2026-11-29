"use client";

import { motion, useReducedMotion } from "framer-motion";
import { useState } from "react";
import { cn } from "@/lib/cn";
import { EASE } from "@/lib/motion";

type Point = {
  iso3: string;
  country_name?: string | null;
  financial_access_index: number | null;
  sustainability_index: number | null;
  sii_tier?: string | null;
  sii_rank?: number | null;
  sii_rank_min?: number | null;
  sii_rank_max?: number | null;
};

const PAD = { left: 46, right: 14, top: 14, bottom: 32 };
const W = 480;
const H = 280;
const X0 = PAD.left;
const X1 = W - PAD.right;
const Y0 = PAD.top;
const Y1 = H - PAD.bottom;

const clamp = (value: number) => Math.max(0, Math.min(100, value));
const scaleX = (value: number) => X0 + (clamp(value) / 100) * (X1 - X0);
const scaleY = (value: number) => Y1 - (clamp(value) / 100) * (Y1 - Y0);

/**
 * Financial Access × Sustainability country scatter. Pure SVG so the marks stay crisp at any
 * width; hover/focus reveals the exact values and links into the table.
 */
export function ScatterPlot({
  points,
  className,
}: {
  points: Point[];
  className?: string;
}) {
  const [active, setActive] = useState<string | null>(null);
  const reduced = useReducedMotion();
  const usable = points.filter(
    (point) =>
      point.financial_access_index != null &&
      point.sustainability_index != null,
  );
  const activePoint = usable.find((point) => point.iso3 === active);

  return (
    <div className={cn("relative w-full", className)}>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="w-full"
        role="img"
        aria-label={`Financial Access against Sustainability for ${usable.length} countries`}
      >
        <defs>
          <linearGradient id="scatter-fill" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="var(--brand)" stopOpacity="0.22" />
            <stop offset="100%" stopColor="var(--accent)" stopOpacity="0.08" />
          </linearGradient>
        </defs>

        {/* Plot field */}
        <rect
          x={X0}
          y={Y0}
          width={X1 - X0}
          height={Y1 - Y0}
          fill="url(#scatter-fill)"
          rx="6"
        />

        {/* Grid + axis ticks */}
        {[0, 25, 50, 75, 100].map((tick) => (
          <g key={`grid-${tick}`}>
            <line
              x1={X0}
              x2={X1}
              y1={scaleY(tick)}
              y2={scaleY(tick)}
              stroke="var(--grid)"
              strokeWidth="1"
              strokeDasharray={tick === 0 ? undefined : "3 4"}
            />
            <text
              x={X0 - 8}
              y={scaleY(tick) + 3}
              textAnchor="end"
              className="fill-[var(--subtle)] text-[9px]"
            >
              {tick}
            </text>
            <line
              x1={scaleX(tick)}
              x2={scaleX(tick)}
              y1={Y0}
              y2={Y1}
              stroke="var(--grid)"
              strokeWidth="1"
              strokeDasharray={tick === 0 ? undefined : "3 4"}
            />
            <text
              x={scaleX(tick)}
              y={Y1 + 14}
              textAnchor="middle"
              className="fill-[var(--subtle)] text-[9px]"
            >
              {tick}
            </text>
          </g>
        ))}

        <text
          x={(X0 + X1) / 2}
          y={H - 4}
          textAnchor="middle"
          className="fill-[var(--muted)] text-[10px] font-medium"
        >
          Financial Access →
        </text>
        <text
          x={12}
          y={(Y0 + Y1) / 2}
          textAnchor="middle"
          className="fill-[var(--muted)] text-[10px] font-medium"
          transform={`rotate(-90 12 ${(Y0 + Y1) / 2})`}
        >
          Sustainability →
        </text>

        {/* Marks */}
        {usable.map((point, index) => {
          const cx = scaleX(point.financial_access_index as number);
          const cy = scaleY(point.sustainability_index as number);
          const isActive = active === point.iso3;
          return (
            <a
              key={point.iso3}
              href={`/countries?country=${point.iso3}`}
              aria-label={`${point.country_name ?? point.iso3}: Financial Access ${point.financial_access_index}, Sustainability ${point.sustainability_index}, ${point.sii_tier ?? "indicative"} tier, rank ${point.sii_rank ?? "unscored"}`}
              onMouseEnter={() => setActive(point.iso3)}
              onMouseLeave={() => setActive(null)}
              onFocus={() => setActive(point.iso3)}
              onBlur={() => setActive(null)}
            >
              <circle cx={cx} cy={cy} r={12} fill="transparent" />
              <motion.circle
                cx={cx}
                cy={cy}
                initial={reduced ? false : { r: 0, opacity: 0 }}
                animate={{
                  r: isActive ? 5.5 : 3.6,
                  opacity: isActive ? 1 : 0.62,
                }}
                transition={{
                  duration: reduced ? 0 : 0.35,
                  delay: reduced ? 0 : Math.min(index * 0.006, 0.4),
                  ease: EASE,
                }}
                fill={isActive ? "var(--accent)" : "var(--brand)"}
                stroke="var(--surface)"
                strokeWidth={isActive ? 1.5 : 0}
                style={{ transition: "fill 150ms" }}
              />
            </a>
          );
        })}
      </svg>

      {activePoint && (
        <div
          className="pointer-events-none absolute z-10 -translate-x-1/2 -translate-y-[calc(100%+10px)] rounded-md border border-line bg-raised px-2.5 py-1.5 shadow-pop"
          style={{
            left: `${(scaleX(activePoint.financial_access_index as number) / W) * 100}%`,
            top: `${(scaleY(activePoint.sustainability_index as number) / H) * 100}%`,
          }}
        >
          <p className="text-2xs font-semibold text-fg">
            {activePoint.country_name ?? activePoint.iso3}
          </p>
          <p className="tabular text-2xs text-muted">
            FA {activePoint.financial_access_index} · Sustainability{" "}
            {activePoint.sustainability_index} · {activePoint.sii_tier} · rank #
            {activePoint.sii_rank} ({activePoint.sii_rank_min}–
            {activePoint.sii_rank_max})
          </p>
        </div>
      )}
    </div>
  );
}
