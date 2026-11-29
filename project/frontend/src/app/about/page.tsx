import { ArrowUpRight, BookOpen } from "lucide-react";
import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { ScrollReveal } from "@/components/layout/scroll-reveal";
import { ButtonLink } from "@/components/ui/button";
import { Card, CardBody, CardHeader, Eyebrow } from "@/components/ui/card";
import { RecommendationsPanel } from "@/features/overview/recommendations-panel";

export const metadata: Metadata = {
  title: "Methodology",
  description:
    "SII purpose, system boundaries, scoring formulas, data vintages and responsible-use limits.",
};

const SECTIONS = [
  {
    id: "purpose",
    title: "Purpose",
    body: [
      "Sustainable Inclusion Intelligence (SII) is a research MVP for decision support and exploration. It brings together individual financial-service usage patterns, country financial infrastructure, enterprise survey aggregates, and environmental and climate indicators.",
      "Every surface in this workspace keeps the observation level and vintage of its source visible, so a joined view is never mistaken for a synchronised panel.",
    ],
  },
  {
    id: "boundaries",
    title: "System boundaries",
    body: [
      "Individual models estimate observed inclusion outcomes from Global Findex demographic and socioeconomic fields. They do not estimate creditworthiness, default, causal effects, or future eligibility.",
      "Enterprise Surveys data available here are country survey aggregates, not firm-level records.",
    ],
  },
  {
    id: "scoring",
    title: "Scoring",
    body: [
      "Individual SIS = 100 × [0.70 × (1 − account access probability) + 0.30 × (EPI context / 100)].",
      "Business SIS = 100 × [0.35 × (1 − manually supplied credit access probability) + 0.45 × (manual resource efficiency / 100) + 0.20 × (EPI context / 100)].",
      "Higher SIS means greater sustainable inclusion opportunity or priority. It does not mean better inclusion achievement. EPI 2026 is used only as a provisional green-context proxy; ND-GAIN vulnerability and readiness remain separate dimensions.",
    ],
  },
  {
    id: "vintages",
    title: "Data and vintages",
    body: [
      "Global Findex 2025 is the release name for survey fieldwork in 2024. IMF Financial Access Survey (FAS) and World Development Indicators (WDI) are country aggregates with their year retained.",
      "ND-GAIN values are annual and retain the year. EPI 2026 is a country snapshot, not a synchronized annual panel.",
    ],
  },
  {
    id: "use",
    title: "Responsible use",
    body: [
      "Baseline metrics are preliminary. Calibration was evaluated but no calibrated model was adopted; temporal and descriptive subgroup analyses do not establish external validity or fairness.",
      "Do not use outputs for automated lending, eligibility decisions, pricing, or individual targeting. Assessment requests are not persisted.",
    ],
  },
];

export default function About() {
  return (
    <>
      <PageHeader
        eyebrow="About & methodology"
        title="Making inclusion measurable, explainable, and sustainable."
        description="SII connects financial inclusion signals with the country systems and environmental context that shape opportunity."
        actions={
          <ButtonLink
            href="/data"
            variant="secondary"
            icon={<BookOpen className="size-4" />}
          >
            Source catalogue
          </ButtonLink>
        }
      />

      <div className="grid gap-3 lg:grid-cols-[minmax(0,220px)_minmax(0,1fr)] lg:gap-6">
        <nav
          aria-label="On this page"
          className="hidden lg:sticky lg:top-20 lg:block lg:self-start"
        >
          <Eyebrow>On this page</Eyebrow>
          <ul className="mt-2 grid gap-0.5 border-l border-line pl-3">
            {SECTIONS.map((section) => (
              <li key={section.id}>
                <a
                  href={`#${section.id}`}
                  className="block rounded-sm py-1.5 text-xs text-muted transition-colors hover:text-fg"
                >
                  {section.title}
                </a>
              </li>
            ))}
            <li>
              <a
                href="#recommendations"
                className="block rounded-sm py-1.5 text-xs text-muted transition-colors hover:text-fg"
              >
                Recommendations
              </a>
            </li>
          </ul>
        </nav>

        <div className="grid min-w-0 gap-3 [&>*]:min-w-0">
          {SECTIONS.map((section, index) => (
            <ScrollReveal key={section.id} delay={index * 0.04}>
              <Card id={section.id} className="scroll-mt-24">
                <CardHeader eyebrow={`0${index + 1}`} title={section.title} />
                <CardBody className="grid gap-2.5">
                  {section.body.map((paragraph) => (
                    <p
                      key={paragraph.slice(0, 32)}
                      className="text-sm leading-relaxed text-muted"
                    >
                      {paragraph}
                    </p>
                  ))}
                </CardBody>
              </Card>
            </ScrollReveal>
          ))}

          <RecommendationsPanel />

          <Card className="sii-hero-glow overflow-hidden">
            <CardBody className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <Eyebrow>Technical reference</Eyebrow>
                <p className="mt-1.5 max-w-xl text-sm leading-relaxed text-muted">
                  The repository contains the dataset inventory, API routes,
                  deployment instructions and engineering notes. Interactive API
                  documentation is served at <code>/docs</code> on the backend.
                </p>
              </div>
              <ButtonLink
                href="/models"
                variant="primary"
                size="sm"
                icon={<ArrowUpRight className="size-3.5" />}
              >
                Model cards
              </ButtonLink>
            </CardBody>
          </Card>
        </div>
      </div>
    </>
  );
}
