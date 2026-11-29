import type { Metadata } from "next";
import { IndividualView } from "@/features/individual/individual-view";

export const metadata: Metadata = {
  title: "Individual assessment",
  description:
    "Run the four Global Findex baseline models against a validated inclusion profile.",
};

export default function IndividualPage() {
  return <IndividualView />;
}
