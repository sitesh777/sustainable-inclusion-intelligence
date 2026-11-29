const BASE = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");

export type Country = {
  iso3: string;
  country_name: string;
  epi_score: number | null;
  ndgain_year: number | null;
  nd_gain: number | null;
  vulnerability: number | null;
  readiness: number | null;
  fas_year: number | null;
  branches_per_100k_adults_year: number | null;
  atms_per_100k_adults_year: number | null;
  depositors_households_year: number | null;
  borrowers_households_year: number | null;
  branches_per_100k_adults: number | null;
  atms_per_100k_adults: number | null;
  depositors_households: number | null;
  borrowers_households: number | null;
  findex_year: number | null;
  account_ownership_pct: number | null;
  account_ownership_observed_n: number | null;
  digital_payment_observed_n: number | null;
  digital_payment_pct: number | null;
  financial_access_index: number | null;
  financial_access_coverage: number | null;
  financial_access_rank: number | null;
  financial_access_rank_min: number | null;
  financial_access_rank_max: number | null;
  financial_access_tier: string | null;
  sustainability_index: number | null;
  sustainability_coverage: number | null;
  sustainability_rank: number | null;
  sustainability_rank_min: number | null;
  sustainability_rank_max: number | null;
  sustainability_tier: string | null;
  sii_index: number | null;
  sii_rank: number | null;
  sii_rank_min: number | null;
  sii_rank_max: number | null;
  sii_tier: string | null;
  sii_coverage: number | null;
  sii_missing_components: string[];
};
export type Model = {
  target: string;
  name: string;
  metrics: { roc_auc: number; average_precision: number; brier: number };
  training_data: {
    observations: number;
    countries: number;
    train_rows: number;
    test_rows: number;
    train_countries: number;
    test_countries: number;
  };
  status: string;
};
export type DriverExplanation = {
  key: string;
  label: string;
  contribution: number;
  direction: "higher" | "lower";
  sentence: string;
};

export type TargetExplanation = {
  target: string;
  label: string;
  probability: number;
  baseline_probability: number;
  baseline_logit: number;
  predicted_logit: number;
  drivers: DriverExplanation[];
  reconciliation: {
    contributions_sum: number;
    model_logit: number;
    difference: number;
    exact: boolean;
  };
  reference: { rows: number; countries: number };
  note: string;
};

export type ExplanationsResponse = {
  explanations: Record<string, TargetExplanation>;
  method: string;
  reconciliation_max_abs_difference: number;
  note: string;
  reference: {
    rows: Record<string, number>;
    countries: Record<string, number>;
  };
  inputs_retained: boolean;
};

export type PredictionInput = {
  age: number;
  female: number;
  educ: number;
  inc_q: number;
  emp_in: number;
  urbanicity: number;
};

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  if (!BASE)
    throw new Error(
      "Backend API URL is not configured. Set NEXT_PUBLIC_API_URL.",
    );
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);
  try {
    const canRetry = !init?.method || init.method.toUpperCase() === "GET";
    let response: Response | undefined;
    for (let attempt = 0; attempt < (canRetry ? 2 : 1); attempt += 1) {
      try {
        response = await fetch(`${BASE}${path}`, {
          ...init,
          signal: controller.signal,
          headers: { "Content-Type": "application/json", ...init?.headers },
        });
      } catch (error) {
        if (
          !canRetry ||
          attempt > 0 ||
          (error instanceof Error && error.name === "AbortError")
        )
          throw error;
        await new Promise((resolve) => setTimeout(resolve, 200));
        continue;
      }
      if (response.status >= 500 && canRetry && attempt === 0) {
        await new Promise((resolve) => setTimeout(resolve, 200));
        continue;
      }
      break;
    }
    if (!response) throw new Error("The API did not return a response.");
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const detail = body.detail;
      const message =
        typeof detail === "string"
          ? detail
          : Array.isArray(detail) && typeof detail[0]?.msg === "string"
            ? detail[0].msg
            : `API request failed (${response.status})`;
      throw new Error(message);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError")
      throw new Error(
        "The API request timed out. Check the backend and try again.",
      );
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

export function downloadReport(kind: string) {
  if (!BASE)
    throw new Error(
      "Backend API URL is not configured. Set NEXT_PUBLIC_API_URL.",
    );
  window.open(
    `${BASE}/api/v1/reports/download?kind=${encodeURIComponent(kind)}`,
    "_blank",
    "noopener,noreferrer",
  );
}
