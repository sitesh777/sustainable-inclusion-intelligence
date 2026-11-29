import type { Metadata } from "next";
import { ModelsView } from "@/features/models/models-view";

export const metadata: Metadata = {
  title: "Model governance",
  description:
    "Documented holdout metrics, training coverage and use boundaries for the four baselines.",
};

export default function ModelsPage() {
  return <ModelsView />;
}
