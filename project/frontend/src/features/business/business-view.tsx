"use client";

import { useQuery } from "@tanstack/react-query";
import { Building2, Info, SearchX } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { EmptyState, ErrorState, Notice } from "@/components/feedback/states";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardBody, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/field";
import { type Column, DataTable } from "@/components/ui/table";
import { useDebounce } from "@/hooks/use-debounce";
import { api } from "@/lib/api";
import { fmt } from "@/lib/format";

type Row = {
  country: string;
  cabr: string;
  year: number;
  indicator: string;
  cut: string;
  subcut: string;
  method: string;
  sector_MS: string | null;
  value: number | null;
  N: number;
};

type AggregateResponse = {
  items: Row[];
  total: number;
  available: boolean;
};

export function BusinessView() {
  const [country, setCountry] = useState("");
  const [year, setYear] = useState("");
  const debouncedCountry = useDebounce(country, 250);
  const debouncedYear = useDebounce(year, 250);

  const aggregates = useQuery({
    queryKey: ["business", debouncedCountry, debouncedYear],
    queryFn: () =>
      api<AggregateResponse>(
        `/api/v1/business/aggregate?country=${encodeURIComponent(debouncedCountry)}${
          debouncedYear ? `&year=${debouncedYear}` : ""
        }&limit=500`,
      ),
  });

  const rows = aggregates.data?.items ?? [];
  const total = aggregates.data?.total ?? 0;

  const columns: Column<Row>[] = [
    {
      key: "country",
      header: "Country",
      sortValue: (row) => row.country,
      render: (row) => (
        <span className="text-xs font-medium text-fg">{row.country}</span>
      ),
    },
    {
      key: "year",
      header: "Survey year",
      align: "right",
      sortValue: (row) => row.year,
      render: (row) => <span className="tabular">{row.year}</span>,
    },
    {
      key: "breakdown",
      header: "Breakdown",
      hideBelow: "md",
      render: (row) => (
        <span className="text-xs">
          {row.cut === "All" && row.subcut === "All"
            ? "All firms"
            : `${row.cut}: ${row.subcut}`}
        </span>
      ),
    },
    {
      key: "indicator",
      header: "Indicator",
      render: (row) => (
        <span className="inline-flex items-center gap-1.5">
          <code className="rounded-sm border border-line bg-sunken px-1.5 py-0.5 text-2xs text-brand">
            {row.indicator}
          </code>
          <span className="hidden text-2xs text-subtle lg:inline">
            {row.cabr}
          </span>
        </span>
      ),
    },
    {
      key: "value",
      header: "Estimate",
      align: "right",
      sortValue: (row) => row.value,
      render: (row) => (
        <span className="tabular font-medium text-fg">{fmt(row.value)}</span>
      ),
    },
    {
      key: "n",
      header: "Sample N",
      align: "right",
      hideBelow: "sm",
      sortValue: (row) => row.N,
      render: (row) => <span className="tabular">{fmt(row.N)}</span>,
    },
    {
      key: "method",
      header: "Method",
      hideBelow: "lg",
      render: (row) => <span className="text-2xs">{row.method || "—"}</span>,
    },
    {
      key: "sector",
      header: "Sector",
      hideBelow: "lg",
      render: (row) => <span className="text-2xs">{row.sector_MS || "—"}</span>,
    },
  ];

  return (
    <>
      <PageHeader
        eyebrow="Business intelligence"
        title="Business context from surveys"
        description="Enterprise Surveys aggregates describe surveyed firms at country and survey-year level. They do not enable firm-level prediction."
        actions={
          <Badge tone="neutral" dot>
            Aggregate level only
          </Badge>
        }
      />

      <Card className="mb-3">
        <CardBody className="grid gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_180px_auto] lg:items-end">
          <Input
            label="Country name or ISO3"
            placeholder="e.g. India or IND"
            value={country}
            onChange={(event) => setCountry(event.target.value)}
            leading={<SearchX className="size-3.5" />}
          />
          <Input
            label="Survey year"
            type="number"
            inputMode="numeric"
            placeholder="Any year"
            value={year}
            onChange={(event) => setYear(event.target.value)}
          />
          <Button
            variant="ghost"
            onClick={() => {
              setCountry("");
              setYear("");
            }}
            className="justify-self-start lg:mb-0.5"
          >
            Clear filters
          </Button>
        </CardBody>
      </Card>

      {aggregates.error && (
        <ErrorState
          className="mb-3"
          title="Survey aggregates unavailable"
          description={aggregates.error.message}
          onRetry={() => aggregates.refetch()}
        />
      )}

      <Card className="overflow-hidden">
        <CardHeader
          eyebrow="Country-survey aggregates"
          title="Available finance and resource indicators"
          description="Up to 500 rows per request. Breakdown values and methods retain survey context."
          action={
            <Badge tone="brand">
              {aggregates.isLoading
                ? "Loading"
                : `${rows.length.toLocaleString()} of ${total.toLocaleString()}`}
            </Badge>
          }
        />
        <DataTable
          rows={rows}
          columns={columns}
          rowKey={(row) =>
            `${row.cabr}-${row.year}-${row.indicator}-${row.cut}-${row.subcut}-${row.method}-${row.sector_MS ?? ""}`
          }
          loading={aggregates.isLoading}
          skeletonRows={10}
          maxHeight="64vh"
          caption="Enterprise Surveys country aggregates"
          empty={
            aggregates.data && !aggregates.data.available ? (
              <EmptyState
                icon={Building2}
                title="Aggregate extract not available"
                description="The backend has not prepared the Enterprise Surveys aggregate asset yet."
              />
            ) : (
              <EmptyState
                icon={SearchX}
                title="No survey aggregates match"
                description="Try a different country or clear the survey year filter."
                action={
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => {
                      setCountry("");
                      setYear("");
                    }}
                  >
                    Clear filters
                  </Button>
                }
              />
            )
          }
        />
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line px-4 py-2.5 text-2xs text-subtle">
          <span>
            A dash marks a missing estimate. Respondent-level microdata is not
            present.
          </span>
          <span className="tabular">limit 500 / request</span>
        </div>
      </Card>

      <Notice className="mt-3">
        <span className="inline-flex items-center gap-1.5">
          <Info className="size-3.5" />
          An illustrative business SIS can be calculated in the{" "}
          <Link href="/scoring" className="font-semibold underline">
            Score studio
          </Link>{" "}
          with manually supplied scenario values. Aggregate country means are
          never treated as firm inputs, and no ground-truth sustainability label
          exists — any entity-level score there is a documented proxy.
        </span>
      </Notice>
    </>
  );
}
