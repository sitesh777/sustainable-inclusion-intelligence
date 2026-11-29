import { Compass } from "lucide-react";
import Link from "next/link";
import { EmptyState } from "@/components/feedback/states";
import { ButtonLink } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-lg rounded-lg border border-line bg-surface shadow-card">
      <EmptyState
        icon={Compass}
        title="This page does not exist"
        description="The view you asked for is not part of the SII workspace. Head back to the overview to continue."
        action={
          <ButtonLink href="/" variant="primary">
            Back to overview
          </ButtonLink>
        }
      />
      <p className="border-t border-line px-6 py-3 text-center text-2xs text-subtle">
        Need the methodology?{" "}
        <Link href="/about" className="font-medium text-brand hover:underline">
          Read scope and boundaries
        </Link>
      </p>
    </div>
  );
}
