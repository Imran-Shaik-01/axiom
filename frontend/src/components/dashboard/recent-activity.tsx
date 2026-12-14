import { AlertTriangle, ArrowRightLeft, CheckCircle2, XCircle } from "lucide-react";
import type { ActivityItem, ActivityType } from "@/lib/api-types";
import { cn } from "@/lib/utils";

const config: Record<ActivityType, { icon: typeof CheckCircle2; style: string }> = {
  fallback: { icon: ArrowRightLeft, style: "bg-primary/15 text-primary" },
  warning: { icon: AlertTriangle, style: "bg-warning/15 text-warning" },
  connected: { icon: CheckCircle2, style: "bg-success/15 text-success" },
  error: { icon: XCircle, style: "bg-destructive/15 text-destructive" },
};

export function RecentActivity({ items }: { items: ActivityItem[] }) {
  return (
    <ul className="divide-y">
      {items.map((item) => {
        const { icon: Icon, style } = config[item.type];
        return (
          <li key={item.id} className="flex items-start gap-4 py-4 first:pt-0 last:pb-0">
            <span className={cn("grid size-9 shrink-0 place-items-center rounded-lg", style)}>
              <Icon className="size-4" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium">{item.title}</p>
              <p className="truncate text-sm text-muted-foreground">{item.detail}</p>
            </div>
            <span className="shrink-0 text-xs text-muted-foreground">{item.time}</span>
          </li>
        );
      })}
    </ul>
  );
}
