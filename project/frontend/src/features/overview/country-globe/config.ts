import type { Country } from "@/lib/api";

/* ==========================================================================
   Country landscape — globe configuration
   Single place to tune colours, motion, sizing and the active metrics.
   ========================================================================== */

export type MetricKey = "epi" | "ndgain" | "financial_access" | "index";

export type MetricConfig = {
  key: MetricKey;
  /** Segmented-control label. */
  shortLabel: string;
  /** Full label used in headings, tooltips and the legend. */
  label: string;
  /** Field on `Country` the marker reads. */
  field: keyof Country;
  unit: string;
  digits: number;
  /** What the number means + where it comes from. */
  description: string;
};

export const METRICS: readonly MetricConfig[] = [
  {
    key: "epi",
    shortLabel: "EPI",
    label: "Environmental Performance Index",
    field: "epi_score",
    unit: "EPI score",
    digits: 1,
    description:
      "Yale EPI 2026 score, 0–100. A 2026 snapshot — higher is better.",
  },
  {
    key: "ndgain",
    shortLabel: "ND-GAIN",
    label: "ND-GAIN readiness",
    field: "nd_gain",
    unit: "readiness index",
    digits: 1,
    description:
      "Notre Dame GAIN readiness, 0–100. Each country keeps its own observation year.",
  },
  {
    key: "financial_access",
    shortLabel: "Financial Access",
    label: "Financial Access sub-index",
    field: "financial_access_index",
    unit: "percentile sub-index (0–100)",
    digits: 1,
    description:
      "Percentile composite of branch and ATM access plus survey-weighted account ownership. Digital-payment use is reported separately because it is not available in every economy.",
  },
  {
    key: "index",
    shortLabel: "SII index",
    label: "Sustainable Inclusion Index",
    field: "sii_index",
    unit: "percentile composite (0–100)",
    digits: 1,
    description:
      "Configurable combination of Financial Access and Sustainability sub-indices. Indicative, not an official ranking.",
  },
] as const;

export const METRIC_BY_KEY: Record<MetricKey, MetricConfig> =
  Object.fromEntries(METRICS.map((metric) => [metric.key, metric])) as Record<
    MetricKey,
    MetricConfig
  >;

export const GLOBE = {
  /* motion ------------------------------------------------------------- */
  rotationSpeed: 0.32,
  idleResumeMs: 3000,
  flyDurationMs: 1200,
  resetDurationMs: 900,
  cloudRotationSpeed: 0.012, // radians / second on top of the camera orbit

  /* camera ------------------------------------------------------------- */
  defaultPov: { lat: 36.5, lng: 127.9, altitude: 2.35 },
  flyAltitude: 2.25,
  minDistance: 155,
  maxDistance: 480,

  /* markers ------------------------------------------------------------ */
  pointAltitude: 0.024,
  selectedPointAltitude: 0.055,
  minPointRadius: 1.4,
  maxPointRadius: 3,
  selectedPointRadiusBoost: 0.8,

  /* pulse -------------------------------------------------------------- */
  ringMaxRadius: 4.8,
  selectedRingMaxRadius: 7.2,
  ringAltitude: 0.04,
  ringPropagationSpeed: 2.1,
  ringBasePeriodMs: 2300,
  ringPeriodStepMs: 170,
  ringResolution: 48,

  /* arcs --------------------------------------------------------------- */
  arcCount: 7,
  arcDashAnimateMs: 2600,
  arcAltitudeAutoScale: 0.32,
  arcStroke: 0.42,
  arcDashLength: 0.45,
  arcDashGap: 0.22,

  /* rendering ---------------------------------------------------------- */
  maxPixelRatio: 2,
  textureBreakpointPx: 768,
  cloudOpacity: 0.34,
} as const;

/** Low -> high ramp matching the reference palette (violet -> near-white -> orange). */
export const COLOUR_STOPS = ["#7c83ff", "#eceeff", "#ff8a24"] as const;

export const GLOBE_COLOURS = {
  atmosphere: { light: "#6d78ff", dark: "#718bff" },
  arc: { light: "#ff9b55", dark: "#d9a2ff" },
  label: { light: "#4b3f80", dark: "#eee7ff" },
  selectedRing: { light: "#ff9c56", dark: "#ffbd78" },
} as const;

/* Helpers ---------------------------------------------------------------- */

export function hexToRgb(hex: string): [number, number, number] {
  const value = hex.replace("#", "");
  return [
    Number.parseInt(value.slice(0, 2), 16),
    Number.parseInt(value.slice(2, 4), 16),
    Number.parseInt(value.slice(4, 6), 16),
  ];
}

export function rgbString(hex: string): string {
  return hexToRgb(hex).join(",");
}

function mix(a: string, b: string, t: number): string {
  const [ar, ag, ab] = hexToRgb(a);
  const [br, bg, bb] = hexToRgb(b);
  const to = (x: number, y: number) =>
    Math.round(x + (y - x) * t)
      .toString(16)
      .padStart(2, "0");
  return `#${to(ar, br)}${to(ag, bg)}${to(ab, bb)}`;
}

/** Sample the shared ramp at `t` ∈ [0, 1]. */
export function rampColour(t: number): string {
  const clamped = Math.min(1, Math.max(0, t));
  const span = COLOUR_STOPS.length - 1;
  const index = Math.min(span - 1, Math.floor(clamped * span));
  const local = clamped * span - index;
  return mix(COLOUR_STOPS[index], COLOUR_STOPS[index + 1], local);
}

export function formatMetric(
  value: number | null | undefined,
  metric: MetricConfig,
): string {
  if (value == null || Number.isNaN(value)) return "—";
  return value.toLocaleString(undefined, {
    minimumFractionDigits: metric.digits,
    maximumFractionDigits: metric.digits,
  });
}

/** ISO-3166 alpha-2 → flag emoji. */
export function flagEmoji(iso2: string | undefined | null): string {
  if (iso2?.length !== 2) return "🌐";
  return iso2
    .toUpperCase()
    .replace(/[^A-Z]/g, "")
    .split("")
    .map((char) => String.fromCodePoint(127397 + char.charCodeAt(0)))
    .join("");
}
