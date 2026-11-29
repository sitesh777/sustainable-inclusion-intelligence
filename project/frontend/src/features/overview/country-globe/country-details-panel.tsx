"use client";

import { motion, useReducedMotion } from "framer-motion";
import { ArrowUpRight, X } from "lucide-react";
import Link from "next/link";
import { Badge } from "@/components/ui/card";
import { cn } from "@/lib/cn";
import { fmt } from "@/lib/format";
import { EASE } from "@/lib/motion";
import { flagEmoji, formatMetric, type MetricConfig } from "./config";
import type { GlobeDomain, GlobeMarker } from "./use-globe-data";

function Stat({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div className="rounded-md border border-line/70 bg-surface/70 px-2.5 py-2">
      <dt className="text-2xs leading-snug text-subtle">{label}</dt>
      <dd className="tabular mt-0.5 text-sm font-semibold leading-tight text-fg">
        {value}
      </dd>
      {hint && (
        <p className="mt-0.5 text-2xs leading-snug text-subtle">{hint}</p>
      )}
    </div>
  );
}

/**
 * Real country context for the selected globe marker. Every number is the
 * value returned by `/api/v1/countries`; vintage years are shown, not implied.
 */
export function CountryDetailsPanel({
  marker,
  metric,
  domain,
  ranked,
  onSelect,
  onClear,
  className,
}: {
  marker: GlobeMarker | null;
  metric: MetricConfig;
  domain: GlobeDomain;
  ranked: GlobeMarker[];
  onSelect: (iso3: string) => void;
  onClear: () => void;
  className?: string;
}) {
  const reduced = useReducedMotion();

  if (!marker) {
    const leaders = ranked.slice(0, 5);
    return (
      <div
        className={cn(
          "flex h-full max-h-[78vh] flex-col gap-3 overflow-y-auto rounded-lg border border-dashed border-line bg-sunken/40 p-4",
          className,
        )}
      >
        <p className="text-xs font-medium text-fg">No country selected</p>
        <p className="text-2xs leading-relaxed text-muted">
          Click a dot on the globe, or search above, to open its country
          context. Keyboard users can start from the leaders below.
        </p>
        <ol className="grid gap-1">
          {leaders.map((leader, index) => (
            <li key={leader.iso3}>
              <button
                type="button"
                onClick={() => onSelect(leader.iso3)}
                className="flex min-h-11 w-full items-center gap-2 rounded-md border border-line/60 bg-surface px-2.5 text-left text-xs text-muted transition-colors hover:border-line-strong hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
              >
                <span className="tabular w-4 text-2xs text-subtle">
                  {index + 1}
                </span>
                <span aria-hidden="true">{flagEmoji(leader.iso2)}</span>
                <span className="min-w-0 flex-1 truncate">{leader.name}</span>
                <span className="tabular text-2xs font-semibold text-fg">
                  {formatMetric(leader.value, metric)}
                </span>
              </button>
            </li>
          ))}
        </ol>
        <p className="mt-auto text-2xs leading-relaxed text-subtle">
          Top five on {metric.shortLabel}. Scale{" "}
          {formatMetric(domain.min, metric)}–{formatMetric(domain.max, metric)}.
        </p>
      </div>
    );
  }

  const country = marker.country;

  return (
    <motion.div
      key={marker.iso3}
      initial={reduced ? false : { opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      exit={reduced ? undefined : { opacity: 0, y: 8 }}
      transition={{ duration: reduced ? 0 : 0.28, ease: EASE }}
      className={cn(
        "flex h-full max-h-[78vh] flex-col gap-3 overflow-y-auto rounded-lg border border-line bg-sunken/40 p-4",
        className,
      )}
    >
      <div className="flex items-start gap-2.5">
        <span className="text-2xl leading-none" aria-hidden="true">
          {flagEmoji(marker.iso2)}
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-fg">
            {marker.name}
          </p>
          <p className="tabular text-2xs text-subtle">{marker.iso3}</p>
        </div>
        <button
          type="button"
          onClick={onClear}
          aria-label={`Close ${marker.name} details`}
          className="-mr-1 -mt-1 grid size-11 shrink-0 place-items-center rounded-md text-subtle transition-colors hover:bg-surface hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
        >
          <X className="size-4" aria-hidden />
        </button>
      </div>

      <div className="flex items-end justify-between gap-3 rounded-md border border-brand-line/60 bg-brand-soft/50 px-3 py-2.5">
        <div>
          <p className="text-2xs uppercase tracking-[0.12em] text-brand">
            {metric.shortLabel}
          </p>
          <p className="tabular mt-0.5 text-xl font-semibold leading-none text-fg">
            {formatMetric(marker.value, metric)}
          </p>
          <p className="mt-1 text-2xs text-muted">{metric.unit}</p>
        </div>
        {marker.rank ? (
          <Badge tone="brand">
            {marker.tier ? `${marker.tier} · ` : ""}Rank #{marker.rank}
            {marker.rankMin != null && marker.rankMax != null
              ? ` (${marker.rankMin}–${marker.rankMax})`
              : ""}
          </Badge>
        ) : metric.key === "index" && country.sii_index == null ? (
          <div className="text-right">
            <Badge tone="neutral">SII composite unavailable</Badge>
            {country.sii_missing_components?.length ? (
              <p className="mt-1 text-2xs text-muted">
                Missing: {country.sii_missing_components.join(", ")}
              </p>
            ) : null}
          </div>
        ) : metric.key === "financial_access" &&
          country.financial_access_index == null ? (
          <Badge tone="neutral">Financial Access unavailable</Badge>
        ) : metric.key === "epi" && country.epi_score == null ? (
          <Badge tone="neutral">No EPI observation</Badge>
        ) : metric.key === "ndgain" && country.nd_gain == null ? (
          <Badge tone="neutral">No ND-GAIN observation</Badge>
        ) : null}
      </div>

      <dl className="grid grid-cols-2 gap-1.5">
        <Stat label="EPI 2026" value={fmt(country.epi_score, 1)} />
        <Stat
          label="ND-GAIN overall"
          value={fmt(country.nd_gain, 1)}
          hint={
            country.ndgain_year
              ? `observed ${country.ndgain_year}`
              : "no observation"
          }
        />
        <Stat
          label="Vulnerability"
          value={fmt(country.vulnerability, 1)}
          hint="higher means more vulnerability"
        />
        <Stat
          label="Readiness"
          value={fmt(country.readiness, 1)}
          hint={
            country.ndgain_year
              ? `ND-GAIN ${country.ndgain_year}`
              : "no observation"
          }
        />
        <Stat
          label="Branches /100k"
          value={fmt(country.branches_per_100k_adults, 1)}
          hint={
            country.branches_per_100k_adults != null
              ? `FAS ${country.branches_per_100k_adults_year ?? country.fas_year}`
              : "not reported by the source"
          }
        />
        <Stat
          label="ATMs /100k"
          value={fmt(country.atms_per_100k_adults, 1)}
          hint={
            country.atms_per_100k_adults != null
              ? `FAS ${country.atms_per_100k_adults_year ?? country.fas_year}`
              : "not reported by the source"
          }
        />
        <Stat
          label="Account ownership"
          value={fmt(country.account_ownership_pct, 1)}
          hint={
            country.findex_year ? `Findex ${country.findex_year}` : "no survey"
          }
        />
        <Stat
          label="Digital-payment use"
          value={fmt(country.digital_payment_pct, 1)}
          hint={
            country.digital_payment_pct != null
              ? `Findex ${country.findex_year}; supplementary`
              : country.findex_year
                ? `No usable observation in Findex ${country.findex_year}`
                : "No Findex observation"
          }
        />
        <Stat
          label="Depositors"
          value={fmt(country.depositors_households, 1)}
          hint="per 1k adults"
        />
        <Stat
          label="SII index"
          value={fmt(country.sii_index, 1)}
          hint={
            country.sii_coverage != null
              ? `${country.sii_coverage}/6 components observed`
              : "coverage unavailable"
          }
        />
        <Stat
          label="Financial Access"
          value={fmt(country.financial_access_index, 1)}
          hint={`${country.financial_access_coverage ?? 0}/3 components`}
        />
        <Stat
          label="Sustainability"
          value={fmt(country.sustainability_index, 1)}
          hint={`${country.sustainability_coverage ?? 0}/3 components`}
        />
        <Stat
          label="SII tier · rank range"
          value={
            country.sii_tier ??
            (country.sii_index == null ? "SII unavailable" : "—")
          }
          hint={
            country.sii_rank
              ? `#${country.sii_rank} · sensitivity #${country.sii_rank_min}–#${country.sii_rank_max}`
              : country.sii_missing_components?.length
                ? `Composite missing: ${country.sii_missing_components.join(", ")}`
                : "indicative, not an official ranking"
          }
        />
      </dl>

      <p className="text-2xs leading-relaxed text-subtle">
        EPI is a 2026 snapshot; ND-GAIN, IMF FAS and Global Findex retain
        country survey years. Percentile scores require complete observed
        components; no values are imputed. The SII index is indicative, not an
        official ranking.
      </p>

      <Link
        href={`/countries?country=${marker.iso3}`}
        className="mt-auto inline-flex min-h-11 items-center justify-center gap-1.5 rounded-md border border-line bg-surface px-3 text-xs font-medium text-fg transition-colors hover:border-line-strong hover:bg-raised focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
      >
        Open full country view
        <ArrowUpRight className="size-3.5" aria-hidden />
      </Link>
    </motion.div>
  );
}
