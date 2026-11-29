import type { Metadata } from "next";
import { BusinessView } from "@/features/business/business-view";

export const metadata: Metadata = {
  title: "Business context",
  description:
    "Enterprise Surveys country-level aggregates for finance and resource indicators.",
};

export default function BusinessPage() {
  return <BusinessView />;
}
