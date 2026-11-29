"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Calculator, Info, RotateCcw, Sparkles } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { ScoreRing } from "@/components/charts/score-ring";
import { EmptyState } from "@/components/feedback/states";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import {
  Badge,
  Card,
  CardBody,
  CardHeader,
  Eyebrow,
} from "@/components/ui/card";
import { Input } from "@/components/ui/field";
import { Progress } from "@/components/ui/skeleton";
import { Segmented } from "@/components/ui/tabs";
import { api } from "@/lib/api";
import { EASE } from "@/lib/motion";

type ScoreResult = {
  score: number;
  interpretation: string;
  scenario_only?: boolean;
  limitation?: string;
  [component: string]: number | string | boolean | undefined;
};

export function ScoringView() {
  const [kind, setKind] = useState<"individual" | "business">("individual");
  const [values, setValues] = useState({
    prob: "0.6",
    green: "60",
    efficiency: "70",
  });
  const [result, setResult] = useState<ScoreResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function calculate(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    setResult(null);
    setBusy(true);
    try {
      const probability =
        values.prob.trim() === "" ? Number.NaN : Number(values.prob);
      const green =
        values.green.trim() === "" ? Number.NaN : Number(values.green);
      const efficiency =
        values.efficiency.trim() === ""
          ? Number.NaN
          : Number(values.efficiency);

      if (!Number.isFinite(probability) || probability < 0 || probability > 1) {
        throw new Error("Enter a probability from 0 to 1.");
      }
      if (!Number.isFinite(green) || green < 0 || green > 100) {
        throw new Error("Enter a green context score from 0 to 100.");
      }
      if (
        kind === "business" &&
        (!Number.isFinite(efficiency) || efficiency < 0 || efficiency > 100)
      ) {
        throw new Error("Enter a resource efficiency score from 0 to 100.");
      }

      const path =
        kind === "individual"
          ? "/api/v1/scores/individual"
          : "/api/v1/scores/business";
      const body =
        kind === "individual"
          ? {
              account_access_probability: probability,
              green_context_score: green,
            }
          : {
              credit_access_probability: probability,
              resource_efficiency_score: efficiency,
              green_context_score: green,
            };

      const response = await api<ScoreResult>(path, {
        method: "POST",
        body: JSON.stringify(body),
      });
      setResult(response);
      toast.success("Score calculated");
    } catch (cause) {
      const message =
        cause instanceof Error ? cause.message : "Score calculation failed";
      setError(message);
      toast.error(message);
    } finally {
      setBusy(false);
    }
  }

  const components = result
    ? Object.entries(result).filter(
        ([key, value]) =>
          key.endsWith("component") && typeof value === "number",
      )
    : [];

  return (
    <>
      <PageHeader
        eyebrow="Sustainable Inclusion Score studio"
        title="Make the formula transparent"
        description="Calculate exploratory opportunity-priority scores and inspect the contribution of each input."
        actions={
          result ? (
            <Button
              variant="secondary"
              onClick={() => {
                setResult(null);
                setError("");
              }}
              icon={<RotateCcw className="size-4" />}
            >
              Reset
            </Button>
          ) : undefined
        }
      />

      <div className="grid gap-3 lg:grid-cols-2">
        <Card className="h-fit">
          <CardHeader
            eyebrow="Scenario"
            title="Score inputs"
            description="Business inputs are illustrative and manually supplied."
            action={<Badge tone="neutral">No firm-level data</Badge>}
          />
          <CardBody>
            <Segmented
              label="Score type"
              value={kind}
              onChange={(next) => {
                setKind(next);
                setResult(null);
                setError("");
              }}
              items={[
                { value: "individual", label: "Individual" },
                { value: "business", label: "Business scenario" },
              ]}
              className="mb-4"
            />

            <form onSubmit={calculate} className="grid gap-4">
              <Input
                label={
                  kind === "individual"
                    ? "Account ownership probability"
                    : "Manually supplied credit access probability"
                }
                hint="0 to 1"
                type="number"
                min={0}
                max={1}
                step={0.01}
                value={values.prob}
                onChange={(event) =>
                  setValues({ ...values, prob: event.target.value })
                }
              />
              <AnimatePresence initial={false}>
                {kind === "business" && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: "auto" }}
                    exit={{ opacity: 0, height: 0 }}
                    transition={{ duration: 0.22, ease: EASE }}
                    className="overflow-hidden"
                  >
                    <Input
                      label="Manual resource efficiency scenario"
                      hint="0 to 100"
                      type="number"
                      min={0}
                      max={100}
                      value={values.efficiency}
                      onChange={(event) =>
                        setValues({ ...values, efficiency: event.target.value })
                      }
                    />
                  </motion.div>
                )}
              </AnimatePresence>
              <Input
                label="Green context proxy · EPI 2026"
                hint="0 to 100"
                type="number"
                min={0}
                max={100}
                value={values.green}
                onChange={(event) =>
                  setValues({ ...values, green: event.target.value })
                }
              />

              {error && (
                <p
                  role="alert"
                  className="rounded-md border border-danger/30 bg-danger-soft px-3 py-2 text-xs text-danger"
                >
                  {error}
                </p>
              )}

              <Button
                type="submit"
                loading={busy}
                icon={<Calculator className="size-4" />}
                className="justify-self-start"
              >
                Calculate score
              </Button>
            </form>

            <div className="mt-4 rounded-md border border-line bg-sunken/50 p-3.5">
              <Eyebrow>Formula</Eyebrow>
              <p className="tabular mt-1.5 font-mono text-xs leading-relaxed text-fg">
                {kind === "individual"
                  ? "100 × [0.70 × (1 − Pₐ) + 0.30 × (Gᶜ / 100)]"
                  : "100 × [0.35 × (1 − P꜀) + 0.45 × (R / 100) + 0.20 × (Gᶜ / 100)]"}
              </p>
            </div>

            {kind === "business" && (
              <div className="mt-3 rounded-md border border-line bg-sunken/60 p-3.5">
                <Eyebrow>Sustainability proxy, not a rating</Eyebrow>
                <p className="mt-1.5 text-2xs leading-relaxed text-muted">
                  No ground-truth sustainability label exists. This score is a
                  documented proxy: country EPI and ND-GAIN context plus a
                  user-supplied efficiency input. It is not a measured or
                  audited sustainability rating.
                </p>
              </div>
            )}
          </CardBody>
        </Card>

        <Card className="h-fit overflow-hidden">
          <CardHeader
            eyebrow="Formula breakdown"
            title={result ? "Component contributions" : "Choose a scenario"}
            description={
              result
                ? "Each component is returned by the scoring endpoint."
                : "The calculation runs through the FastAPI scoring endpoint."
            }
            action={
              result ? (
                <Badge tone={result.scenario_only ? "warning" : "brand"}>
                  {result.scenario_only ? "Scenario only" : "Calculated"}
                </Badge>
              ) : undefined
            }
          />
          <CardBody>
            <AnimatePresence mode="wait" initial={false}>
              {result ? (
                <motion.div
                  key="result"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="grid gap-4"
                >
                  <div className="flex flex-col items-center gap-4 sm:flex-row">
                    <ScoreRing value={result.score} size={132} stroke={9}>
                      <div>
                        <p className="tabular text-2xl font-semibold text-fg">
                          {result.score.toFixed(1)}
                        </p>
                        <p className="text-[9px] uppercase tracking-[0.14em] text-subtle">
                          / 100
                        </p>
                      </div>
                    </ScoreRing>
                    <div className="min-w-0 text-center sm:text-left">
                      <p className="text-sm font-medium text-fg">
                        Opportunity priority
                      </p>
                      <p className="mt-1 text-xs leading-relaxed text-muted">
                        {result.interpretation}
                      </p>
                    </div>
                  </div>

                  <div className="grid gap-3">
                    {components.map(([key, value]) => {
                      const numeric = value as number;
                      return (
                        <div key={key} className="grid gap-1.5">
                          <div className="flex items-baseline justify-between gap-3">
                            <span className="text-2xs capitalize text-muted">
                              {key.replaceAll("_", " ")}
                            </span>
                            <span className="tabular text-xs font-semibold text-fg">
                              {numeric.toFixed(1)}
                            </span>
                          </div>
                          <Progress value={numeric} label={key} />
                        </div>
                      );
                    })}
                  </div>

                  {result.limitation && (
                    <p className="text-2xs leading-relaxed text-subtle">
                      {result.limitation}
                    </p>
                  )}
                </motion.div>
              ) : (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                >
                  <EmptyState
                    icon={Sparkles}
                    title="No score calculated yet"
                    description="Supply a probability and a green-context proxy, then calculate to see the weighted breakdown."
                  />
                </motion.div>
              )}
            </AnimatePresence>

            <div className="mt-4 flex items-start gap-2 rounded-md border border-line bg-sunken/50 px-3 py-2.5">
              <Info className="mt-0.5 size-3.5 shrink-0 text-subtle" />
              <p className="text-2xs leading-relaxed text-muted">
                A higher score signals greater inclusion opportunity, not better
                inclusion achieved. Not a credit score, underwriting decision,
                or causal impact measure.
              </p>
            </div>
          </CardBody>
        </Card>
      </div>
    </>
  );
}
