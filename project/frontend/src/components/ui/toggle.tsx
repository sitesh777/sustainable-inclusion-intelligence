"use client";

import { Check } from "lucide-react";
import { type ReactNode, useId } from "react";
import { cn } from "@/lib/cn";

type CheckboxProps = {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: ReactNode;
  description?: string;
  disabled?: boolean;
  className?: string;
  "aria-label"?: string;
};

export function Checkbox({
  checked,
  onChange,
  label,
  description,
  disabled,
  className,
  ...aria
}: CheckboxProps) {
  const id = useId();
  return (
    <div className={cn("flex items-start gap-2.5", className)}>
      <span className="relative mt-0.5 grid size-5 shrink-0 place-items-center">
        <input
          id={id}
          type="checkbox"
          checked={checked}
          disabled={disabled}
          aria-label={aria["aria-label"]}
          onChange={(event) => onChange(event.target.checked)}
          className={cn(
            "peer size-5 cursor-pointer appearance-none rounded-[5px] border bg-surface transition-all duration-150",
            "border-line-strong hover:border-subtle",
            "checked:border-brand checked:bg-brand",
            "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
            "disabled:cursor-not-allowed disabled:opacity-50",
          )}
        />
        <Check
          className="pointer-events-none absolute size-3.5 scale-75 text-brand-fg opacity-0 transition-all duration-150 peer-checked:scale-100 peer-checked:opacity-100"
          strokeWidth={3}
          aria-hidden="true"
        />
      </span>
      {label && (
        <label
          htmlFor={id}
          className={cn(
            "cursor-pointer select-none text-xs leading-snug text-muted",
            disabled && "cursor-not-allowed opacity-60",
          )}
        >
          {label}
          {description && (
            <span className="mt-0.5 block text-2xs text-subtle">
              {description}
            </span>
          )}
        </label>
      )}
    </div>
  );
}

type SwitchProps = {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: string;
  description?: string;
  disabled?: boolean;
  className?: string;
};

export function Switch({
  checked,
  onChange,
  label,
  description,
  disabled,
  className,
}: SwitchProps) {
  return (
    <label
      className={cn(
        "flex cursor-pointer items-center justify-between gap-4",
        disabled && "cursor-not-allowed opacity-60",
        className,
      )}
    >
      <span className="grid gap-0.5">
        <span className="text-xs font-medium text-fg">{label}</span>
        {description && (
          <span className="text-2xs text-subtle">{description}</span>
        )}
      </span>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={cn(
          "relative h-6 w-11 shrink-0 rounded-full border transition-colors duration-200",
          "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
          checked
            ? "border-brand bg-brand"
            : "border-line-strong bg-sunken hover:border-subtle",
        )}
      >
        <span
          className={cn(
            "absolute top-0.5 size-[18px] rounded-full bg-surface shadow-xs transition-transform duration-200 ease-out",
            checked
              ? "translate-x-[22px] bg-brand-fg"
              : "translate-x-0.5 bg-surface",
          )}
        />
      </button>
    </label>
  );
}
