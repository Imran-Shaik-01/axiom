"use client";

import { useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  CheckCircle2,
  Cpu,
  KeyRound,
  Loader2,
  Plug,
  RefreshCcw,
  Unplug,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { ConnectDialog } from "@/components/dashboard/connect-dialog";
import { QueryError } from "@/components/dashboard/query-error";
import { ApiError, apiDelete, apiPost } from "@/lib/api";
import type { ConnectionStatus, Provider } from "@/lib/api-types";
import { MODELS_KEY, PROVIDERS_KEY, useProviders } from "@/lib/queries";
import { timeAgo } from "@/lib/time";
import { cn } from "@/lib/utils";

const statusBadge: Record<ConnectionStatus, { label: string; className: string }> = {
  connected: { label: "Connected", className: "bg-success/15 text-success" },
  invalid: { label: "Needs attention", className: "bg-destructive/15 text-destructive" },
  disconnected: { label: "Not connected", className: "text-muted-foreground" },
};

interface TestResponse {
  ok: boolean;
  check_status: string;
  message: string;
}

interface RefreshResponse {
  count: number;
}

export function ProvidersManager() {
  const query = useProviders();
  const queryClient = useQueryClient();

  const [connecting, setConnecting] = useState<Provider | null>(null);
  const [disconnecting, setDisconnecting] = useState<Provider | null>(null);
  const [removing, setRemoving] = useState(false);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [refreshingId, setRefreshingId] = useState<string | null>(null);

  if (query.error) {
    return <QueryError error={query.error} onRetry={() => query.refetch()} />;
  }

  if (!query.data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-16 rounded-xl" />
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-80 rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  const providers = query.data;
  const connectedCount = providers.filter((p) => p.status === "connected").length;

  function refreshAll() {
    return Promise.all([
      queryClient.invalidateQueries({ queryKey: PROVIDERS_KEY }),
      queryClient.invalidateQueries({ queryKey: MODELS_KEY }),
    ]);
  }

  async function testKey(provider: Provider) {
    setTestingId(provider.id);
    try {
      const result = await apiPost<TestResponse>(`/providers/${provider.id}/key/test`);
      await queryClient.invalidateQueries({ queryKey: PROVIDERS_KEY });
      if (result.ok) {
        toast.success(`${provider.name} is working`, { description: result.message });
      } else {
        toast.error(`${provider.name}: connection test failed`, { description: result.message });
      }
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not test the connection.");
    } finally {
      setTestingId(null);
    }
  }

  async function refreshModels(provider: Provider) {
    setRefreshingId(provider.id);
    try {
      const result = await apiPost<RefreshResponse>(`/providers/${provider.id}/models/refresh`);
      await refreshAll();
      toast.success(`${provider.name}: ${result.count} models loaded`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not refresh the models.");
    } finally {
      setRefreshingId(null);
    }
  }

  async function confirmDisconnect() {
    if (!disconnecting) return;
    setRemoving(true);
    try {
      await apiDelete(`/providers/${disconnecting.id}/key`);
      await refreshAll();
      toast.success(`${disconnecting.name} disconnected`, {
        description: "Your saved key and its models were deleted.",
      });
      setDisconnecting(null);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not disconnect the provider.");
    } finally {
      setRemoving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border bg-card px-5 py-4">
        <CheckCircle2 className="size-5 text-success" />
        <p className="text-sm">
          <span className="font-semibold">
            {connectedCount} of {providers.length}
          </span>{" "}
          providers connected
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {providers.map((p) => {
          const hasKey = p.status !== "disconnected";
          const badge = statusBadge[p.status];
          const checked = timeAgo(p.lastCheckedAt);
          const testing = testingId === p.id;
          const refreshing = refreshingId === p.id;

          return (
            <Card key={p.id} className="flex flex-col transition-colors hover:border-primary/40">
              <CardHeader>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <span className="bg-brand-gradient grid size-10 place-items-center rounded-xl font-heading text-lg font-bold text-white">
                      {p.name[0]}
                    </span>
                    <CardTitle>{p.name}</CardTitle>
                  </div>
                  <Badge variant="secondary" className={cn(badge.className)}>
                    {badge.label}
                  </Badge>
                </div>
                <CardDescription className="pt-2">{p.description}</CardDescription>
              </CardHeader>

              <CardContent className="mt-auto space-y-4">
                <div className="flex flex-wrap gap-2">
                  {p.models.map((m) => (
                    <Badge key={m} variant="outline">
                      {m}
                    </Badge>
                  ))}
                </div>

                {hasKey && (
                  <div className="space-y-1 rounded-lg bg-muted/50 px-3 py-2 text-sm">
                    <p className="flex items-center justify-between gap-2">
                      <span className="text-muted-foreground">Saved key</span>
                      <span className="font-mono">{p.keyHint ?? "••••"}</span>
                    </p>
                    <p className="flex items-center justify-between gap-2">
                      <span className="text-muted-foreground">Models available</span>
                      <span className="font-medium">{p.modelCount}</span>
                    </p>
                    {checked && (
                      <p className="text-xs text-muted-foreground">Last checked {checked}</p>
                    )}
                    {p.status === "invalid" && (
                      <p className="text-xs text-destructive">
                        {p.name} rejected this key on the last check. Update it or test again.
                      </p>
                    )}
                  </div>
                )}

                <div className="flex flex-wrap gap-2">
                  {hasKey ? (
                    <>
                      <Button variant="outline" size="sm" onClick={() => setConnecting(p)}>
                        <KeyRound className="size-4" /> Update key
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => testKey(p)}
                        disabled={testing}
                      >
                        {testing ? (
                          <Loader2 className="size-4 animate-spin" />
                        ) : (
                          <RefreshCcw className="size-4" />
                        )}
                        Test
                      </Button>
                      <Button variant="ghost" size="sm" onClick={() => setDisconnecting(p)}>
                        <Unplug className="size-4" /> Disconnect
                      </Button>
                    </>
                  ) : (
                    <Button
                      className="bg-brand-gradient w-full text-white hover:opacity-90"
                      onClick={() => setConnecting(p)}
                    >
                      <Plug className="size-4" /> Connect
                    </Button>
                  )}
                </div>

                {hasKey && (
                  <div className="flex flex-wrap gap-2 border-t pt-4">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => refreshModels(p)}
                      disabled={refreshing}
                    >
                      {refreshing ? (
                        <Loader2 className="size-4 animate-spin" />
                      ) : (
                        <RefreshCcw className="size-4" />
                      )}
                      Refresh models
                    </Button>
                    <Button variant="ghost" size="sm" asChild>
                      <Link href="/dashboard/models">
                        <Cpu className="size-4" /> View models
                      </Link>
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* A new key each time it opens, so the typed key never carries over. */}
      <ConnectDialog
        key={connecting?.id ?? "closed"}
        provider={connecting}
        onClose={() => setConnecting(null)}
      />

      <Dialog
        open={disconnecting !== null}
        onOpenChange={(open) => !open && !removing && setDisconnecting(null)}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Disconnect {disconnecting?.name}?</DialogTitle>
            <DialogDescription>
              Your saved {disconnecting?.name} key, its model list and your saved model settings will
              be permanently deleted from Axiom. You can connect it again any time with a key.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDisconnecting(null)} disabled={removing}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={confirmDisconnect} disabled={removing}>
              {removing && <Loader2 className="size-4 animate-spin" />}
              Disconnect
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
