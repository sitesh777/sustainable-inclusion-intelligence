"use client";

import { useQuery } from "@tanstack/react-query";
import { Download, GitCompareArrows, Globe2, Search, X } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { EmptyState, ErrorState } from "@/components/feedback/states";
import { PageHeader } from "@/components/layout/page-header";
import { Avatar } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  Badge,
  Card,
  CardBody,
  CardHeader,
  Eyebrow,
} from "@/components/ui/card";
import { Input } from "@/components/ui/field";
import { Pagination } from "@/components/ui/pagination";
import { type Column, DataTable } from "@/components/ui/table";
import { useDebounce } from "@/hooks/use-debounce";
import { api, type Country, downloadReport } from "@/lib/api";
import { csvCell, downloadBlob, fmt } from "@/lib/format";
import { CountryIndexInsights } from "./country-index-insights";

const PAGE_SIZE = 12;

export function CountriesView() {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Country | null>(null);
  const [compareCodes, setCompareCodes] = useState<string[]>([]);
  const [compareItems, setCompareItems] = useState<Country[]>([]);
  const [comparing, setComparing] = useState(false);
  const [compareError, setCompareError] = useState("");
  const [requested, setRequested] = useState<string | null>(null);

  const search = useDebounce(q, 200);

  // Deep link: /countries?country=IND
  useEffect(() => {
    const code = new URLSearchParams(window.location.search)
      .get("country")
      ?.toUpperCase();
    if (code) {
      setRequested(code);
      setQ(code);
    }
  }, []);

  const countries = useQuery({
    queryKey: ["countries", search],
    queryFn: () =>
      api<{ items: Country[]; total: number }>(
        `/api/v1/countries?search=${encodeURIComponent(search)}&limit=200`,
      ),
  });

  useEffect(() => {
    if (!requested || !countries.data) return;
    const match = countries.data.items.find(
      (country) => country.iso3 === requested,
    );
    if (match) setSelected(match);
    setRequested(null);
  }, [requested, countries.data]);

  const rows = countries.data?.items ?? [];
  const totalPages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const paginated = useMemo(
    () => rows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE),
    [rows, page],
  );

  async function compare() {
    setComparing(true);
    setCompareError("");
    try {
      const query = compareCodes.map((code) => `iso3=${code}`).join("&");
      const response = await api<{ items: Country[] }>(
        `/api/v1/countries/compare?${query}`,
      );
      setCompareItems(response.items);
      toast.success(`Comparing ${response.items.length} countries`);
    } catch (cause) {
      const message =
        cause instanceof Error ? cause.message : "Comparison failed";
      setCompareError(message);
      toast.error(message);
    } finally {
      setComparing(false);
    }
  }

  function exportComparison() {
    const header =
      "iso3,country_name,epi_score,nd_gain,ndgain_year,vulnerability,readiness,fas_year,branches_per_100k_adults";
    const body = compareItems.map((country) =>
      [
        country.iso3,
        country.country_name,
        country.epi_score,
        country.nd_gain,
        country.ndgain_year,
        country.vulnerability,
        country.readiness,
        country.fas_year,
        country.branches_per_100k_adults,
      ]
        .map(csvCell)
        .join(","),
    );
    downloadBlob(
      `\uFEFF${[header, ...body].join("\n")}`,
      "sii-country-comparison.csv",
      "text/csv;charset=utf-8",
    );
    toast.success("Comparison CSV downloaded");
  }

  function toggleCompare(iso3: string) {
    setCompareCodes((current) =>
      current.includes(iso3)
        ? current.filter((code) => code !== iso3)
        : [...current, iso3].slice(-5),
    );
  }

  const columns: Column<Country>[] = [
    {
      key: "country",
      header: "Country",
      sortValue: (row) => row.country_name,
      render: (row) => (
        <span className="flex items-center gap-2.5">
          <Avatar
            label={row.iso3}
            size="sm"
            tone="neutral"
            className="hidden sm:grid"
          />
          <span className="min-w-0">
            <span className="block truncate text-xs font-medium text-fg">
              {row.country_name || row.iso3}
            </span>
            <span className="block text-2xs text-subtle">{row.iso3}</span>
          </span>
        </span>
      ),
    },
    {
      key: "compare",
      header: (
        <span className="inline-flex items-center justify-center">
          <GitCompareArrows className="size-3.5" aria-hidden="true" />
          <span className="sr-only">Compare</span>
        </span>
      ),
      align: "center",
      render: (row) => {
        const checked = compareCodes.includes(row.iso3);
        return (
          <input
            type="checkbox"
            aria-label={`Include ${row.country_name} in comparison`}
            checked={checked}
            disabled={!checked && compareCodes.length >= 5}
            onClick={(event) => event.stopPropagation()}
            onChange={() => toggleCompare(row.iso3)}
            className="size-4 cursor-pointer appearance-none rounded-[4px] border border-line-strong bg-surface transition-colors checked:border-brand checked:bg-brand focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:opacity-40"
          />
        );
      },
    },
    {
      key: "sii",
      header: "SII tier",
      align: "right",
      hideBelow: "md",
      sortValue: (row) => row.sii_rank,
      render: (row) => (
        <span className="text-2xs text-fg">
          {row.sii_tier ? `${row.sii_tier} · #${row.sii_rank}` : "Not scored"}
        </span>
      ),
    },
    {
      key: "epi",
      header: "EPI · 2026",
      align: "right",
      sortValue: (row) => row.epi_score,
      render: (row) => (
        <span className="tabular text-fg">{fmt(row.epi_score)}</span>
      ),
    },
    {
      key: "ndgain",
      header: "ND-GAIN",
      align: "right",
      sortValue: (row) => row.nd_gain,
      render: (row) => (
        <span className="tabular text-fg">
          {fmt(row.nd_gain)}
          <span className="ml-1 text-2xs text-subtle">
            {row.ndgain_year ?? ""}
          </span>
        </span>
      ),
    },
    {
      key: "vulnerability",
      header: "Vulnerability",
      align: "right",
      hideBelow: "md",
      sortValue: (row) => row.vulnerability,
      render: (row) => (
        <span className="tabular">{fmt(row.vulnerability)}</span>
      ),
    },
    {
      key: "readiness",
      header: "Readiness",
      align: "right",
      hideBelow: "md",
      sortValue: (row) => row.readiness,
      render: (row) => <span className="tabular">{fmt(row.readiness)}</span>,
    },
    {
      key: "fas",
      header: "FAS year",
      align: "right",
      hideBelow: "lg",
      sortValue: (row) => row.fas_year,
      render: (row) => <span className="tabular">{row.fas_year ?? "—"}</span>,
    },
    {
      key: "branches",
      header: "Branches / 100k",
      align: "right",
      hideBelow: "lg",
      sortValue: (row) => row.branches_per_100k_adults,
      render: (row) => (
        <span className="tabular">{fmt(row.branches_per_100k_adults)}</span>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        eyebrow="Country intelligence"
        title="Compare country context"
        description="Financial infrastructure, environmental performance, and climate readiness — with source vintages kept visible."
        actions={
          <Button
            variant="secondary"
            onClick={() => {
              downloadReport("countries");
              toast.success("Country export started");
            }}
            icon={<Download className="size-4" />}
          >
            Export CSV
          </Button>
        }
      />

      <CountryIndexInsights />

      <Card className="mb-3">
        <div className="flex flex-col gap-3 p-3.5 sm:flex-row sm:items-center">
          <div className="w-full sm:max-w-sm">
            <Input
              aria-label="Search country or ISO3"
              placeholder="Search country or ISO3"
              value={q}
              onChange={(event) => {
                setQ(event.target.value);
                setPage(1);
              }}
              leading={<Search className="size-4" />}
            />
          </div>
          <div className="flex flex-1 flex-wrap items-center gap-2 sm:justify-end">
            <Badge tone="neutral" dot>
              {countries.data ? `${rows.length} countries` : "Loading"}
            </Badge>
            {compareCodes.length > 0 && (
              <>
                <span className="text-2xs text-subtle">
                  {compareCodes.length}/5 selected
                </span>
                <Button
                  size="sm"
                  variant="primary"
                  onClick={compare}
                  loading={comparing}
                  disabled={compareCodes.length < 2}
                  icon={<GitCompareArrows className="size-3.5" />}
                >
                  Compare
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    setCompareCodes([]);
                    setCompareItems([]);
                    setCompareError("");
                  }}
                  icon={<X className="size-3.5" />}
                  aria-label="Clear comparison selection"
                />
              </>
            )}
          </div>
        </div>
      </Card>

      {countries.error && (
        <ErrorState
          className="mb-3"
          title="Country data unavailable"
          description={countries.error.message}
          onRetry={() => countries.refetch()}
        />
      )}

      <div className="grid gap-3 xl:grid-cols-[minmax(0,1fr)_minmax(0,330px)]">
        <Card className="overflow-hidden">
          <DataTable
            rows={paginated}
            columns={columns}
            rowKey={(row) => row.iso3}
            loading={countries.isLoading}
            skeletonRows={8}
            initialSort={{ key: "country", dir: "asc" }}
            onRowClick={(row) => setSelected(row)}
            isRowActive={(row) => selected?.iso3 === row.iso3}
            maxHeight="58vh"
            caption="Country context indicators"
            empty={
              <EmptyState
                icon={Search}
                title="No matching countries"
                description="Nothing in the processed context files matches that search. Try a country name or a three-letter ISO3 code."
                action={
                  q ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => setQ("")}
                    >
                      Clear search
                    </Button>
                  ) : undefined
                }
              />
            }
          />
          <div className="border-t border-line px-4 py-3">
            <Pagination
              page={page}
              totalPages={totalPages}
              onChange={setPage}
            />
          </div>
        </Card>

        <Card className="h-fit xl:sticky xl:top-20">
          <CardHeader
            eyebrow="Country detail"
            title={selected ? selected.country_name : "Select a country"}
            description={
              selected
                ? `ISO3 ${selected.iso3} · vintages retained per source`
                : "Pick any row to inspect the available indicators."
            }
            action={selected ? <Avatar label={selected.iso3} /> : undefined}
          />
          <CardBody>
            {selected ? (
              <div className="grid gap-0">
                {[
                  [
                    "SII tier · rank",
                    selected.sii_tier
                      ? `${selected.sii_tier} · #${selected.sii_rank}`
                      : "Not scored",
                  ],
                  [
                    "Sensitivity rank range",
                    selected.sii_rank_min != null
                      ? `#${selected.sii_rank_min}–#${selected.sii_rank_max}`
                      : `Missing: ${selected.sii_missing_components?.join(", ") || "components"}`,
                  ],
                  ["SII index", fmt(selected.sii_index)],
                  [
                    "Financial Access · coverage",
                    `${fmt(selected.financial_access_index)} · ${selected.financial_access_coverage ?? 0}/3`,
                  ],
                  [
                    "Sustainability · coverage",
                    `${fmt(selected.sustainability_index)} · ${selected.sustainability_coverage ?? 0}/3`,
                  ],
                  ["EPI 2026 snapshot", fmt(selected.epi_score)],
                  [
                    `ND-GAIN overall${selected.ndgain_year ? ` · ${selected.ndgain_year}` : ""}`,
                    fmt(selected.nd_gain),
                  ],
                  [
                    "Vulnerability · higher is more exposed",
                    fmt(selected.vulnerability),
                  ],
                  ["Readiness · higher is stronger", fmt(selected.readiness)],
                  [
                    `Household borrowers${selected.fas_year ? ` · ${selected.fas_year}` : ""}`,
                    fmt(selected.borrowers_households),
                  ],
                  [
                    `ATMs / 100k adults${selected.fas_year ? ` · ${selected.fas_year}` : ""}`,
                    fmt(selected.atms_per_100k_adults),
                  ],
                  [
                    `Depositors · households${selected.fas_year ? ` · ${selected.fas_year}` : ""}`,
                    fmt(selected.depositors_households),
                  ],
                  [
                    `Account ownership · Findex ${selected.findex_year ?? "year unavailable"}`,
                    fmt(selected.account_ownership_pct),
                  ],
                  [
                    `Digital-payment use · Findex ${selected.findex_year ?? "year unavailable"}`,
                    fmt(selected.digital_payment_pct),
                  ],
                ].map(([label, value]) => (
                  <div
                    key={label}
                    className="flex items-baseline justify-between gap-3 border-b border-line py-2.5 last:border-0"
                  >
                    <span className="text-2xs leading-snug text-muted">
                      {label}
                    </span>
                    <span className="tabular shrink-0 text-sm font-semibold text-fg">
                      {value}
                    </span>
                  </div>
                ))}
                <p className="mt-3 text-2xs leading-relaxed text-subtle">
                  IMF FAS and Global Findex fields are country-level,
                  survey-weighted aggregates with their observation years shown.
                  Sub-indices require all components; values are never imputed.
                  The SII index is indicative, not an official ranking.
                </p>
              </div>
            ) : (
              <EmptyState
                icon={Globe2}
                title="Nothing selected yet"
                description="Country indicators appear here once you choose a row."
              />
            )}
          </CardBody>
        </Card>
      </div>

      {compareError && (
        <ErrorState
          className="mt-3"
          title="Comparison failed"
          description={compareError}
          onRetry={compare}
        />
      )}

      {compareItems.length > 0 && (
        <Card className="mt-3 overflow-hidden">
          <CardHeader
            eyebrow="Selected country comparison"
            title={`${compareItems.length} countries side by side`}
            description="Metrics keep their own observation years; the join is presentational only."
            action={
              <Button
                size="sm"
                variant="secondary"
                onClick={exportComparison}
                icon={<Download className="size-3.5" />}
              >
                CSV
              </Button>
            }
          />
          <DataTable
            rows={compareItems}
            rowKey={(row) => row.iso3}
            maxHeight="none"
            columns={[
              {
                key: "country",
                header: "Country",
                render: (row) => (
                  <span className="text-xs font-medium text-fg">
                    {row.country_name} · {row.iso3}
                  </span>
                ),
              },
              {
                key: "epi",
                header: "EPI 2026",
                align: "right",
                render: (row) => (
                  <span className="tabular">{fmt(row.epi_score)}</span>
                ),
              },
              {
                key: "ndgain",
                header: "ND-GAIN · year",
                align: "right",
                render: (row) => (
                  <span className="tabular">
                    {fmt(row.nd_gain)} · {row.ndgain_year ?? "—"}
                  </span>
                ),
              },
              {
                key: "vulnerability",
                header: "Vulnerability",
                align: "right",
                render: (row) => (
                  <span className="tabular">{fmt(row.vulnerability)}</span>
                ),
              },
              {
                key: "readiness",
                header: "Readiness",
                align: "right",
                render: (row) => (
                  <span className="tabular">{fmt(row.readiness)}</span>
                ),
              },
              {
                key: "fas",
                header: "FAS · year",
                align: "right",
                hideBelow: "sm",
                render: (row) => (
                  <span className="tabular">{row.fas_year ?? "—"}</span>
                ),
              },
            ]}
          />
        </Card>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-2 rounded-md border border-line bg-sunken/40 px-3.5 py-2.5 text-2xs text-subtle">
        <Eyebrow>Vintage notice</Eyebrow>
        <span>
          EPI is a 2026 release snapshot; ND-GAIN and IMF FAS retain
          country-specific observation years.
        </span>
      </div>
    </>
  );
}
