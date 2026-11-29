"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Check } from "lucide-react";
import Link from "next/link";
import {
  type ReactNode,
  useCallback,
  useEffect,
  useId,
  useRef,
  useState,
} from "react";
import { cn } from "@/lib/cn";
import { EASE } from "@/lib/motion";

export type DropdownItem = {
  key: string;
  label: string;
  icon?: ReactNode;
  hint?: string;
  onSelect?: () => void;
  href?: string;
  checked?: boolean;
  tone?: "default" | "danger";
};

export type DropdownEntry = DropdownItem | "separator";

/* Dropdown --------------------------------------------------------------- */

export function Dropdown({
  trigger,
  triggerLabel,
  items,
  align = "end",
  className,
  triggerClassName,
}: {
  trigger: ReactNode;
  triggerLabel: string;
  items: DropdownEntry[];
  align?: "start" | "end";
  className?: string;
  triggerClassName?: string;
}) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const reduced = useReducedMotion();
  const menuId = useId();

  const close = useCallback((refocus = true) => {
    setOpen(false);
    if (refocus) triggerRef.current?.focus();
  }, []);

  useEffect(() => {
    if (!open) return;

    function onPointerDown(event: PointerEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }

    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        close();
        return;
      }
      if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
      const node = menuRef.current;
      if (!node) return;
      const menuItems = Array.from(
        node.querySelectorAll<HTMLElement>('[role^="menuitem"]'),
      );
      if (menuItems.length === 0) return;
      event.preventDefault();
      const index = menuItems.indexOf(document.activeElement as HTMLElement);
      const next =
        event.key === "ArrowDown"
          ? menuItems[(index + 1) % menuItems.length]
          : menuItems[(index - 1 + menuItems.length) % menuItems.length];
      (index === -1 ? menuItems[0] : next).focus();
    }

    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    menuRef.current
      ?.querySelector<HTMLElement>('[role^="menuitem"]')
      ?.focus({ preventScroll: true });

    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open, close]);

  const entries = items.map((item, index) => ({
    id: item === "separator" ? `separator-${index}` : item.key,
    item,
  }));

  return (
    <div ref={containerRef} className={cn("relative", className)}>
      <button
        ref={triggerRef}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        aria-label={triggerLabel}
        onClick={() => setOpen((value) => !value)}
        className={cn(
          "inline-flex size-10 items-center justify-center gap-2 rounded-md border border-line bg-surface text-muted shadow-xs transition-colors duration-150",
          "hover:border-line-strong hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
          triggerClassName,
        )}
      >
        {trigger}
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            ref={menuRef}
            id={menuId}
            initial={
              reduced ? { opacity: 0 } : { opacity: 0, scale: 0.96, y: -4 }
            }
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: -2 }}
            transition={{ duration: reduced ? 0 : 0.16, ease: EASE }}
            style={{
              transformOrigin: align === "end" ? "top right" : "top left",
            }}
            className={cn(
              "absolute top-full z-[60] mt-2",
              align === "end" ? "right-0" : "left-0",
            )}
          >
            <div
              role="menu"
              aria-label={triggerLabel}
              className="min-w-52 overflow-hidden rounded-lg border border-line bg-raised p-1 shadow-pop"
            >
              {entries.map(({ id, item }) => {
                if (item === "separator") {
                  return (
                    <hr
                      key={id}
                      className="my-1 border-0 border-t border-line"
                    />
                  );
                }

                const shared =
                  "flex w-full items-center gap-2.5 rounded-sm px-2.5 py-2 text-left text-xs transition-colors duration-100 focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand";
                const tone =
                  item.tone === "danger"
                    ? "text-danger hover:bg-danger-soft"
                    : "text-fg hover:bg-sunken";
                const content = (
                  <>
                    {item.icon}
                    <span className="flex-1">{item.label}</span>
                    {item.checked ? (
                      <Check
                        className="size-3.5 text-brand"
                        aria-hidden="true"
                      />
                    ) : (
                      item.hint && (
                        <span className="text-2xs text-subtle">
                          {item.hint}
                        </span>
                      )
                    )}
                  </>
                );

                if (item.href) {
                  return (
                    <li key={id}>
                      <Link
                        href={item.href}
                        role="menuitem"
                        onClick={() => setOpen(false)}
                        className={cn(shared, tone)}
                      >
                        {content}
                      </Link>
                    </li>
                  );
                }

                if (item.checked !== undefined) {
                  return (
                    <li key={id}>
                      <button
                        type="button"
                        role="menuitemradio"
                        aria-checked={item.checked}
                        onClick={() => {
                          item.onSelect?.();
                          close(false);
                        }}
                        className={cn(shared, tone)}
                      >
                        {content}
                      </button>
                    </li>
                  );
                }

                return (
                  <li key={id}>
                    <button
                      type="button"
                      role="menuitem"
                      onClick={() => {
                        item.onSelect?.();
                        close(false);
                      }}
                      className={cn(shared, tone)}
                    >
                      {content}
                    </button>
                  </li>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* Tooltip ---------------------------------------------------------------- */

export function Tooltip({
  content,
  children,
  side = "top",
  className,
}: {
  content: string;
  children: ReactNode;
  side?: "top" | "bottom";
  className?: string;
}) {
  return (
    <span className={cn("group relative inline-flex", className)}>
      {children}
      <span
        role="tooltip"
        className={cn(
          "pointer-events-none absolute left-1/2 z-[60] w-max max-w-56 -translate-x-1/2 rounded-sm bg-fg px-2 py-1 text-2xs font-medium text-inverted opacity-0 shadow-pop transition-[opacity,transform] duration-150",
          "group-hover:opacity-100 group-focus-within:opacity-100",
          side === "top"
            ? "bottom-full mb-2 translate-y-1 group-hover:translate-y-0"
            : "top-full mt-2 -translate-y-1 group-hover:translate-y-0",
        )}
      >
        {content}
      </span>
    </span>
  );
}
