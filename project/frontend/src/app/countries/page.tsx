import type { Metadata } from "next";
import { CountriesView } from "@/features/countries/countries-view";

export const metadata: Metadata = {
  title: "Country intelligence",
  description:
    "Compare financial infrastructure, environmental performance and climate readiness context.",
};

export default function CountriesPage() {
  return <CountriesView />;
}
