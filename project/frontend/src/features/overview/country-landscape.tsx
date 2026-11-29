"use client";

import { useQuery } from "@tanstack/react-query";
import { AnimatePresence } from "framer-motion";
import { ArrowUpRight, Globe2, Pause, Play, RotateCcw } from "lucide-react";
import dynamic from "next/dynamic";
import { useCallback, useMemo, useState } from "react";
import { ScatterPlot } from "@/components/charts/scatter-plot";
import { EmptyState, ErrorState } from "@/components/feedback/states";
import { ButtonLink } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useTheme } from "@/hooks/use-theme";
import { api, type Country } from "@/lib/api";
import type {
  CountryGlobeProps,
  GlobeCountry,
} from "./country-globe/CountryGlobe";
import { METRIC_BY_KEY, type MetricKey } from "./country-globe/config";
import { CountryDetailsPanel } from "./country-globe/country-details-panel";
import { CountryPicker } from "./country-globe/country-picker";
import { GlobeLegend } from "./country-globe/globe-legend";
import { MetricSwitcher } from "./country-globe/metric-switcher";
import { useGlobeData } from "./country-globe/use-globe-data";

type CountriesResponse = { items: Country[]; total: number };
type CountryDetailResponse = { country: Country };

const CountryGlobe = dynamic<CountryGlobeProps>(
  () => import("./country-globe/CountryGlobe"),
  {
    ssr: false,
    loading: () => (
      <Skeleton className="mx-auto aspect-square w-full max-w-[760px] rounded-2xl" />
    ),
  },
);

/**
 * Country landscape: a 3D globe over the real country table, with the active
 * metric switchable across EPI, ND-GAIN readiness, Financial Access and SII index.
 *
 * Data: `/api/v1/countries?limit=500` for globe markers and `/api/v1/countries/{iso3}`
 * on every selection (dot click, dropdown pick, or keyboard leader pick).
 */
export function CountryLandscape() {
  const [metric, setMetric] = useState<MetricKey>("epi");
  const [selectedIso, setSelectedIso] = useState<string | null>("KOR");
  const [selectionNonce, setSelectionNonce] = useState(0);
  const [resetNonce, setResetNonce] = useState(0);
  const [autoRotate, setAutoRotate] = useState(true);
  const [globeFailed, setGlobeFailed] = useState(false);
  const { resolved: theme } = useTheme();

  const selectCountry = useCallback((iso3: string | null) => {
    setSelectedIso(iso3);
    setSelectionNonce((current) => current + 1);
  }, []);

  const countries = useQuery({
    queryKey: ["countries", "globe"],
    queryFn: () => api<CountriesResponse>("/api/v1/countries?limit=500"),
  });

  const countryDetail = useQuery({
    queryKey: ["country-detail", selectedIso, selectionNonce],
    queryFn: () =>
      api<CountryDetailResponse>(
        `/api/v1/countries/${encodeURIComponent(selectedIso as string)}`,
      ),
    enabled: Boolean(selectedIso),
  });

  const data = useGlobeData({
    countries: countries.data?.items,
    metric,
    selectedIso,
  });

  const metricConfig = METRIC_BY_KEY[metric];

  const globeCountries = useMemo<GlobeCountry[]>(
    () =>
      data.markers.map((marker) => ({
        iso3: marker.iso3,
        name: marker.name,
        lat: marker.lat,
        lng: marker.lng,
        value: marker.value,
        tooltipHtml: marker.label,
      })),
    [data.markers],
  );

  const selectedMarker = useMemo(() => {
    if (!data.selected) return null;
    const detail = countryDetail.data?.country;
    if (!detail || detail.iso3 !== data.selected.iso3) return data.selected;
    const rawValue = detail[metricConfig.field];
    return {
      ...data.selected,
      value:
        typeof rawValue === "number" && Number.isFinite(rawValue)
          ? rawValue
          : data.selected.value,
      country: detail,
    };
  }, [data.selected, countryDetail.data, metricConfig.field]);

  const fallbackView = (
    <div className="rounded-lg border border-line/60 bg-sunken/20 p-2">
      <p className="px-1 pb-2 text-2xs text-subtle">
        3D globe unavailable in this browser — ranked 2D view shown. Selecting a
        point opens the country table.
      </p>
      <ScatterPlot points={countries.data?.items ?? []} />
    </div>
  );

  return (
    <Card>
      <CardHeader
        eyebrow="Country landscape"
        title="Explore the inclusion landscape"
        description="EPI is a 2026 snapshot; ND-GAIN retains each country's observation year; the SII index is an indicative composite. Select any country to open its context."
        action={
          <ButtonLink
            href="/countries"
            size="sm"
            variant="ghost"
            icon={<ArrowUpRight className="size-3.5" />}
          >
            Explore
          </ButtonLink>
        }
      />
      <CardBody className="pt-3">
        {countries.isError ? (
          <ErrorState
            title="Country data unavailable"
            description={countries.error.message}
            onRetry={() => void countries.refetch()}
            className="my-6"
          />
        ) : countries.isLoading ? (
          <div className="grid gap-3">
            <Skeleton className="h-11 w-full rounded-md" />
            <Skeleton className="mx-auto aspect-square w-full max-w-[760px] rounded-2xl" />
          </div>
        ) : data.markers.length === 0 ? (
          <EmptyState
            icon={Globe2}
            title="No countries to plot"
            description="The country table returned no rows for the globe."
          />
        ) : (
          <div className="grid gap-4 xl:grid-cols-[minmax(0,1.45fr)_minmax(0,1fr)]">
            <div className="grid min-w-0 grid-cols-1 gap-3">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <MetricSwitcher
                  value={metric}
                  onChange={setMetric}
                  className="sm:w-[22rem]"
                />
                <CountryPicker
                  markers={data.markers}
                  selected={selectedMarker}
                  onSelect={selectCountry}
                  metric={metricConfig}
                  className="sm:w-56"
                />
              </div>

              {globeFailed ? (
                fallbackView
              ) : (
                <div className="relative mx-auto aspect-square w-full max-w-[760px]">
                  <CountryGlobe
                    countries={globeCountries}
                    selectedIso={selectedIso}
                    selectionNonce={selectionNonce}
                    resetNonce={resetNonce}
                    onSelect={selectCountry}
                    metricLabel={metricConfig.label}
                    autoRotate={autoRotate}
                    theme={theme}
                    fallback={fallbackView}
                    onFailure={() => setGlobeFailed(true)}
                  />
                  <div className="absolute bottom-3 right-3 z-20 flex gap-1.5">
                    <button
                      type="button"
                      onClick={() => setResetNonce((n) => n + 1)}
                      aria-label="Reset globe view"
                      title="Reset view"
                      className="grid size-11 place-items-center rounded-md border border-line bg-surface/85 text-muted shadow-xs backdrop-blur transition-colors hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                    >
                      <RotateCcw className="size-4" aria-hidden />
                    </button>
                    <button
                      type="button"
                      onClick={() => setAutoRotate((current) => !current)}
                      aria-label={
                        autoRotate
                          ? "Pause auto-rotation"
                          : "Resume auto-rotation"
                      }
                      aria-pressed={!autoRotate}
                      title={autoRotate ? "Pause rotation" : "Resume rotation"}
                      className="grid size-11 place-items-center rounded-md border border-line bg-surface/85 text-muted shadow-xs backdrop-blur transition-colors hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                    >
                      {autoRotate ? (
                        <Pause className="size-4" aria-hidden />
                      ) : (
                        <Play className="size-4" aria-hidden />
                      )}
                    </button>
                  </div>
                </div>
              )}

              <GlobeLegend
                metric={metricConfig}
                domain={data.domain}
                unlocated={data.unlocated}
              />
            </div>

            <AnimatePresence mode="wait" initial={false}>
              <CountryDetailsPanel
                key={selectedMarker?.iso3 ?? "empty"}
                marker={selectedMarker}
                metric={metricConfig}
                domain={data.domain}
                ranked={data.ranked}
                onSelect={selectCountry}
                onClear={() => selectCountry(null)}
                className="xl:sticky xl:top-20"
              />
            </AnimatePresence>
          </div>
        )}
      </CardBody>
    </Card>
  );
}
