"use client";

import { Activity, KeyRound, MessageSquare, RefreshCcw } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { StatCard } from "@/components/dashboard/stat-card";
import { UsageChart } from "@/components/dashboard/usage-chart";
import { ProviderHealth } from "@/components/dashboard/provider-health";
import { RecentActivity } from "@/components/dashboard/recent-activity";
import { QueryError } from "@/components/dashboard/query-error";
import { useAuth } from "@/components/auth/auth-provider";
import { useOverview, useUsage } from "@/lib/queries";

const icons = [Activity, KeyRound, RefreshCcw, MessageSquare];

function OverviewSkeleton() {
  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-32 rounded-xl" />
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-3">
        <Skeleton className="h-[420px] rounded-xl lg:col-span-2" />
        <Skeleton className="h-[420px] rounded-xl" />
      </div>
      <Skeleton className="h-72 rounded-xl" />
    </>
  );
}

export function OverviewView() {
  const { firstName } = useAuth();
  const overviewQuery = useOverview();
  const usageQuery = useUsage(7);

  const error = overviewQuery.error ?? usageQuery.error;
  const overview = overviewQuery.data;
  const usage = usageQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Welcome back{firstName ? `, ${firstName}` : ""}</h2>
        <p className="text-sm text-muted-foreground">
          Here&apos;s how your AI providers are doing today.
        </p>
      </div>

      {error ? (
        <QueryError
          error={error}
          onRetry={() => {
            overviewQuery.refetch();
            usageQuery.refetch();
          }}
        />
      ) : !overview || !usage ? (
        <OverviewSkeleton />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {overview.stats.map((s, i) => (
              <StatCard key={s.label} {...s} icon={icons[i % icons.length]} />
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Token usage</CardTitle>
                <CardDescription>
                  Last 7 days, by provider (thousands of tokens)
                </CardDescription>
              </CardHeader>
              <CardContent>
                <UsageChart data={usage.chart} variant="area" />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Provider health</CardTitle>
                <CardDescription>Current quota usage</CardDescription>
              </CardHeader>
              <CardContent>
                <ProviderHealth items={overview.providerHealth} />
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Recent activity</CardTitle>
              <CardDescription>Fallbacks, warnings and connection events</CardDescription>
            </CardHeader>
            <CardContent>
              <RecentActivity items={overview.recentActivity} />
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
