/** Format a possibly-missing metric for display. */
export function fmt(
  n: number | null | undefined,
  digits = 2,
  fallback = "—",
): string {
  if (n == null || Number.isNaN(Number(n))) return fallback;
  return Number(n).toLocaleString(undefined, { maximumFractionDigits: digits });
}

/** Fixed-decimal format for model metrics. */
export function fixed(n: number | null | undefined, digits = 3): string {
  if (n == null) return "—";
  return Number(n).toFixed(digits);
}

/** Percentage from a 0–1 probability. */
export function pct(p: number | null | undefined, digits = 1): string {
  if (p == null) return "—";
  return `${(p * 100).toFixed(digits)}%`;
}

/** Escape a value for CSV output. */
export function csvCell(value: string | number | null | undefined): string {
  const text = value == null ? "" : String(value);
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

/** Trigger a client-side file download from text content. */
export function downloadBlob(
  content: string,
  filename: string,
  type = "text/plain;charset=utf-8",
) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.rel = "noopener";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
