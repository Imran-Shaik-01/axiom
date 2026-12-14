import type { ProviderStatus } from "@/lib/mock-data";
import { cn } from "@/lib/utils";

const color: Record<ProviderStatus, string> = {
  healthy: "bg-success",
  warning: "bg-warning",
  limited: "bg-destructive",
};

export function UsageBar({
  value,
  status,
  className,
}: {
  value: number;
  status: ProviderStatus;
  className?: string;
}) {
  return (
    <div className={cn("h-2 overflow-hidden rounded-full bg-muted", className)}>
      <div
        className={cn("h-full rounded-full transition-all", color[status])}
        style={{ width: `${value}%` }}
      />
    </div>
  );
}
