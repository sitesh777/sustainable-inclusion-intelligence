"use client";

import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  ArrowRight,
  ArrowUpRight,
  Download,
  Gauge,
  Globe2,
  Layers,
  Sparkles,
  Users,
  WalletCards,
} from "lucide-react";
import Link from "next/link";
import type { ComponentType } from "react";
import { toast } from "sonner";
import { ErrorState, Notice } from "@/components/feedback/states";
import { PageHeader } from "@/components/layout/page-header";
import { Button, ButtonLink } from "@/components/ui/button";
import {
  Badge,
  Card,
  CardBody,
  CardHeader,
  Eyebrow,
} from "@/components/ui/card";
import { AnimatedNumber, Progress, Skeleton } from "@/components/ui/skeleton";
import { CountryIndexInsights } from "@/features/countries/country-index-insights";
import { api, type Country, downloadReport, type Model } from "@/lib/api";
import { placeholderKeys } from "@/lib/keys";
import { EASE, fadeUp, stagger } from "@/lib/motion";
import { CountryLandscape } from "./country-landscape";

type Summary = {
  country_count: number;
  epi_coverage: number;
  ndgain_coverage: number;
  fas_coverage: number;
  models: number;
};

export function OverviewView() {
  const summary = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => api<Summary>("/api/v1/dashboard/summary"),
  });
  const models = useQuery({
    queryKey: ["models"],
    queryFn: () => api<{ models: Model[] }>("/api/v1/models"),
  });
  const trends = useQuery({
    queryKey: ["dashboard-trends"],
    queryFn: () => api<{ items: Country[] }>("/api/v1/dashboard/trends"),
  });

  const error = summary.error ?? models.error ?? trends.error;

  function exportContext() {
    try {
      downloadReport("countries");
      toast.success("Country context export started");
    } catch (cause) {
      toast.error(
        cause instanceof Error ? cause.message : "Export could not start",
      );
    }
  }

  const stats: {
    icon: ComponentType<{ className?: string }>;
    label: string;
    value: number | undefined;
    note: string;
  }[] = [
    {
      icon: Globe2,
      label: "Country context",
      value: summary.data?.country_count,
      note: "countries in processed joins",
    },
    {
      icon: Users,
      label: "EPI coverage",
      value: summary.data?.epi_coverage,
      note: "EPI 2026 country scores",
    },
    {
      icon: WalletCards,
      label: "Financial access",
      value: summary.data?.fas_coverage,
      note: "countries with IMF FAS data",
    },
    {
      icon: Gauge,
      label: "Baseline models",
      value: summary.data?.models,
      note: "preliminary Findex models",
    },
  ];

  return (
    <>
      <PageHeader
        eyebrow="Executive overview · Research MVP"
        title="Sustainable inclusion, in context."
        description="A connected view of financial access, country infrastructure, and environmental performance — with every vintage kept visible."
        actions={
          <>
            <Button
              variant="secondary"
              onClick={exportContext}
              icon={<Download className="size-4" />}
            >
              Export context
            </Button>
            <ButtonLink
              href="/individual"
              variant="primary"
              icon={<Sparkles className="size-4" />}
            >
              Run an assessment
            </ButtonLink>
          </>
        }
      />

      {error && (
        <ErrorState
          className="mb-4"
          title="Live API unavailable"
          description={`${error.message}. Start the FastAPI service to load project data.`}
          onRetry={() => {
            summary.refetch();
            models.refetch();
            trends.refetch();
          }}
        />
      )}

      <motion.section
        variants={stagger(0.06)}
        initial="hidden"
        animate="show"
        className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"
        aria-label="Coverage summary"
      >
        {stats.map(({ icon: Icon, label, value, note }) => (
          <motion.div key={label} variants={fadeUp}>
            <Card className="group h-full overflow-hidden">
              <div className="flex items-start justify-between p-4">
                <div>
                  <p className="flex items-center gap-1.5 text-2xs font-medium text-muted">
                    <Icon className="size-3.5 text-brand" />
                    {label}
                  </p>
                  <div className="mt-2 text-3xl font-semibold tracking-[-0.04em] text-fg">
                    {value === undefined ? (
                      <Skeleton className="h-8 w-16" />
                    ) : (
                      <AnimatedNumber value={value} />
                    )}
                  </div>
                  <p className="mt-1 text-2xs leading-snug text-subtle">
                    {note}
                  </p>
                </div>
                <span className="tabular rounded-sm border border-line bg-sunken px-1.5 py-0.5 text-2xs text-subtle">
                  live
                </span>
              </div>
              <div className="h-px w-full bg-gradient-to-r from-brand/40 via-brand/10 to-transparent opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
            </Card>
          </motion.div>
        ))}
      </motion.section>

      <div className="mt-3 grid gap-3 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <CountryLandscape />

        <div className="grid gap-3 content-start">
          <Card>
            <CardHeader
              eyebrow="Model governance"
              title="Baseline performance"
              description="Survey weighted, country held out. Preliminary only."
              action={
                <Badge tone="warning" dot>
                  Experimental
                </Badge>
              }
            />
            <CardBody className="grid gap-3.5">
              {models.isLoading
                ? placeholderKeys(4).map((key) => (
                    <div key={key} className="grid gap-2">
                      <Skeleton className="h-3 w-32" />
                      <Skeleton className="h-1.5 w-full" />
                    </div>
                  ))
                : (models.data?.models ?? []).map((model) => (
                    <div key={model.target} className="grid gap-1.5">
                      <div className="flex items-baseline justify-between gap-3">
                        <span className="truncate text-xs font-medium text-fg">
                          {model.name}
                        </span>
                        <span className="tabular shrink-0 text-2xs text-muted">
                          <span className="text-sm font-semibold text-fg">
                            {model.metrics.roc_auc.toFixed(3)}
                          </span>{" "}
                          AUC
                        </span>
                      </div>
                      <Progress
                        value={model.metrics.roc_auc * 100}
                        label={`${model.name} ROC-AUC`}
                      />
                    </div>
                  ))}
              <Link
                href="/models"
                className="inline-flex items-center gap-1 text-xs font-medium text-brand transition-colors hover:text-brand-hover"
              >
                Review model cards
                <ArrowUpRight className="size-3.5" />
              </Link>
            </CardBody>
          </Card>

          <Card className="overflow-hidden">
            <div className="sii-hero-glow p-5">
              <Eyebrow>Data vintages</Eyebrow>
              <h2 className="mt-1.5 text-base font-semibold text-fg">
                Four lenses, distinct scales
              </h2>
              <p className="mt-1.5 text-xs leading-relaxed text-muted">
                Individual predictions use Global Findex 2025 survey data
                collected in 2024. Country indicators keep their actual levels
                and years.
              </p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {[
                  "Survey microdata",
                  "Country-year panels",
                  "Snapshot indices",
                ].map((tag) => (
                  <Badge key={tag} tone="neutral">
                    {tag}
                  </Badge>
                ))}
              </div>
              <Link
                href="/data"
                className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-brand hover:text-brand-hover"
              >
                Browse source catalogue
                <ArrowUpRight className="size-3.5" />
              </Link>
            </div>
          </Card>
        </div>
      </div>

      <CountryIndexInsights />

      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.25, duration: 0.5, ease: EASE }}
        className="mt-3 grid gap-3 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-center"
      >
        <Card className="overflow-hidden">
          <div className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <span className="grid size-10 shrink-0 place-items-center rounded-md border border-brand-line bg-brand-soft text-brand">
                <Layers className="size-4.5" />
              </span>
              <div>
                <h2 className="text-sm font-semibold text-fg">
                  Trace every number to its source
                </h2>
                <p className="mt-1 max-w-xl text-xs leading-relaxed text-muted">
                  Missing values stay missing. Country sources carry different
                  coverage and observation years, so the joined view is never
                  presented as one synchronised panel.
                </p>
              </div>
            </div>
            <ButtonLink
              href="/data"
              variant="secondary"
              size="sm"
              icon={<ArrowRight className="size-3.5" />}
            >
              Open catalogue
            </ButtonLink>
          </div>
        </Card>
        <Notice className="lg:max-w-xs">
          SII scores prioritise opportunity. They are not credit scores, lending
          decisions, or measures of causal impact.
        </Notice>
      </motion.div>
    </>
  );
}
