import { cn } from "@/lib/cn";

/** Initials avatar, used for country codes and entity chips. */
export function Avatar({
  label,
  size = "md",
  tone = "brand",
  className,
}: {
  label: string;
  size?: "sm" | "md" | "lg";
  tone?: "brand" | "neutral";
  className?: string;
}) {
  const sizes = {
    sm: "size-7 text-2xs",
    md: "size-9 text-xs",
    lg: "size-12 text-sm",
  }[size];

  return (
    <span
      aria-hidden="true"
      className={cn(
        "grid shrink-0 place-items-center rounded-md border font-semibold uppercase tracking-wide",
        sizes,
        tone === "brand"
          ? "border-brand-line bg-brand-soft text-brand"
          : "border-line bg-sunken text-muted",
        className,
      )}
    >
      {label.slice(0, 3)}
    </span>
  );
}
