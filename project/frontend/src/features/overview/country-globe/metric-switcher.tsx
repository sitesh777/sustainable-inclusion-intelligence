"use client";

import { Segmented } from "@/components/ui/tabs";
import { METRICS, type MetricKey } from "./config";

/** Segmented EPI / ND-GAIN / financial-access switch for the globe. */
export function MetricSwitcher({
  value,
  onChange,
  className,
}: {
  value: MetricKey;
  onChange: (value: MetricKey) => void;
  className?: string;
}) {
  return (
    <Segmented
      label="Globe metric"
      value={value}
      onChange={onChange}
      className={className}
      items={METRICS.map((metric) => ({
        value: metric.key,
        label: metric.shortLabel,
      }))}
    />
  );
}
