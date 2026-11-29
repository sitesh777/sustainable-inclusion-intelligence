"use client";

import { useQuery } from "@tanstack/react-query";
import { Download, ShieldCheck } from "lucide-react";
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { ErrorState, Notice } from "@/components/feedback/states";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardBody, CardHeader } from "@/components/ui/card";
import { Segmented } from "@/components/ui/tabs";
import { api, downloadReport } from "@/lib/api";
import { placeholderKeys } from "@/lib/keys";

type Comparison = {
  target: string;
  name: string;
  cv_pr_auc_mean: number;
  cv_pr_auc_sd: number;
  heldout_pr_auc: number;
  heldout_brier: number;
  threshold: number;
  threshold_selection: string;
  selection_decision: string;
  selection_reason: string;
  positive: number;
  observations: number;
  prevalence: number;
  difficulty_statement?: string;
};

type Subgroup = {
  target: string;
  dimension: string;
  group: string | number;
  n: number;
  countries: number;
  weighted_prevalence: number;
  prevalence_ci_low: number;
  prevalence_ci_high: number;
  fpr: number;
  fpr_ci_low: number;
  fpr_ci_high: number;
  fnr: number;
  fnr_ci_low: number;
  fnr_ci_high: number;
};

type Importance = {
  target: string;
  feature: string;
  coefficient: number;
  absolute_coefficient: number;
};

type ErrorRateGap = {
  target: string;
  dimension: string;
  fpr_gap: number;
  fpr_min_group: string;
  fpr_max_group: string;
  fnr_gap: number;
  fnr_min_group: string;
  fnr_max_group: string;
};

type PRPoint = {
  target: string;
  threshold: number;
  precision: number;
  recall: number;
  selected_oof_threshold: number;
};

type Insights = {
  comparison: Comparison[];
  importance: Importance[];
  subgroups: Subgroup[];
  error_rate_gaps: ErrorRateGap[];
  pr_curves: Record<string, PRPoint[]>;
  notes: Record<string, string>;
};

const DIMENSION_LABELS: Record<string, string> = {
  sex_code: "Sex",
  income_quintile: "Income quintile",
  education_code: "Education",
  residence_code: "Residence",
  age_band: "Age band",
  sex_by_income: "Sex × income",
};

function pct(value: number) {
  return `${(value * 100).toFixed(1)}%`;
}

function interval(low: number, high: number) {
  return `${pct(low)}–${pct(high)}`;
}

function PRCurve({ target, points }: { target: string; points: PRPoint[] }) {
  const width = 240;
  const height = 145;
  const padding = 18;
  const x = (recall: number) => padding + recall * (width - 2 * padding);
  const y = (precision: number) =>
    height - padding - precision * (height - 2 * padding);
  const ordered = [...points].sort((a, b) => a.recall - b.recall);
  const line = ordered
    .map((point) => `${x(point.recall)},${y(point.precision)}`)
    .join(" ");
  const selected = points.reduce<PRPoint | null>((nearest, point) => {
    if (!nearest) return point;
    return Math.abs(point.threshold - point.selected_oof_threshold) <
      Math.abs(nearest.threshold - nearest.selected_oof_threshold)
      ? point
      : nearest;
  }, null);

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="w-full"
      role="img"
      aria-label={`Survey-weighted country-disjoint holdout precision-recall curve for ${target.replaceAll("_", " ")}`}
    >
      {[0, 0.5, 1].map((tick) => (
        <g key={tick}>
          <line
            x1={x(tick)}
            x2={x(tick)}
            y1={padding}
            y2={height - padding}
            stroke="var(--grid)"
            strokeDasharray="3 4"
          />
          <line
            x1={padding}
            x2={width - padding}
            y1={y(tick)}
            y2={y(tick)}
            stroke="var(--grid)"
            strokeDasharray="3 4"
          />
        </g>
      ))}
      <polyline
        points={line}
        fill="none"
        stroke="var(--brand)"
        strokeWidth="2"
      />
      {selected && (
        <circle
          cx={x(selected.recall)}
          cy={y(selected.precision)}
          r="4"
          fill="var(--accent)"
          stroke="var(--surface)"
          strokeWidth="1.5"
        />
      )}
      <text
        x={width / 2}
        y={height - 2}
        textAnchor="middle"
        className="fill-[var(--muted)] text-[9px]"
      >
        Recall
      </text>
      <text
        x="8"
        y={height / 2}
        textAnchor="middle"
        transform={`rotate(-90 8 ${height / 2})`}
        className="fill-[var(--muted)] text-[9px]"
      >
        Precision
      </text>
    </svg>
  );
}

export function ModelsView() {
  const [target, setTarget] = useState("has_account");
  const [dimension, setDimension] = useState("sex_code");
  const models = useQuery({
    queryKey: ["models"],
    queryFn: () =>
      api<{ models: { target: string; name: string }[] }>("/api/v1/models"),
  });
  const insights = useQuery({
    queryKey: ["model-insights"],
    queryFn: () => api<Insights>("/api/v1/models/insights"),
  });
  const comparison = insights.data?.comparison ?? [];
  const targetOptions = comparison.map(({ target: key, name }) => ({
    value: key,
    label: name,
  }));
  const dimensions = useMemo(
    () => [
      ...new Set(
        (insights.data?.subgroups ?? []).map((item) => item.dimension),
      ),
    ],
    [insights.data?.subgroups],
  );
  const activeSubgroups = (insights.data?.subgroups ?? []).filter(
    (item) => item.target === target && item.dimension === dimension,
  );
  const activeGaps = (insights.data?.error_rate_gaps ?? []).find(
    (item) => item.target === target && item.dimension === dimension,
  );
  const activeImportance = (insights.data?.importance ?? [])
    .filter((item) => item.target === target)
    .sort((a, b) => b.absolute_coefficient - a.absolute_coefficient);

  return (
    <>
      <PageHeader
        eyebrow="Model governance"
        title="Four exploratory baselines"
        description="Country-grouped cross-validation, a country-disjoint holdout, selected development thresholds and subgroup evidence, all read from generated evaluation assets."
        actions={
          <Button
            variant="secondary"
            onClick={() => {
              downloadReport("models");
              toast.success("Metrics CSV started");
            }}
            icon={<Download className="size-4" />}
          >
            Metrics CSV
          </Button>
        }
      />

      {(models.error || insights.error) && (
        <ErrorState
          className="mb-3"
          title="Model evidence unavailable"
          description={
            (insights.error ?? models.error)?.message ??
            "Generated model assets are unavailable."
          }
          onRetry={() => {
            void models.refetch();
            void insights.refetch();
          }}
        />
      )}

      <Card>
        <CardHeader
          eyebrow="Generated model comparison"
          title="Validation and promotion decisions"
          description="PR-AUC is reported as CV mean ± standard deviation; holdout metrics use the recorded country-disjoint test set."
          action={<Badge tone="warning">Indicative</Badge>}
        />
        <CardBody>
          {insights.isLoading ? (
            <div className="grid gap-3">
              {placeholderKeys(4).map((key) => (
                <div
                  key={key}
                  className="h-10 animate-pulse rounded bg-sunken"
                />
              ))}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-line text-2xs text-subtle">
                    <th className="p-2">Target</th>
                    <th className="p-2">CV PR-AUC mean ± SD</th>
                    <th className="p-2">Holdout PR-AUC</th>
                    <th className="p-2">Holdout Brier</th>
                    <th className="p-2">Chosen threshold</th>
                    <th className="p-2">Decision / rationale</th>
                  </tr>
                </thead>
                <tbody>
                  {comparison.map((item) => (
                    <tr
                      key={item.target}
                      className="border-b border-line/70 align-top last:border-0"
                    >
                      <th scope="row" className="p-2 font-medium text-fg">
                        {item.name}
                      </th>
                      <td className="tabular p-2 text-fg">
                        {item.cv_pr_auc_mean.toFixed(4)} ±{" "}
                        {item.cv_pr_auc_sd.toFixed(4)}
                      </td>
                      <td className="tabular p-2 text-fg">
                        {item.heldout_pr_auc.toFixed(4)}
                      </td>
                      <td className="tabular p-2 text-fg">
                        {item.heldout_brier.toFixed(4)}
                      </td>
                      <td className="tabular p-2 text-fg">
                        {item.threshold.toFixed(4)}
                        <span className="mt-1 block max-w-36 text-2xs leading-relaxed text-subtle">
                          {item.threshold_selection}
                        </span>
                      </td>
                      <td className="p-2 text-fg">
                        <Badge tone="neutral">{item.selection_decision}</Badge>
                        <span className="mt-1 block max-w-64 text-2xs leading-relaxed text-muted">
                          {item.selection_reason}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardBody>
      </Card>

      {comparison.find((item) => item.target === "formal_borrowing")
        ?.difficulty_statement && (
        <Notice className="mt-3">
          <strong>
            Formal borrowing difficulty, from the evaluation assets:
          </strong>{" "}
          {
            comparison.find((item) => item.target === "formal_borrowing")
              ?.difficulty_statement
          }
        </Notice>
      )}

      <Card className="mt-3">
        <CardHeader
          eyebrow="Operating point and precision-recall evidence"
          title="Threshold / PR view"
          description="Survey-weighted precision-recall points from the recorded country-disjoint holdout; the highlighted point is nearest the out-of-fold selected threshold."
        />
        <CardBody className="grid gap-3 sm:grid-cols-2">
          {comparison.map((item) => (
            <div
              key={item.target}
              className="rounded-md border border-line bg-sunken/30 p-3"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-fg">{item.name}</span>
                <Badge tone="neutral">
                  threshold {item.threshold.toFixed(3)}
                </Badge>
              </div>
              <PRCurve
                target={item.target}
                points={insights.data?.pr_curves[item.target] ?? []}
              />
              <p className="mt-1 text-2xs text-subtle">
                Held-out PR-AUC {item.heldout_pr_auc.toFixed(4)} · Brier{" "}
                {item.heldout_brier.toFixed(4)}
              </p>
            </div>
          ))}
        </CardBody>
      </Card>

      <Card className="mt-3">
        <CardHeader
          eyebrow="Global model importance"
          title="Largest absolute logistic coefficients"
          description="Generated coefficient magnitudes from the deployed baseline; coefficient sign is descriptive and is not causal."
        />
        <CardBody className="grid gap-3">
          <Segmented
            label="Importance target"
            value={target}
            onChange={setTarget}
            items={targetOptions}
          />
          <div className="grid gap-2">
            {activeImportance.slice(0, 8).map((item) => (
              <div
                key={`${item.target}-${item.feature}`}
                className="grid gap-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="min-w-0 truncate text-2xs text-muted">
                    {item.feature}
                  </span>
                  <span className="tabular shrink-0 text-2xs text-fg">
                    {item.coefficient > 0 ? "+" : ""}
                    {item.coefficient.toFixed(3)}
                  </span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-sunken">
                  <div
                    className="h-full rounded-full bg-brand"
                    style={{
                      width: `${Math.min(100, (item.absolute_coefficient / (activeImportance[0]?.absolute_coefficient || 1)) * 100)}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </CardBody>
      </Card>

      <Card className="mt-3">
        <CardHeader
          eyebrow="Inclusion gaps"
          title="Descriptive subgroup patterns"
          description="Subgroup prevalence and error-rate estimates include confidence intervals from the generated production-validation asset."
          action={<Badge tone="neutral">Not a fairness determination</Badge>}
        />
        <CardBody className="grid gap-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Segmented
              label="Subgroup target"
              value={target}
              onChange={setTarget}
              items={targetOptions}
            />
            <label className="grid gap-1 text-2xs text-subtle">
              Subgroup dimension
              <select
                className="min-h-10 rounded-md border border-line bg-surface px-2.5 text-xs text-fg"
                value={dimension}
                onChange={(event) => setDimension(event.target.value)}
              >
                {dimensions.map((key) => (
                  <option key={key} value={key}>
                    {DIMENSION_LABELS[key] ?? key}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] border-collapse text-left text-2xs">
              <thead>
                <tr className="border-b border-line text-subtle">
                  <th className="p-2">Group</th>
                  <th className="p-2">N / countries</th>
                  <th className="p-2">Weighted prevalence · 95% CI</th>
                  <th className="p-2">FPR · 95% CI</th>
                  <th className="p-2">FNR · 95% CI</th>
                </tr>
              </thead>
              <tbody>
                {activeSubgroups.map((item) => (
                  <tr
                    key={`${item.dimension}-${item.group}`}
                    className="border-b border-line/70 last:border-0"
                  >
                    <th scope="row" className="p-2 font-medium text-fg">
                      {String(item.group)}
                    </th>
                    <td className="tabular p-2 text-muted">
                      {item.n.toLocaleString()} / {item.countries}
                    </td>
                    <td className="tabular p-2 text-muted">
                      {pct(item.weighted_prevalence)} ·{" "}
                      {interval(
                        item.prevalence_ci_low,
                        item.prevalence_ci_high,
                      )}
                    </td>
                    <td className="tabular p-2 text-muted">
                      {pct(item.fpr)} ·{" "}
                      {interval(item.fpr_ci_low, item.fpr_ci_high)}
                    </td>
                    <td className="tabular p-2 text-muted">
                      {pct(item.fnr)} ·{" "}
                      {interval(item.fnr_ci_low, item.fnr_ci_high)}
                    </td>
                  </tr>
                ))}
                {activeSubgroups.length === 0 && (
                  <tr>
                    <td className="p-3 text-muted" colSpan={5}>
                      No generated subgroup rows for this selection.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <div className="rounded-md border border-line bg-sunken/30 p-3">
            <h3 className="text-xs font-semibold text-fg">
              Error-rate gaps by group
            </h3>
            <p className="mt-1 text-2xs leading-relaxed text-subtle">
              Descriptive, not a fairness determination. Gap = maximum minus
              minimum group error rate in this generated table.
            </p>
            {activeGaps && (
              <p className="mt-2 text-2xs leading-relaxed text-muted">
                FPR gap {pct(activeGaps.fpr_gap)} ({activeGaps.fpr_min_group}–
                {activeGaps.fpr_max_group}); FNR gap {pct(activeGaps.fnr_gap)} (
                {activeGaps.fnr_min_group}–{activeGaps.fnr_max_group}).
              </p>
            )}
          </div>
        </CardBody>
      </Card>

      <Card className="mt-3">
        <CardHeader
          eyebrow="Model card · shared details"
          title="Training and use boundaries"
          action={
            <span className="grid size-9 place-items-center rounded-md border border-line bg-sunken text-muted">
              <ShieldCheck className="size-4" />
            </span>
          }
        />
        <CardBody className="grid gap-3">
          <ul className="grid gap-2.5 text-xs leading-relaxed text-muted">
            <li>
              Training source: Global Findex 2025 release; 2024 fieldwork.
              Predictors: age, sex category, education, income quintile,
              employment, and residence.
            </li>
            <li>
              Five-fold country-grouped cross-validation; a separate
              country-disjoint holdout. Survey weights are used in training and
              evaluation.
            </li>
            <li>
              Threshold selection uses out-of-fold development predictions;
              holdout data are never used to choose the threshold. Calibration
              was evaluated but not adopted.
            </li>
            <li>
              Formal borrowing is a difficult and low-prevalence target;
              reported performance does not establish individual decision
              suitability.
            </li>
          </ul>
          <Notice>
            {insights.data?.notes.subgroups ??
              "Subgroup analyses are descriptive, not a fairness determination."}{" "}
            These are not credit-risk or eligibility models.
          </Notice>
        </CardBody>
      </Card>
    </>
  );
}
