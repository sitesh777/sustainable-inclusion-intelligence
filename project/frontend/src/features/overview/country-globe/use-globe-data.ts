"use client";

import { useMemo } from "react";
import type { Country } from "@/lib/api";
import centroids from "@/lib/geo/country-centroids.json";
import {
  flagEmoji,
  formatMetric,
  GLOBE,
  METRIC_BY_KEY,
  type MetricKey,
  rampColour,
  rgbString,
} from "./config";

type Centroid = { lat: number; lng: number; iso2: string; name: string };

const CENTROIDS = centroids as Record<string, Centroid>;

export type GlobeMarker = {
  iso3: string;
  name: string;
  iso2: string;
  lat: number;
  lng: number;
  value: number | null;
  normalized: number | null;
  colour: string;
  radius: number;
  /** Pre-built tooltip HTML (globe.gl renders `pointLabel` inside its tooltip). */
  label: string;
  ringRgb: string;
  ringPeriod: number;
  rank: number | null;
  rankMin: number | null;
  rankMax: number | null;
  tier: string | null;
  country: Country;
};

export type GlobeArc = {
  startLat: number;
  startLng: number;
  endLat: number;
  endLng: number;
  colour: string[];
  label: string;
};

export type GlobeDomain = {
  min: number;
  max: number;
  count: number;
};

export type GlobeData = {
  markers: GlobeMarker[];
  /** Countries present in the data but absent from the bundled centroids. */
  unlocated: { iso3: string; name: string }[];
  domain: GlobeDomain;
  /** Descending by the active metric; countries without a value trail. */
  ranked: GlobeMarker[];
  selected: GlobeMarker | null;
  arcs: GlobeArc[];
};

function tooltipHtml(marker: Omit<GlobeMarker, "label">, metricKey: MetricKey) {
  const metric = METRIC_BY_KEY[metricKey];
  const value = formatMetric(marker.value, metric);
  const missing = marker.country.sii_missing_components ?? [];
  return [
    '<div style="display:flex;align-items:center;gap:10px;padding:8px 11px;border-radius:10px;',
    "background:rgba(9,22,20,0.94);border:1px solid rgba(148,197,184,0.28);",
    'box-shadow:0 8px 24px rgba(0,0,0,0.32);color:#eef6f3;font:500 12px/1.35 system-ui,sans-serif;">',
    `<span style="font-size:18px;line-height:1">${flagEmoji(marker.iso2)}</span>`,
    "<span>",
    `<span style="display:block;font-weight:600;font-size:12.5px">${marker.name}</span>`,
    `<span style="display:block;opacity:.78;font-size:11px">${metric.shortLabel} · `,
    `<strong style="color:#eef6f3;font-weight:600">${value}</strong>`,
    marker.value != null && metric.unit ? ` ${metric.unit}` : "",
    "</span>",
    marker.value == null
      ? `<span style="display:block;opacity:.78;font-size:10.5px">${
          metricKey === "index"
            ? `SII composite unavailable: missing ${missing.join(", ") || "components"}`
            : metricKey === "financial_access"
              ? "Financial Access unavailable"
              : `No ${metric.shortLabel} observation`
        }</span>`
      : marker.rank
        ? `<span style="display:block;opacity:.6;font-size:10.5px">${marker.tier ?? "indicative"} · rank #${marker.rank} (${marker.rankMin ?? marker.rank}–${marker.rankMax ?? marker.rank})</span>`
        : "",
    "</span></div>",
  ].join("");
}

/**
 * Maps the real `/api/v1/countries` rows onto globe markers for the active
 * metric. Every value comes from the API — nothing is derived or invented.
 */
export function useGlobeData({
  countries,
  metric,
  selectedIso,
}: {
  countries: Country[] | undefined;
  metric: MetricKey;
  selectedIso: string | null;
}): GlobeData {
  return useMemo(() => {
    const config = METRIC_BY_KEY[metric];
    const rows = countries ?? [];

    const raw = rows.map((country) => {
      const centroid = CENTROIDS[country.iso3];
      const value = country[config.field];
      return {
        country,
        centroid,
        value:
          typeof value === "number" && Number.isFinite(value) ? value : null,
      };
    });

    const values = raw
      .map((row) => row.value)
      .filter((value): value is number => value != null)
      .sort((a, b) => a - b);

    const min = values.length ? values[0] : 0;
    const max = values.length ? values[values.length - 1] : 1;
    const span = max - min || 1;
    const domain: GlobeDomain = { min, max, count: values.length };

    const rankedValues = [...raw]
      .sort((a, b) => {
        if (a.value == null && b.value == null) return 0;
        if (a.value == null) return 1;
        if (b.value == null) return -1;
        return b.value - a.value;
      })
      .filter((row) => row.value != null);

    const unlocated: GlobeData["unlocated"] = [];
    const markers: GlobeMarker[] = [];

    raw.forEach(({ country, centroid, value }) => {
      const name = country.country_name || centroid?.name || country.iso3;
      if (!centroid) {
        unlocated.push({ iso3: country.iso3, name });
        return;
      }
      const normalized = value == null ? null : (value - min) / span;
      const t = normalized ?? 0.45;
      const base: Omit<GlobeMarker, "label" | "radius"> = {
        iso3: country.iso3,
        name,
        iso2: centroid.iso2,
        lat: centroid.lat,
        lng: centroid.lng,
        value,
        normalized,
        colour: value == null ? "#8b9490" : rampColour(t),
        ringRgb: rgbString(value == null ? "#8b9490" : rampColour(t)),
        ringPeriod:
          GLOBE.ringBasePeriodMs +
          (markers.length % 9) * GLOBE.ringPeriodStepMs,
        rank:
          metric === "index"
            ? country.sii_rank
            : metric === "financial_access"
              ? country.financial_access_rank
              : null,
        rankMin:
          metric === "index"
            ? country.sii_rank_min
            : metric === "financial_access"
              ? country.financial_access_rank_min
              : null,
        rankMax:
          metric === "index"
            ? country.sii_rank_max
            : metric === "financial_access"
              ? country.financial_access_rank_max
              : null,
        tier:
          metric === "index"
            ? country.sii_tier
            : metric === "financial_access"
              ? country.financial_access_tier
              : null,
        country,
      };
      const isSelected = country.iso3 === selectedIso;
      const radius =
        value == null
          ? GLOBE.minPointRadius
          : GLOBE.minPointRadius +
            (GLOBE.maxPointRadius - GLOBE.minPointRadius) *
              (normalized ?? 0.5) +
            (isSelected ? GLOBE.selectedPointRadiusBoost : 0);
      const marker: GlobeMarker = {
        ...base,
        radius,
        label: tooltipHtml({ ...base, radius }, metric),
      };
      markers.push(marker);
    });

    const byIso = new Map(markers.map((marker) => [marker.iso3, marker]));
    const selected = selectedIso ? (byIso.get(selectedIso) ?? null) : null;

    /* Arcs: selected country → its closest peers on the active metric, or the
       leader → runners-up when nothing is selected. */
    const origin =
      selected ?? markers.find((marker) => marker.rank === 1) ?? null;
    const targets = rankedValues
      .map((row) => byIso.get(row.country.iso3))
      .filter((marker): marker is GlobeMarker => Boolean(marker))
      .filter((marker) => marker.iso3 !== origin?.iso3)
      .slice(0, GLOBE.arcCount);

    const arcs: GlobeArc[] =
      origin && targets.length
        ? targets.map((target) => ({
            startLat: origin.lat,
            startLng: origin.lng,
            endLat: target.lat,
            endLng: target.lng,
            colour: [
              `rgba(${origin.ringRgb},0.85)`,
              `rgba(${target.ringRgb},0.25)`,
            ],
            label: `${origin.name} → ${target.name}`,
          }))
        : [];

    return {
      markers,
      unlocated,
      domain,
      ranked: markers
        .filter((marker) => marker.value != null)
        .sort((a, b) => (b.value ?? 0) - (a.value ?? 0)),
      selected,
      arcs,
    };
  }, [countries, metric, selectedIso]);
}
