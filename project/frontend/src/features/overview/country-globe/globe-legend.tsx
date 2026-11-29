"use client";

import { COLOUR_STOPS, formatMetric, type MetricConfig } from "./config";
import type { GlobeDomain } from "./use-globe-data";

/** Gradient key + coverage note for the active metric. */
export function GlobeLegend({
  metric,
  domain,
  unlocated,
}: {
  metric: MetricConfig;
  domain: GlobeDomain;
  unlocated: { iso3: string; name: string }[];
}) {
  const gradient = `linear-gradient(90deg, ${COLOUR_STOPS.join(", ")})`;

  return (
    <div className="grid gap-2">
      <div className="flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
        <div className="min-w-0">
          <p className="text-2xs font-semibold uppercase tracking-[0.12em] text-subtle">
            {metric.label}
          </p>
          <p className="mt-0.5 text-2xs leading-relaxed text-muted">
            {metric.description}
          </p>
        </div>
        <span className="tabular shrink-0 text-2xs text-subtle">
          {domain.count.toLocaleString()} countries with data
        </span>
      </div>

      <div className="grid gap-1">
        <div
          className="h-2 w-full rounded-full ring-1 ring-inset ring-line/60"
          style={{ backgroundImage: gradient }}
          role="img"
          aria-label={`Colour scale from ${formatMetric(domain.min, metric)} to ${formatMetric(domain.max, metric)} ${metric.unit}`}
        />
        <div className="tabular flex justify-between text-2xs text-subtle">
          <span>{formatMetric(domain.min, metric)} · low</span>
          <span>{metric.unit}</span>
          <span>{formatMetric(domain.max, metric)} · high</span>
        </div>
      </div>

      <p className="text-2xs leading-relaxed text-subtle">
        Dot size and colour scale with the active metric; muted grey dots have
        no observed value for this metric and remain selectable.{" "}
        {unlocated.length > 0 && (
          <>
            No bundled coordinates for{" "}
            {unlocated.map((country, index) => (
              <span key={country.iso3}>
                {index > 0 ? ", " : ""}
                {country.name} ({country.iso3})
              </span>
            ))}{" "}
            — {unlocated.length === 1 ? "it is" : "they are"} excluded from the
            globe but kept in every ranking and export.
          </>
        )}
      </p>
    </div>
  );
}
