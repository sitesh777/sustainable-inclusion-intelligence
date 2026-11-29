"use client";

import { motion } from "framer-motion";
import { Monitor, Moon, Sun } from "lucide-react";
import { Dropdown } from "@/components/ui/dropdown";
import { useTheme } from "@/hooks/use-theme";

/** Light / dark / system switcher with an animated glyph. */
export function ThemeToggle() {
  const { theme, resolved, setTheme } = useTheme();
  const Icon = theme === "system" ? Monitor : resolved === "dark" ? Moon : Sun;

  return (
    <Dropdown
      triggerLabel="Change theme"
      trigger={
        <motion.span
          key={`${theme}-${resolved}`}
          initial={{ rotate: -25, opacity: 0, scale: 0.85 }}
          animate={{ rotate: 0, opacity: 1, scale: 1 }}
          transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
          className="inline-flex"
        >
          <Icon className="size-4.5" aria-hidden="true" />
        </motion.span>
      }
      items={[
        {
          key: "light",
          label: "Light",
          icon: <Sun className="size-3.5" />,
          checked: theme === "light",
          onSelect: () => setTheme("light"),
        },
        {
          key: "dark",
          label: "Dark",
          icon: <Moon className="size-3.5" />,
          checked: theme === "dark",
          onSelect: () => setTheme("dark"),
        },
        {
          key: "system",
          label: "System",
          icon: <Monitor className="size-3.5" />,
          checked: theme === "system",
          onSelect: () => setTheme("system"),
        },
      ]}
    />
  );
}
