"use client";

import { AlertTriangle, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function GlobalError({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div
      role="alert"
      className="mx-auto flex max-w-md flex-col items-start gap-3 rounded-lg border border-line bg-surface p-6 shadow-card"
    >
      <span className="grid size-10 place-items-center rounded-md border border-danger/25 bg-danger-soft text-danger">
        <AlertTriangle className="size-5" aria-hidden="true" />
      </span>
      <h1 className="text-lg font-semibold text-fg">
        This view could not be loaded
      </h1>
      <p className="text-sm leading-relaxed text-muted">
        Try loading the page again. Assessment inputs are never saved, so
        nothing has been lost on the server.
      </p>
      <Button onClick={reset} icon={<RotateCcw className="size-4" />}>
        Retry page
      </Button>
    </div>
  );
}
