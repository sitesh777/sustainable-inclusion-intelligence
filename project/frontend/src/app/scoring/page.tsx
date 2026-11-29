import type { Metadata } from "next";
import { ScoringView } from "@/features/scoring/scoring-view";

export const metadata: Metadata = {
  title: "Score studio",
  description:
    "Calculate exploratory opportunity-priority scores and inspect each weighted component.",
};

export default function ScoringPage() {
  return <ScoringView />;
}
