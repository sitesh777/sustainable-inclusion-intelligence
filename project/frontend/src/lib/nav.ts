import {
  Activity,
  BarChart3,
  BriefcaseBusiness,
  Database,
  Globe2,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

export type NavItem = {
  label: string;
  href: string;
  icon: typeof BarChart3;
  description: string;
};

export type NavGroup = {
  label: string;
  items: NavItem[];
};

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Analyse",
    items: [
      {
        label: "Overview",
        href: "/",
        icon: BarChart3,
        description: "Executive context snapshot",
      },
      {
        label: "Individual",
        href: "/individual",
        icon: Activity,
        description: "Inclusion profile assessment",
      },
      {
        label: "Countries",
        href: "/countries",
        icon: Globe2,
        description: "Compare country context",
      },
      {
        label: "Business",
        href: "/business",
        icon: BriefcaseBusiness,
        description: "Survey aggregates",
      },
    ],
  },
  {
    label: "Platform",
    items: [
      {
        label: "Score studio",
        href: "/scoring",
        icon: Sparkles,
        description: "Transparent score formula",
      },
      {
        label: "Model governance",
        href: "/models",
        icon: ShieldCheck,
        description: "Baselines and boundaries",
      },
      {
        label: "Data intelligence",
        href: "/data",
        icon: Database,
        description: "Sources and quality",
      },
    ],
  },
];

export const ALL_NAV = NAV_GROUPS.flatMap((group) => group.items);

export function findNav(pathname: string): NavItem | undefined {
  return ALL_NAV.find((item) => item.href === pathname);
}
