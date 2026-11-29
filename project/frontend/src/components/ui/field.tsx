"use client";

import { ChevronDown } from "lucide-react";
import { type ComponentPropsWithoutRef, type ReactNode, useId } from "react";
import { cn } from "@/lib/cn";

/* Shared shell: label + control + hint/error, wired for screen readers. --- */
function FieldShell({
  id,
  label,
  hint,
  error,
  required,
  labelSuffix,
  className,
  children,
}: {
  id: string;
  label?: string;
  hint?: string;
  error?: string;
  required?: boolean;
  labelSuffix?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className={cn("grid gap-1.5", className)}>
      {label && (
        <div className="flex items-baseline justify-between gap-3">
          <label
            htmlFor={id}
            className="text-xs font-medium tracking-[0.01em] text-muted"
          >
            {label}
            {required && (
              <span className="ml-0.5 text-danger" aria-hidden="true">
                *
              </span>
            )}
          </label>
          {labelSuffix}
        </div>
      )}
      {children}
      {error ? (
        <p id={`${id}-error`} className="text-2xs leading-snug text-danger">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="text-2xs leading-snug text-subtle">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

const controlClass =
  "w-full min-h-11 rounded-md border bg-surface px-3 text-sm text-fg shadow-xs " +
  "placeholder:text-subtle/80 transition-colors duration-150 outline-none " +
  "hover:border-line-strong focus:border-brand focus:ring-[3px] focus:ring-brand/15";

function stateClass(error?: string) {
  return error
    ? "border-danger focus:border-danger focus:ring-danger/15"
    : "border-line";
}

type InputProps = ComponentPropsWithoutRef<"input"> & {
  label?: string;
  hint?: string;
  error?: string;
  leading?: ReactNode;
};

export function Input({
  label,
  hint,
  error,
  leading,
  className,
  id: providedId,
  ...props
}: InputProps) {
  const generated = useId();
  const id = providedId ?? generated;
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined;

  return (
    <FieldShell
      id={id}
      label={label}
      hint={hint}
      error={error}
      required={props.required}
      className={props.type === "hidden" ? "hidden" : undefined}
    >
      <div className="relative">
        {leading && (
          <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-subtle">
            {leading}
          </span>
        )}
        <input
          id={id}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          {...props}
          className={cn(
            controlClass,
            stateClass(error),
            leading && "pl-9",
            className,
          )}
        />
      </div>
    </FieldShell>
  );
}

type SelectProps = ComponentPropsWithoutRef<"select"> & {
  label?: string;
  hint?: string;
  error?: string;
};

export function Select({
  label,
  hint,
  error,
  className,
  children,
  id: providedId,
  ...props
}: SelectProps) {
  const generated = useId();
  const id = providedId ?? generated;
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined;

  return (
    <FieldShell
      id={id}
      label={label}
      hint={hint}
      error={error}
      required={props.required}
    >
      <div className="relative">
        <select
          id={id}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          {...props}
          className={cn(
            controlClass,
            stateClass(error),
            "cursor-pointer appearance-none pr-9",
            className,
          )}
        >
          {children}
        </select>
        <ChevronDown
          className="pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 text-subtle"
          aria-hidden="true"
        />
      </div>
    </FieldShell>
  );
}

type TextareaProps = ComponentPropsWithoutRef<"textarea"> & {
  label?: string;
  hint?: string;
  error?: string;
};

export function Textarea({
  label,
  hint,
  error,
  className,
  id: providedId,
  ...props
}: TextareaProps) {
  const generated = useId();
  const id = providedId ?? generated;
  return (
    <FieldShell
      id={id}
      label={label}
      hint={hint}
      error={error}
      required={props.required}
    >
      <textarea
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={
          error ? `${id}-error` : hint ? `${id}-hint` : undefined
        }
        {...props}
        className={cn(
          controlClass,
          stateClass(error),
          "min-h-24 py-2.5 leading-relaxed",
          className,
        )}
      />
    </FieldShell>
  );
}

type SliderProps = Omit<ComponentPropsWithoutRef<"input">, "type"> & {
  label: string;
  hint?: string;
  valueLabel?: string;
};

export function Slider({
  label,
  hint,
  valueLabel,
  className,
  id: providedId,
  ...props
}: SliderProps) {
  const generated = useId();
  const id = providedId ?? generated;
  return (
    <FieldShell
      id={id}
      label={label}
      hint={hint}
      labelSuffix={
        valueLabel ? (
          <span className="tabular rounded-sm border border-line bg-sunken px-1.5 py-0.5 text-2xs font-semibold text-fg">
            {valueLabel}
          </span>
        ) : undefined
      }
    >
      <input
        id={id}
        type="range"
        {...props}
        className={cn("w-full", className)}
      />
    </FieldShell>
  );
}
