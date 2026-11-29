"use client";

import { useState } from "react";
import { Badge, Card, CardBody, CardHeader } from "@/components/ui/card";
import { Segmented } from "@/components/ui/tabs";
import type { ExplanationsResponse } from "@/lib/api";
import { cn } from "@/lib/cn";

/**
 * Exact additive drivers for each target. The API returns
 * `baseline logit + every contribution = predicted logit`; this panel renders
 * those numbers and the generated template sentences verbatim.
 */
export function DriversPanel({
  data,
  className,
}: {
  data: ExplanationsResponse;
  className?: string;
}) {
  const entries = Object.entries(data.explanations);
  const [target, setTarget] = useState(entries[0]?.[0] ?? "");
  const explanation = data.explanations[target];

  if (!explanation) return null;
  const scale = Math.max(
    ...explanation.drivers.map((driver) => Math.abs(driver.contribution)),
    0.001,
  );

  return (
    <Card className={className}>
      <CardHeader
        eyebrow="Driver explanations"
        title="Patterns associated with this profile"
        description={`Exact additive contributions for ${explanation.label.toLowerCase()}, relative to the survey-weighted training average.`}
        action={<Badge tone="neutral">6 drivers</Badge>}
      />
      <CardBody className="grid gap-4">
        <p className="rounded-md border border-line bg-sunken/50 px-3 py-2.5 text-2xs leading-relaxed text-muted">
          Drivers describe patterns in survey data. They are not causal and not
          decision rules. This tool must not be used to make credit or
          eligibility decisions about individuals.
        </p>
        <Segmented
          label="Explanation target"
          value={target}
          onChange={setTarget}
          items={entries.map(([key, item]) => ({
            value: key,
            label: item.label,
          }))}
        />

        <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 text-2xs text-subtle">
          <span>
            Predicted {(explanation.probability * 100).toFixed(1)}% · baseline{" "}
            {(explanation.baseline_probability * 100).toFixed(1)}%
          </span>
          <span className="tabular">
            Reconciliation Δ{" "}
            {Math.abs(explanation.reconciliation.difference).toExponential(1)}
          </span>
        </div>

        <ul className="grid gap-3">
          {explanation.drivers.map((driver) => {
            const width = Math.min(
              50,
              (Math.abs(driver.contribution) / scale) * 50,
            );
            const positive = driver.contribution > 0;
            return (
              <li key={driver.key} className="grid gap-1">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-xs text-muted">{driver.label}</span>
                  <span
                    className={cn(
                      "tabular text-xs font-semibold",
                      positive ? "text-brand" : "text-warning",
                    )}
                  >
                    {positive ? "+" : ""}
                    {driver.contribution.toFixed(2)} log-odds
                  </span>
                </div>
                <div
                  role="img"
                  aria-label={driver.sentence}
                  className="relative h-1.5 rounded-full bg-sunken"
                >
                  <span
                    className="absolute inset-y-0 left-1/2 w-px bg-line-strong"
                    aria-hidden="true"
                  />
                  <span
                    className={cn(
                      "absolute inset-y-0 rounded-full",
                      positive ? "left-1/2 bg-brand" : "right-1/2 bg-warning",
                    )}
                    style={{ width: `${width}%` }}
                    aria-hidden="true"
                  />
                </div>
                <p className="text-2xs leading-relaxed text-subtle">
                  {driver.sentence}
                </p>
              </li>
            );
          })}
        </ul>

        <p className="text-2xs leading-relaxed text-subtle">
          {data.note} Contributions are relative to the mean profile of{" "}
          {explanation.reference.countries} recorded training countries (
          {explanation.reference.rows.toLocaleString()} observations). Positive
          values raise the predicted log-odds; the six drivers sum exactly to
          the model&apos;s logit.
        </p>
      </CardBody>
    </Card>
  );
}
