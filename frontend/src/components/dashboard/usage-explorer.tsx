"use client";

import { useState } from "react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { UsageChart } from "@/components/dashboard/usage-chart";
import { UsageBar } from "@/components/dashboard/usage-bar";
import { QueryError } from "@/components/dashboard/query-error";
import { useUsage } from "@/lib/queries";
import { cn } from "@/lib/utils";

export function UsageExplorer() {
  const [range, setRange] = useState("7");
  const query = useUsage(Number(range));

  if (query.error) {
    return <QueryError error={query.error} onRetry={() => query.refetch()} />;
  }

  const usage = query.data;

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader className="flex flex-row items-start justify-between gap-4">
          <div>
            <CardTitle>Token consumption</CardTitle>
            <CardDescription>Stacked by provider (thousands of tokens)</CardDescription>
          </div>
          <Tabs value={range} onValueChange={setRange}>
            <TabsList>
              <TabsTrigger value="7">7 days</TabsTrigger>
              <TabsTrigger value="30">30 days</TabsTrigger>
            </TabsList>
          </Tabs>
        </CardHeader>
        <CardContent>
          {usage ? (
            <div className={cn("transition-opacity", query.isPlaceholderData && "opacity-50")}>
              <UsageChart data={usage.chart} variant="bar" height={340} />
            </div>
          ) : (
            <Skeleton className="h-[340px] rounded-xl" />
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Provider breakdown</CardTitle>
          <CardDescription>Today&apos;s usage per connected key</CardDescription>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          {usage ? (
            <table className="w-full min-w-[560px] text-sm">
              <thead>
                <tr className="border-b text-left text-xs uppercase tracking-wider text-muted-foreground">
                  <th className="pb-3 font-medium">Provider</th>
                  <th className="pb-3 font-medium">Tokens</th>
                  <th className="pb-3 font-medium">Requests</th>
                  <th className="pb-3 font-medium">Quota used</th>
                  <th className="pb-3 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {usage.breakdown.map((p) => (
                  <tr key={p.name}>
                    <td className="py-4 font-medium">{p.name}</td>
                    <td className="py-4">{p.tokens}</td>
                    <td className="py-4">{p.requests}</td>
                    <td className="py-4">
                      <div className="flex items-center gap-3">
                        <UsageBar value={p.used} status={p.status} className="w-28" />
                        <span className="text-xs text-muted-foreground">{p.used}%</span>
                      </div>
                    </td>
                    <td className="py-4">
                      <Badge
                        variant="secondary"
                        className={
                          p.status === "healthy"
                            ? "bg-success/15 text-success"
                            : p.status === "warning"
                              ? "bg-warning/15 text-warning"
                              : "bg-destructive/15 text-destructive"
                        }
                      >
                        {p.label}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <Skeleton className="h-64 rounded-xl" />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
