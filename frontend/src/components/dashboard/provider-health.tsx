import type { ProviderHealthItem } from "@/lib/api-types";
import { UsageBar } from "@/components/dashboard/usage-bar";

export function ProviderHealth({ items }: { items: ProviderHealthItem[] }) {
  return (
    <div className="space-y-5">
      {items.map((p) => (
        <div key={p.name}>
          <div className="mb-2 flex items-center justify-between text-sm">
            <span className="font-medium">{p.name}</span>
            <span className="text-xs text-muted-foreground">
              {p.used}% · {p.label}
            </span>
          </div>
          <UsageBar value={p.used} status={p.status} />
        </div>
      ))}
    </div>
  );
}
