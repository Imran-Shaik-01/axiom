"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2, Play, Plug, Search, SlidersHorizontal } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ModelSettingsDialog } from "@/components/dashboard/model-settings-dialog";
import { QueryError } from "@/components/dashboard/query-error";
import { ApiError, apiPost } from "@/lib/api";
import type { ModelEntry } from "@/lib/api-types";
import {
  formatLatency,
  formatTokens,
  statusGroup,
  statusInfo,
  type StatusGroup,
} from "@/lib/model-status";
import { MODELS_KEY, PROVIDERS_KEY, useModels, useProviders } from "@/lib/queries";
import { timeAgo } from "@/lib/time";
import { cn } from "@/lib/utils";

const PAGE_SIZE = 25;
const SHOW_MORE_STEP = 50;

type StatusFilter = "all" | StatusGroup;

interface TestDto {
  ok: boolean;
  message: string;
  reply: string | null;
  latency_ms: number | null;
}

function modelKey(m: ModelEntry) {
  return `${m.providerId}/${m.modelId}`;
}

function ModelRow({
  model,
  testing,
  onTest,
  onSettings,
}: {
  model: ModelEntry;
  testing: boolean;
  onTest: () => void;
  onSettings: () => void;
}) {
  const info = statusInfo(model.testStatus);
  const tested = timeAgo(model.testedAt);
  const custom = model.settings.temperature !== null || model.settings.maxOutputTokens !== null;

  return (
    <li className="flex flex-col gap-3 py-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="min-w-0">
        <p className="truncate text-sm font-medium">{model.name}</p>
        {model.name !== model.modelId && (
          <p className="truncate font-mono text-xs text-muted-foreground">{model.modelId}</p>
        )}
        <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs text-muted-foreground">
          <Badge variant="secondary" className={cn(info.className)} title={info.hint}>
            {info.label}
          </Badge>
          {model.testLatencyMs !== null && model.testStatus === "valid" && (
            <span className={cn(model.testLatencyMs > 10_000 && "text-warning")}>
              {formatLatency(model.testLatencyMs)}
            </span>
          )}
          {model.contextWindow !== null && <span>{formatTokens(model.contextWindow)} context</span>}
          {tested && <span>tested {tested}</span>}
          {custom && <Badge variant="outline">Custom settings</Badge>}
        </div>
      </div>

      <div className="flex shrink-0 gap-2">
        <Button variant="outline" size="sm" onClick={onTest} disabled={testing}>
          {testing ? <Loader2 className="size-4 animate-spin" /> : <Play className="size-4" />}
          {testing ? "Testing…" : "Test"}
        </Button>
        <Button variant="ghost" size="sm" onClick={onSettings} aria-label={`Settings for ${model.name}`}>
          <SlidersHorizontal className="size-4" /> Settings
        </Button>
      </div>
    </li>
  );
}

export function ModelsView() {
  const modelsQuery = useModels();
  const providersQuery = useProviders();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [providerFilter, setProviderFilter] = useState("all");
  const [limits, setLimits] = useState<Record<string, number>>({});
  const [testingKey, setTestingKey] = useState<string | null>(null);
  const [editing, setEditing] = useState<ModelEntry | null>(null);

  const models = modelsQuery.data;
  const providers = providersQuery.data;

  const groups = useMemo(() => {
    if (!models || !providers) return [];
    const needle = search.trim().toLowerCase();

    return providers
      .map((provider) => {
        const all = models.filter((m) => m.providerId === provider.id);
        const matching = all.filter((m) => {
          if (statusFilter !== "all" && statusGroup(m.testStatus) !== statusFilter) return false;
          if (!needle) return true;
          return m.name.toLowerCase().includes(needle) || m.modelId.toLowerCase().includes(needle);
        });
        return { provider, total: all.length, matching };
      })
      .filter((g) => g.total > 0 && (providerFilter === "all" || g.provider.id === providerFilter));
  }, [models, providers, search, statusFilter, providerFilter]);

  if (modelsQuery.error || providersQuery.error) {
    const error = modelsQuery.error ?? providersQuery.error!;
    return (
      <QueryError
        error={error}
        onRetry={() => {
          modelsQuery.refetch();
          providersQuery.refetch();
        }}
      />
    );
  }

  if (!models || !providers) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 rounded-lg" />
        <Skeleton className="h-64 rounded-xl" />
        <Skeleton className="h-64 rounded-xl" />
      </div>
    );
  }

  async function testModel(model: ModelEntry) {
    setTestingKey(modelKey(model));
    try {
      const result = await apiPost<TestDto>("/models/test", {
        provider_id: model.providerId,
        model_id: model.modelId,
      });
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: MODELS_KEY }),
        queryClient.invalidateQueries({ queryKey: PROVIDERS_KEY }),
      ]);
      if (result.ok) {
        const speed = result.latency_ms !== null ? `${formatLatency(result.latency_ms)} · ` : "";
        toast.success(`${model.name} works`, {
          description: `${speed}“${(result.reply ?? "").trim().slice(0, 120)}”`,
        });
      } else {
        toast.error(`${model.name}: test failed`, { description: result.message });
      }
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not test the model.");
    } finally {
      setTestingKey(null);
    }
  }

  if (models.length === 0) {
    const connected = providers.some((p) => p.status !== "disconnected");
    return (
      <div className="grid min-h-[40vh] place-items-center rounded-2xl border border-dashed">
        <div className="max-w-sm px-6 text-center">
          <div className="bg-brand-gradient mx-auto mb-5 grid size-12 place-items-center rounded-xl text-white">
            <Plug className="size-6" />
          </div>
          <h2 className="text-xl font-semibold">No models yet</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            {connected
              ? "Open Providers and use Refresh models to load the models your keys can use."
              : "Connect a provider with your own API key and its models will appear here."}
          </p>
          <Button asChild className="bg-brand-gradient mt-6 text-white hover:opacity-90">
            <Link href="/dashboard/providers">Go to Providers</Link>
          </Button>
        </div>
      </div>
    );
  }

  const providersWithModels = providers.filter((p) => models.some((m) => m.providerId === p.id));
  const shown = groups.reduce((sum, g) => sum + g.matching.length, 0);

  return (
    <div className="space-y-6">
      <div className="space-y-4">
        <div className="relative max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search models"
            aria-label="Search models"
            className="pl-9"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Tabs value={providerFilter} onValueChange={setProviderFilter}>
            <TabsList className="h-auto flex-wrap">
              <TabsTrigger value="all">All providers</TabsTrigger>
              {providersWithModels.map((p) => (
                <TabsTrigger key={p.id} value={p.id}>
                  {p.name}
                </TabsTrigger>
              ))}
            </TabsList>
          </Tabs>

          <Tabs value={statusFilter} onValueChange={(v) => setStatusFilter(v as StatusFilter)}>
            <TabsList className="h-auto flex-wrap">
              <TabsTrigger value="all">All</TabsTrigger>
              <TabsTrigger value="working">Works</TabsTrigger>
              <TabsTrigger value="untested">Not tested</TabsTrigger>
              <TabsTrigger value="issues">Issues</TabsTrigger>
            </TabsList>
          </Tabs>
        </div>

        <p className="text-xs text-muted-foreground">
          Providers sometimes list models your account cannot use. Run <strong>Test</strong> to
          find out which ones work. A test sends one short message and uses a few tokens.
        </p>
      </div>

      {shown === 0 ? (
        <div className="grid min-h-[30vh] place-items-center rounded-2xl border border-dashed text-center">
          <div>
            <p className="font-medium">No models match</p>
            <p className="text-sm text-muted-foreground">Try a different search or filter.</p>
          </div>
        </div>
      ) : (
        groups
          .filter((g) => g.matching.length > 0)
          .map(({ provider, total, matching }) => {
            const limit = limits[provider.id] ?? PAGE_SIZE;
            const visible = matching.slice(0, limit);
            const working = matching.filter((m) => m.testStatus === "valid").length;

            return (
              <Card key={provider.id}>
                <CardHeader>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <CardTitle>{provider.name}</CardTitle>
                    <p className="text-xs text-muted-foreground">
                      {matching.length === total
                        ? `${total} models`
                        : `${matching.length} of ${total} models`}
                      {working > 0 && ` · ${working} verified`}
                    </p>
                  </div>
                </CardHeader>
                <CardContent>
                  <ul className="divide-y">
                    {visible.map((m) => (
                      <ModelRow
                        key={modelKey(m)}
                        model={m}
                        testing={testingKey === modelKey(m)}
                        onTest={() => testModel(m)}
                        onSettings={() => setEditing(m)}
                      />
                    ))}
                  </ul>
                  {matching.length > visible.length && (
                    <Button
                      variant="ghost"
                      size="sm"
                      className="mt-3"
                      onClick={() =>
                        setLimits((prev) => ({
                          ...prev,
                          [provider.id]: (prev[provider.id] ?? PAGE_SIZE) + SHOW_MORE_STEP,
                        }))
                      }
                    >
                      Show {Math.min(SHOW_MORE_STEP, matching.length - visible.length)} more
                    </Button>
                  )}
                </CardContent>
              </Card>
            );
          })
      )}

      {/* A new key each time it opens, so the form starts from the saved values. */}
      <ModelSettingsDialog
        key={editing ? modelKey(editing) : "closed"}
        model={editing}
        onClose={() => setEditing(null)}
      />
    </div>
  );
}
