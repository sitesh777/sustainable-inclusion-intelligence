"use client";

import { useQuery } from "@tanstack/react-query";
import { ErrorState } from "@/components/feedback/states";
import { Badge, Card, CardBody, CardHeader } from "@/components/ui/card";
import { api } from "@/lib/api";

type Recommendation = {
  id: string;
  title: string;
  text: string;
  sources: string[];
};

type Playbook = {
  label: string;
  recommendations: Recommendation[];
};

export function RecommendationsPanel() {
  const query = useQuery({
    queryKey: ["recommendations"],
    queryFn: () => api<Playbook>("/api/v1/recommendations"),
  });

  return (
    <Card id="recommendations" className="scroll-mt-24">
      <CardHeader
        eyebrow="Evidence-informed playbook"
        title="Research prompts grounded in generated assets"
        description={
          query.data?.label ?? "Evidence-informed playbook, not causal advice."
        }
        action={<Badge tone="neutral">Not causal advice</Badge>}
      />
      {query.error ? (
        <CardBody>
          <ErrorState
            title="Recommendations unavailable"
            description={query.error.message}
            onRetry={() => void query.refetch()}
          />
        </CardBody>
      ) : (
        <CardBody className="grid gap-3">
          {(query.data?.recommendations ?? []).map((recommendation) => (
            <article
              key={recommendation.id}
              className="min-w-0 rounded-md border border-line bg-sunken/30 p-3.5"
            >
              <h3 className="text-sm font-semibold text-fg">
                {recommendation.title}
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-muted">
                {recommendation.text}
              </p>
              <p className="mt-2 text-2xs leading-relaxed text-subtle">
                Evidence: {recommendation.sources.join("; ")}
              </p>
            </article>
          ))}
          {query.isLoading && (
            <p className="text-xs text-subtle">
              Loading generated recommendations…
            </p>
          )}
        </CardBody>
      )}
    </Card>
  );
}
