import { RefreshCcw, ServerCrash } from "lucide-react";
import { Button } from "@/components/ui/button";

export function QueryError({
  error,
  onRetry,
}: {
  error: Error;
  onRetry: () => void;
}) {
  return (
    <div className="grid min-h-[50vh] place-items-center rounded-2xl border border-dashed">
      <div className="max-w-sm px-6 text-center">
        <div className="mx-auto mb-5 grid size-12 place-items-center rounded-xl bg-destructive/15 text-destructive">
          <ServerCrash className="size-6" />
        </div>
        <h2 className="text-xl font-semibold">Something went wrong</h2>
        <p className="mt-2 text-sm text-muted-foreground">{error.message}</p>
        <Button variant="outline" className="mt-6" onClick={onRetry}>
          <RefreshCcw className="size-4" /> Try again
        </Button>
      </div>
    </div>
  );
}
