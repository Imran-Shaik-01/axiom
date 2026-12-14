import { Loader2 } from "lucide-react";

export function AuthLoader() {
  return (
    <div className="grid min-h-[50vh] flex-1 place-items-center" role="status" aria-label="Loading">
      <Loader2 className="size-6 animate-spin text-muted-foreground" />
    </div>
  );
}
