import type { Metadata } from "next";
import { DataIntelligenceView } from "@/features/data/data-view";

export const metadata: Metadata = {
  title: "Data intelligence",
  description:
    "Dataset roles, observation levels, vintages and missingness for the runtime context.",
};

export default function DataPage() {
  return <DataIntelligenceView />;
}
