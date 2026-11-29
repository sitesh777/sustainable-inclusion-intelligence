"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ScatterPlot } from "@/components/charts/scatter-plot";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Progress, Skeleton } from "@/components/ui/skeleton";
import { api, type Country } from "@/lib/api";
import { countrySortParam } from "@/lib/country-sort";

export function CountryIndexInsights() {
  const sortField = countrySortParam("sii_rank");
  const query = useQuery({
    queryKey: ["countries", "index-insights", sortField],
    queryFn: () =>
      api<{ items: Country[] }>(
        `/api/v1/countries?sort=${encodeURIComponent(sortField)}&limit=500`,
      ),
  });
  const scored = (query.data?.items ?? [])
    .filter((country) => country.sii_index != null)
    .sort((a, b) => (a.sii_rank ?? Infinity) - (b.sii_rank ?? Infinity));
  const lists = [
    { title: "Top tier", rows: scored.slice(0, 5), tone: "success" as const },
    {
      title: "Bottom tier",
      rows: scored.slice(-5).reverse(),
      tone: "warning" as const,
    },
  ];

  return (
    <section
      className="mt-3 grid min-w-0 gap-3 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]"
      aria-label="Country index comparisons"
    >
      <Card className="min-w-0">
        <CardHeader
          eyebrow="Index cross-section"
          title="Financial Access vs Sustainability"
          description="A sub-index scatter complements the globe; only countries with both observed sub-indices appear."
        />
        <CardBody>
          {query.isLoading ? (
            <Skeleton className="h-64 w-full" />
          ) : (
            <ScatterPlot points={scored} />
          )}
        </CardBody>
      </Card>
      <Card className="min-w-0">
        <CardHeader
          eyebrow="Indicative, not an official ranking"
          title="Top and bottom SII tiers"
          description="Tiers communicate broad bands; rank sensitivity is shown in country details."
        />
        <CardBody className="grid gap-4 sm:grid-cols-2">
          {lists.map(({ title, rows, tone }) => (
            <div key={title} className="min-w-0">
              <h3 className="mb-2 text-xs font-semibold text-fg">{title}</h3>
              <ol className="grid gap-2">
                {rows.map((country) => (
                  <li key={country.iso3} className="min-w-0">
                    <Link
                      href={`/countries?country=${country.iso3}`}
                      className="block rounded-md border border-line/70 bg-sunken/30 p-2.5 hover:border-line-strong focus-visible:outline-2 focus-visible:outline-brand"
                    >
                      <span className="flex items-center justify-between gap-2">
                        <span className="min-w-0 truncate text-2xs font-medium text-fg">
                          {country.country_name ?? country.iso3}
                        </span>
                        <span className="shrink-0 text-2xs text-muted">
                          {country.sii_tier} · #{country.sii_rank}
                        </span>
                      </span>
                      <Progress
                        value={country.sii_index ?? 0}
                        tone={tone}
                        label={`${country.country_name ?? country.iso3} SII index`}
                        className="mt-2"
                      />
                    </Link>
                  </li>
                ))}
              </ol>
              {rows.length === 0 && !query.isLoading && (
                <p className="text-2xs text-subtle">
                  No scored countries available.
                </p>
              )}
            </div>
          ))}
          {query.error && (
            <p role="alert" className="text-xs text-danger sm:col-span-2">
              Country ranking data unavailable: {query.error.message}
            </p>
          )}
        </CardBody>
      </Card>
    </section>
  );
}
