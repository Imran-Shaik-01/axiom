"use client";

import { useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, ArrowRightLeft, BellOff, CheckCheck, Info, XCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { QueryError } from "@/components/dashboard/query-error";
import { useAlerts } from "@/lib/queries";
import type { AlertItem, AlertSeverity } from "@/lib/api-types";
import { cn } from "@/lib/utils";

const config: Record<AlertSeverity, { icon: typeof Info; style: string }> = {
  warning: { icon: AlertTriangle, style: "bg-warning/15 text-warning" },
  error: { icon: XCircle, style: "bg-destructive/15 text-destructive" },
  fallback: { icon: ArrowRightLeft, style: "bg-primary/15 text-primary" },
  info: { icon: Info, style: "bg-success/15 text-success" },
};

// Starts from the data loaded from the API. "Mark read" only changes local
// state for now; saving it on the server comes in a later phase.
function AlertsView({ initial }: { initial: AlertItem[] }) {
  const [alerts, setAlerts] = useState<AlertItem[]>(initial);
  const [filter, setFilter] = useState("all");

  const unread = alerts.filter((a) => !a.read).length;
  const visible = alerts.filter((a) => filter === "all" || a.severity === filter);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Tabs value={filter} onValueChange={setFilter}>
          <TabsList>
            <TabsTrigger value="all">All</TabsTrigger>
            <TabsTrigger value="warning">Warnings</TabsTrigger>
            <TabsTrigger value="error">Errors</TabsTrigger>
            <TabsTrigger value="fallback">Fallbacks</TabsTrigger>
          </TabsList>
        </Tabs>

        <Button
          variant="outline"
          disabled={unread === 0}
          onClick={() => {
            setAlerts((prev) => prev.map((a) => ({ ...a, read: true })));
            toast.success("All alerts marked as read");
          }}
        >
          <CheckCheck className="size-4" /> Mark all read
          {unread > 0 && <Badge className="ml-1">{unread}</Badge>}
        </Button>
      </div>

      {visible.length === 0 ? (
        <div className="grid min-h-[40vh] place-items-center rounded-2xl border border-dashed text-center">
          <div>
            <BellOff className="mx-auto mb-3 size-8 text-muted-foreground" />
            <p className="font-medium">No alerts here</p>
            <p className="text-sm text-muted-foreground">You&apos;re all caught up.</p>
          </div>
        </div>
      ) : (
        <ul className="space-y-3">
          {visible.map((a) => {
            const { icon: Icon, style } = config[a.severity];
            return (
              <li
                key={a.id}
                className={cn(
                  "flex items-start gap-4 rounded-xl border bg-card p-4 transition-colors",
                  !a.read && "border-primary/30 bg-primary/5"
                )}
              >
                <span className={cn("grid size-10 shrink-0 place-items-center rounded-lg", style)}>
                  <Icon className="size-5" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-semibold">{a.title}</p>
                    {!a.read && <span className="size-2 rounded-full bg-primary" />}
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">{a.detail}</p>
                  <div className="mt-2 flex items-center gap-2 text-xs text-muted-foreground">
                    <Badge variant="outline">{a.provider}</Badge>
                    <span>{a.time}</span>
                  </div>
                </div>
                {!a.read && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() =>
                      setAlerts((prev) =>
                        prev.map((x) => (x.id === a.id ? { ...x, read: true } : x))
                      )
                    }
                  >
                    Mark read
                  </Button>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

export function AlertsList() {
  const query = useAlerts();

  if (query.error) {
    return <QueryError error={query.error} onRetry={() => query.refetch()} />;
  }

  if (!query.data) {
    return (
      <div className="space-y-5">
        <Skeleton className="h-10 w-80 rounded-lg" />
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  return <AlertsView initial={query.data.alerts} />;
}
