"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { X } from "lucide-react";
import {
  type ReactNode,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { createPortal } from "react-dom";
import { cn } from "@/lib/cn";
import { drawerMotion, overlayMotion, panelMotion } from "@/lib/motion";

const FOCUSABLE =
  'a[href],button:not([disabled]),textarea:not([disabled]),input:not([disabled]),select:not([disabled]),[tabindex]:not([tabindex="-1"])';

/* Shared overlay plumbing: portal, scroll lock, focus trap, Escape. ------- */
function useOverlay<T extends HTMLElement = HTMLDivElement>(
  open: boolean,
  onClose: () => void,
) {
  const ref = useRef<T | null>(null);
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  const close = useCallback(() => onClose(), [onClose]);

  useEffect(() => {
    if (!open) return;
    const previouslyFocused = document.activeElement as HTMLElement | null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const node = ref.current;
    const first = node?.querySelector<HTMLElement>(FOCUSABLE);
    (first ?? node)?.focus({ preventScroll: true });

    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        close();
        return;
      }
      if (event.key !== "Tab" || !node) return;
      const items = Array.from(
        node.querySelectorAll<HTMLElement>(FOCUSABLE),
      ).filter((el) => el.offsetParent !== null || el === node);
      if (items.length === 0) return;
      const firstItem = items[0];
      const lastItem = items[items.length - 1];
      if (!event.shiftKey && document.activeElement === lastItem) {
        event.preventDefault();
        firstItem.focus();
      } else if (event.shiftKey && document.activeElement === firstItem) {
        event.preventDefault();
        lastItem.focus();
      }
    }

    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.body.style.overflow = previousOverflow;
      previouslyFocused?.focus({ preventScroll: true });
    };
  }, [open, close]);

  return { ref, mounted };
}

function Portal({ children }: { children: ReactNode }) {
  if (typeof document === "undefined") return null;
  return createPortal(children, document.body);
}

/* Modal ------------------------------------------------------------------ */

const modalSizes = {
  sm: "max-w-sm",
  md: "max-w-lg",
  lg: "max-w-2xl",
  xl: "max-w-4xl",
} as const;

export function Modal({
  open,
  onClose,
  title,
  description,
  children,
  footer,
  size = "md",
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children?: ReactNode;
  footer?: ReactNode;
  size?: keyof typeof modalSizes;
}) {
  const { ref, mounted } = useOverlay(open, onClose);
  const reduced = useReducedMotion();
  if (!mounted) return null;

  return (
    <Portal>
      <AnimatePresence>
        {open && (
          <div className="fixed inset-0 z-[70] flex items-end justify-center p-0 sm:items-center sm:p-6">
            <motion.div
              variants={overlayMotion}
              initial="hidden"
              animate="show"
              exit="exit"
              onClick={onClose}
              className="absolute inset-0 bg-overlay backdrop-blur-sm"
              aria-hidden="true"
            />
            <motion.div
              ref={ref}
              role="dialog"
              aria-modal="true"
              aria-label={title}
              tabIndex={-1}
              variants={reduced ? undefined : panelMotion}
              initial={reduced ? undefined : "hidden"}
              animate={reduced ? undefined : "show"}
              exit={reduced ? undefined : "exit"}
              className={cn(
                "relative z-10 w-full overflow-hidden rounded-t-xl border border-line bg-surface shadow-pop sm:rounded-xl",
                modalSizes[size],
              )}
            >
              <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
                <div>
                  <h2 className="text-base font-semibold text-fg">{title}</h2>
                  {description && (
                    <p className="mt-1 text-xs leading-relaxed text-muted">
                      {description}
                    </p>
                  )}
                </div>
                <button
                  type="button"
                  onClick={onClose}
                  aria-label="Close dialog"
                  className="-mr-1 -mt-0.5 grid size-9 shrink-0 place-items-center rounded-md text-subtle transition-colors hover:bg-sunken hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                >
                  <X className="size-4" />
                </button>
              </div>
              {children && <div className="p-5">{children}</div>}
              {footer && (
                <div className="flex flex-wrap justify-end gap-2 border-t border-line bg-sunken/40 px-5 py-3.5">
                  {footer}
                </div>
              )}
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </Portal>
  );
}

/* Drawer ----------------------------------------------------------------- */

export function Drawer({
  open,
  onClose,
  title,
  side = "left",
  children,
  hideHeader,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  side?: "left" | "right";
  children: ReactNode;
  hideHeader?: boolean;
}) {
  const { ref, mounted } = useOverlay(open, onClose);
  const reduced = useReducedMotion();
  if (!mounted) return null;

  return (
    <Portal>
      <AnimatePresence>
        {open && (
          <div className="fixed inset-0 z-[70]">
            <motion.div
              variants={overlayMotion}
              initial="hidden"
              animate="show"
              exit="exit"
              onClick={onClose}
              className="absolute inset-0 bg-overlay backdrop-blur-sm"
              aria-hidden="true"
            />
            <motion.aside
              ref={ref}
              role="dialog"
              aria-modal="true"
              aria-label={title}
              tabIndex={-1}
              variants={reduced ? undefined : drawerMotion}
              initial={reduced ? undefined : "hidden"}
              animate={reduced ? undefined : "show"}
              exit={reduced ? undefined : "exit"}
              className={cn(
                "absolute inset-y-0 z-10 flex w-[min(88vw,320px)] flex-col bg-surface shadow-pop",
                side === "left"
                  ? "left-0 border-r border-line"
                  : "right-0 border-l border-line",
              )}
            >
              {hideHeader ? (
                <div className="flex justify-end p-3">
                  <button
                    type="button"
                    onClick={onClose}
                    aria-label="Close panel"
                    className="grid size-10 place-items-center rounded-md text-subtle transition-colors hover:bg-sunken hover:text-fg"
                  >
                    <X className="size-4.5" />
                  </button>
                </div>
              ) : (
                <div className="flex items-center justify-between border-b border-line px-4 py-3">
                  <h2 className="text-sm font-semibold text-fg">{title}</h2>
                  <button
                    type="button"
                    onClick={onClose}
                    aria-label="Close panel"
                    className="grid size-9 place-items-center rounded-md text-subtle transition-colors hover:bg-sunken hover:text-fg"
                  >
                    <X className="size-4" />
                  </button>
                </div>
              )}
              <div className="flex-1 overflow-y-auto">{children}</div>
            </motion.aside>
          </div>
        )}
      </AnimatePresence>
    </Portal>
  );
}
