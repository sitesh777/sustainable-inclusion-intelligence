import type { Metadata } from "next";
import { OverviewView } from "@/features/overview/overview-view";

export const metadata: Metadata = {
  title: "Executive overview",
};

export default function Home() {
  return <OverviewView />;
}
