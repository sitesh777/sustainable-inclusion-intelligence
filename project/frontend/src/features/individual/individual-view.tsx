"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Download, Info, Loader2, RotateCcw, Sparkles } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { z } from "zod";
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
import { Input, Select, Slider } from "@/components/ui/field";
import { Progress, Skeleton } from "@/components/ui/skeleton";
import {
  api,
  type ExplanationsResponse,
  type PredictionInput,
} from "@/lib/api";
import { downloadBlob } from "@/lib/format";
import { placeholderKeys } from "@/lib/keys";
import { fadeUp, stagger } from "@/lib/motion";
import { DriversPanel } from "./drivers-panel";

const schema = z.object({
  age: z.coerce.number().int().min(15).max(100),
  female: z.coerce
    .number()
    .int()
    .refine((value) => [1, 2].includes(value)),
  educ: z.coerce
    .number()
    .int()
    .refine((value) => [1, 2, 3].includes(value)),
  inc_q: z.coerce.number().int().min(1).max(5),
  emp_in: z.coerce
    .number()
    .int()
    .refine((value) => [1, 2].includes(value)),
  urbanicity: z.coerce
    .number()
    .int()
    .refine((value) => [1, 2].includes(value)),
});

type Result = {
  predictions: Record<string, { label: string; probability: number }>;
  model_status: string;
};

type Score = {
  score: number;
  access_gap_component: number;
  green_context_component: number;
};

export function IndividualView() {
  const [age, setAge] = useState("30");
  const [input, setInput] = useState<Omit<PredictionInput, "age">>({
    female: 2,
    educ: 2,
    inc_q: 3,
    emp_in: 1,
    urbanicity: 1,
  });
  const [result, setResult] = useState<Result | null>(null);
  const [score, setScore] = useState<Score | null>(null);
  const [explanation, setExplanation] = useState<ExplanationsResponse | null>(
    null,
  );
  const [green, setGreen] = useState(50);
  const [error, setError] = useState("");
  const [ageError, setAgeError] = useState("");
  const [busy, setBusy] = useState(false);

  async function assess(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    setAgeError("");
    setResult(null);
    setScore(null);
    setExplanation(null);

    const parsed = schema.safeParse({ ...input, age });
    if (!parsed.success) {
      const issue = parsed.error.issues[0];
      if (issue?.path[0] === "age") {
        setAgeError("Enter an age between 15 and 100.");
      } else {
        setError("Review the values and select valid categories.");
      }
      return;
    }

    setBusy(true);
    try {
      const [response, drivers] = await Promise.all([
        api<Result>("/api/v1/predictions/individual", {
          method: "POST",
          body: JSON.stringify(parsed.data),
        }),
        api<ExplanationsResponse>("/api/v1/explanations/individual", {
          method: "POST",
          body: JSON.stringify(parsed.data),
        }),
      ]);
      const sis = await api<Score>("/api/v1/scores/individual", {
        method: "POST",
        body: JSON.stringify({
          account_access_probability:
            response.predictions.has_account.probability,
          green_context_score: green,
        }),
      });
      setResult(response);
      setScore(sis);
      setExplanation(drivers);
      toast.success("Assessment complete");
    } catch (cause) {
      const message =
        cause instanceof Error ? cause.message : "Unable to run assessment";
      setError(message);
      toast.error(message);
    } finally {
      setBusy(false);
    }
  }

  function exportResult() {
    if (!result) return;
    downloadBlob(
      JSON.stringify(
        {
          product: "SII individual assessment",
          generated_at: new Date().toISOString(),
          inputs: { ...input, age: Number(age) },
          result,
          score,
          explanation,
          limitations:
            "Exploratory baseline only. Not a credit score or lending decision.",
        },
        null,
        2,
      ),
      "sii-individual-assessment.json",
      "application/json",
    );
    toast.success("Assessment JSON downloaded");
  }

  function reset() {
    setResult(null);
    setScore(null);
    setExplanation(null);
    setError("");
    setAgeError("");
  }

  const categoryField = (
    name: Exclude<keyof PredictionInput, "age">,
    label: string,
    options: { value: number; label: string }[],
  ) => (
    <Select
      label={label}
      value={input[name]}
      onChange={(event) =>
        setInput({ ...input, [name]: Number(event.target.value) })
      }
    >
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </Select>
  );

  return (
    <>
      <PageHeader
        eyebrow="Individual financial inclusion"
        title="Explore an inclusion profile"
        description="Run the four existing Global Findex baseline models with a validated profile. Inputs are processed in memory and never stored."
        actions={
          result ? (
            <Button
              variant="secondary"
              onClick={reset}
              icon={<RotateCcw className="size-4" />}
            >
              Reset
            </Button>
          ) : undefined
        }
      />

      <div className="grid gap-3 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)]">
        <Card className="h-fit">
          <CardHeader
            eyebrow="Profile inputs"
            title="Respondent characteristics"
            description="Category codes follow the Global Findex 2025 codebook."
            action={<Badge tone="brand">6 fields</Badge>}
          />
          <CardBody>
            <form onSubmit={assess} className="grid gap-4">
              <motion.div
                variants={stagger(0.03)}
                initial="hidden"
                animate="show"
                className="grid gap-4 sm:grid-cols-2"
              >
                <motion.div variants={fadeUp}>
                  <Input
                    label="Age"
                    type="number"
                    min={15}
                    max={100}
                    inputMode="numeric"
                    value={age}
                    error={ageError}
                    hint="15–100"
                    onChange={(event) => setAge(event.target.value)}
                  />
                </motion.div>
                <motion.div variants={fadeUp}>
                  {categoryField("female", "Sex category", [
                    { value: 1, label: "Category 1" },
                    { value: 2, label: "Category 2" },
                  ])}
                </motion.div>
                <motion.div variants={fadeUp}>
                  {categoryField("educ", "Education category", [
                    { value: 1, label: "Category 1" },
                    { value: 2, label: "Category 2" },
                    { value: 3, label: "Category 3" },
                  ])}
                </motion.div>
                <motion.div variants={fadeUp}>
                  {categoryField(
                    "inc_q",
                    "Income quintile",
                    [1, 2, 3, 4, 5].map((value) => ({
                      value,
                      label: `Quintile ${value}`,
                    })),
                  )}
                </motion.div>
                <motion.div variants={fadeUp}>
                  {categoryField("emp_in", "Employment status", [
                    { value: 1, label: "Category 1" },
                    { value: 2, label: "Category 2" },
                  ])}
                </motion.div>
                <motion.div variants={fadeUp}>
                  {categoryField("urbanicity", "Residence", [
                    { value: 1, label: "Category 1" },
                    { value: 2, label: "Category 2" },
                  ])}
                </motion.div>
              </motion.div>

              <div className="rounded-md border border-line bg-sunken/50 p-3.5">
                <Slider
                  label="Country EPI context proxy"
                  hint="Illustrative only. Choose the country's published EPI value separately; no country linkage is inferred from this profile."
                  min={0}
                  max={100}
                  value={green}
                  valueLabel={`${green}`}
                  onChange={(event) => setGreen(Number(event.target.value))}
                />
              </div>

              {error && (
                <p
                  role="alert"
                  className="rounded-md border border-danger/30 bg-danger-soft px-3 py-2 text-xs text-danger"
                >
                  {error}
                </p>
              )}

              <div className="flex flex-wrap items-center gap-3">
                <Button
                  type="submit"
                  disabled={busy}
                  loading={busy}
                  icon={<Sparkles className="size-4" />}
                >
                  {busy ? "Running assessment" : "Run assessment"}
                </Button>
                <p className="flex items-center gap-1.5 text-2xs text-subtle">
                  <Info className="size-3.5" />
                  Nothing is persisted
                </p>
              </div>
            </form>
          </CardBody>
        </Card>

        <Card className="h-fit overflow-hidden">
          <CardHeader
            eyebrow="Assessment output"
            title={result ? "Predicted access probabilities" : "Results"}
            description={
              result
                ? "Four independent baseline classifiers. Not a decision."
                : "Submit the profile to call the live model API."
            }
            action={
              result ? (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={exportResult}
                  icon={<Download className="size-3.5" />}
                >
                  JSON
                </Button>
              ) : (
                <Badge tone="neutral">Awaiting input</Badge>
              )
            }
          />
          <CardBody>
            <AnimatePresence mode="wait" initial={false}>
              {busy && !result ? (
                <motion.div
                  key="loading"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="grid gap-4 py-2"
                >
                  <div className="flex items-center gap-2 text-xs text-muted">
                    <Loader2 className="size-4 animate-spin" />
                    Scoring profile…
                  </div>
                  {placeholderKeys(4).map((key) => (
                    <div key={key} className="grid gap-2">
                      <Skeleton className="h-2.5 w-28" />
                      <Skeleton className="h-1.5 w-full" />
                    </div>
                  ))}
                </motion.div>
              ) : !result ? (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                >
                  <EmptyState
                    icon={Sparkles}
                    title="Your results appear here"
                    description="Probabilities for account ownership, formal savings, formal borrowing and digital payments, plus the opportunity-priority score."
                  />
                </motion.div>
              ) : (
                <motion.div
                  key="results"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="grid gap-5"
                >
                  <motion.div
                    variants={stagger(0.07)}
                    initial="hidden"
                    animate="show"
                    className="grid gap-3.5"
                  >
                    {Object.entries(result.predictions).map(
                      ([key, prediction]) => (
                        <motion.div
                          key={key}
                          variants={fadeUp}
                          className="grid gap-1.5"
                        >
                          <div className="flex items-baseline justify-between gap-3">
                            <span className="text-xs text-muted">
                              {prediction.label}
                            </span>
                            <span className="tabular text-sm font-semibold text-fg">
                              {(prediction.probability * 100).toFixed(1)}%
                            </span>
                          </div>
                          <Progress
                            value={prediction.probability * 100}
                            label={prediction.label}
                          />
                        </motion.div>
                      ),
                    )}
                  </motion.div>

                  <div className="flex flex-col items-center gap-3 rounded-lg border border-brand-line bg-brand-soft/50 p-4 sm:flex-row sm:items-center sm:gap-5">
                    {score ? (
                      <ScoreRing value={score.score} size={116} stroke={9}>
                        <div>
                          <p className="tabular text-xl font-semibold text-fg">
                            {score.score.toFixed(1)}
                          </p>
                          <p className="text-[9px] uppercase tracking-[0.14em] text-subtle">
                            / 100
                          </p>
                        </div>
                      </ScoreRing>
                    ) : (
                      <Skeleton className="size-[116px] rounded-full" />
                    )}
                    <div className="min-w-0 text-center sm:text-left">
                      <Eyebrow>Individual SIS · priority</Eyebrow>
                      <p className="mt-1 text-xs leading-relaxed text-muted">
                        A higher score signals greater inclusion opportunity,
                        not better inclusion achieved.
                      </p>
                      {score && (
                        <div className="mt-2 flex flex-wrap justify-center gap-1.5 sm:justify-start">
                          <Badge tone="neutral">
                            Access gap {score.access_gap_component.toFixed(1)}
                          </Badge>
                          <Badge tone="neutral">
                            Green context{" "}
                            {score.green_context_component.toFixed(1)}
                          </Badge>
                        </div>
                      )}
                    </div>
                  </div>

                  {explanation && <DriversPanel data={explanation} />}

                  <p className="text-2xs leading-relaxed text-subtle">
                    The sustainability score is a documented proxy; no
                    ground-truth sustainability label exists. It is not a
                    measured sustainability outcome.
                  </p>

                  <p className="text-2xs leading-relaxed text-subtle">
                    {result.model_status}. Probabilities are preliminary and not
                    calibrated for individual decisions.
                  </p>
                </motion.div>
              )}
            </AnimatePresence>
          </CardBody>
        </Card>
      </div>
    </>
  );
}
