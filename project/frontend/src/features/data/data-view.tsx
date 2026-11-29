"use client";

import { useQuery } from "@tanstack/react-query";
import { Database, Download, FileSpreadsheet } from "lucide-react";
import { toast } from "sonner";
import { ErrorState, Notice } from "@/components/feedback/states";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardBody, CardHeader } from "@/components/ui/card";
import { AnimatedNumber, Skeleton } from "@/components/ui/skeleton";
import { api, downloadReport } from "@/lib/api";
import { placeholderKeys } from "@/lib/keys";

type Source = {
  name?: string;
  level?: string;
  vintage?: string;
  path?: string;
  used_for?: string;
};

type Quality = {
  dataset?: string;
  rows?: number;
  missing_score?: number;
  status?: string;
};

export function DataIntelligenceView() {
  const sources = useQuery({
    queryKey: ["data-sources"],
    queryFn: () => api<{ items: Source[] }>("/api/v1/data/sources"),
  });
  const quality = useQuery({
    queryKey: ["data-quality"],
    queryFn: () => api<{ items: Quality[] }>("/api/v1/data/quality"),
  });

  const error = sources.error ?? quality.error;

  return (
    <>
      <PageHeader
        eyebrow="Data intelligence"
        title="Source quality and coverage"
        description="Dataset roles, observation levels, vintages, and missingness for the runtime context."
        actions={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                downloadReport("quality");
                toast.success("Quality CSV started");
              }}
              icon={<Download className="size-4" />}
            >
              Quality CSV
            </Button>
            <Button
              variant="ghost"
              onClick={() => {
                downloadReport("sources");
                toast.success("Source inventory started");
              }}
              icon={<FileSpreadsheet className="size-4" />}
            >
              Inventory
            </Button>
          </>
        }
      />

      {error && (
        <ErrorState
          className="mb-3"
          title="Data catalogue unavailable"
          description={error.message}
          onRetry={() => {
            sources.refetch();
            quality.refetch();
          }}
        />
      )}

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {quality.isLoading
          ? placeholderKeys(3).map((key) => (
              <Card key={key}>
                <CardBody className="grid gap-3">
                  <Skeleton className="h-2.5 w-28" />
                  <Skeleton className="h-7 w-16" />
                  <Skeleton className="h-2.5 w-32" />
                </CardBody>
              </Card>
            ))
          : (quality.data?.items ?? []).map((item) => (
              <Card key={item.dataset} className="overflow-hidden">
                <CardBody>
                  <p className="flex items-center gap-1.5 text-2xs font-medium text-muted">
                    <Database className="size-3.5 text-brand" />
                    {item.dataset}
                  </p>
                  <p className="mt-2 text-3xl font-semibold tracking-[-0.04em] text-fg">
                    <AnimatedNumber value={item.rows ?? 0} />
                  </p>
                  <p className="mt-1 text-2xs text-subtle">
                    available rows · {item.missing_score ?? 0} missing key
                    values
                  </p>
                  {item.status && (
                    <p className="mt-2 border-t border-line pt-2 text-2xs leading-relaxed text-subtle">
                      {item.status}
                    </p>
                  )}
                </CardBody>
              </Card>
            ))}
      </div>

      <Card className="mt-3 overflow-hidden">
        <CardHeader
          eyebrow="Source catalogue"
          title="What each dataset can support"
          description="Paths are shown so every runtime number can be traced to its processed file."
          action={
            <Badge tone="brand">
              {sources.data?.items.length ?? 0} sources
            </Badge>
          }
        />
        <div className="divide-y divide-line">
          {sources.isLoading
            ? placeholderKeys(6).map((key) => (
                <div key={key} className="grid gap-2 p-4">
                  <Skeleton className="h-3 w-40" />
                  <Skeleton className="h-2.5 w-full max-w-md" />
                </div>
              ))
            : (sources.data?.items ?? []).map((source) => (
                <div
                  key={source.name}
                  className="grid gap-2 p-4 transition-colors hover:bg-sunken/40 lg:grid-cols-[minmax(0,200px)_minmax(0,1fr)_minmax(0,1.2fr)] lg:items-center lg:gap-4"
                >
                  <div>
                    <p className="text-xs font-semibold text-fg">
                      {source.name}
                    </p>
                    <p className="mt-0.5 text-2xs text-subtle">
                      {source.level} · {source.vintage}
                    </p>
                  </div>
                  <p className="text-xs leading-relaxed text-muted">
                    {source.used_for}
                  </p>
                  <code className="break-words rounded-sm border border-line bg-sunken/60 px-2 py-1 font-mono text-2xs text-brand">
                    {source.path}
                  </code>
                </div>
              ))}
        </div>
      </Card>

      <Notice className="mt-3" tone="warning">
        Missing values remain missing. Country sources have different coverage
        and observation years; do not interpret the joined view as one
        synchronized panel.
      </Notice>
    </>
  );
}
