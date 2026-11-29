/**
 * Stable placeholder keys for skeleton lists.
 * Keeps generated markup deterministic without keying by array index.
 */
const PLACEHOLDER_KEYS = [
  "ph-1",
  "ph-2",
  "ph-3",
  "ph-4",
  "ph-5",
  "ph-6",
  "ph-7",
  "ph-8",
  "ph-9",
  "ph-10",
  "ph-11",
  "ph-12",
  "ph-13",
  "ph-14",
  "ph-15",
  "ph-16",
] as const;

export function placeholderKeys(count: number): string[] {
  return PLACEHOLDER_KEYS.slice(0, Math.max(0, count));
}
