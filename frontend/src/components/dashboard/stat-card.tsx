import type { LucideIcon } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

export function StatCard({
  label,
  value,
  change,
  positive,
  icon: Icon,
}: {
  label: string;
  value: string;
  change: string;
  positive: boolean;
  icon: LucideIcon;
}) {
  return (
    <Card className="transition-colors hover:border-primary/40">
      <CardContent className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm text-muted-foreground">{label}</p>
          <p className="mt-2 font-heading text-3xl font-bold">{value}</p>
          <p className={cn("mt-1 text-xs", positive ? "text-success" : "text-warning")}>
            {change}
          </p>
        </div>
        <div className="bg-brand-gradient grid size-10 shrink-0 place-items-center rounded-xl text-white">
          <Icon className="size-5" />
        </div>
      </CardContent>
    </Card>
  );
}
