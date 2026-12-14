import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api";
import type {
  ActivityItem,
  AlertItem,
  AlertsResult,
  BreakdownRow,
  ConnectionStatus,
  ModelEntry,
  Overview,
  Provider,
  ProviderHealthItem,
  Stat,
  Usage,
} from "@/lib/api-types";

/* ---- Raw shapes returned by the backend (snake_case) ---- */

interface OverviewDto {
  stats: Stat[];
  provider_health: ProviderHealthItem[];
  recent_activity: ActivityItem[];
}

interface UsageDto {
  days: number;
  providers: { key: string; name: string }[];
  points: { date: string; values: Record<string, number> }[];
  breakdown: BreakdownRow[];
}

export interface ProviderDto {
  id: string;
  name: string;
  description: string;
  models: string[];
  key_url: string;
  key_placeholder: string;
  status: ConnectionStatus;
  key_hint: string | null;
  last_checked_at: string | null;
  instructions?: string[];
  model_count?: number;
}

export interface ModelDto {
  provider_id: string;
  model_id: string;
  name: string;
  context_window: number | null;
  max_output_tokens: number | null;
  refreshed_at: string | null;
  test_status: string | null;
  tested_at: string | null;
  test_latency_ms: number | null;
  settings: { temperature: number | null; max_output_tokens: number | null };
}

interface AlertsDto {
  alerts: AlertItem[];
  unread_count: number;
}

export function mapProvider(p: ProviderDto): Provider {
  return {
    id: p.id,
    name: p.name,
    description: p.description,
    models: p.models,
    keyUrl: p.key_url,
    placeholder: p.key_placeholder,
    status: p.status,
    keyHint: p.key_hint,
    lastCheckedAt: p.last_checked_at,
    instructions: p.instructions ?? [],
    modelCount: p.model_count ?? 0,
  };
}

export function mapModel(m: ModelDto): ModelEntry {
  return {
    providerId: m.provider_id,
    modelId: m.model_id,
    name: m.name,
    contextWindow: m.context_window,
    maxOutputTokens: m.max_output_tokens,
    refreshedAt: m.refreshed_at,
    testStatus: m.test_status,
    testedAt: m.tested_at,
    testLatencyMs: m.test_latency_ms,
    settings: {
      temperature: m.settings?.temperature ?? null,
      maxOutputTokens: m.settings?.max_output_tokens ?? null,
    },
  };
}

export const PROVIDERS_KEY = ["providers"] as const;
export const MODELS_KEY = ["models"] as const;

/* ---- Hooks ---- */

export function useOverview() {
  return useQuery({
    queryKey: ["overview"],
    queryFn: async (): Promise<Overview> => {
      const dto = await apiGet<OverviewDto>("/overview");
      return {
        stats: dto.stats,
        providerHealth: dto.provider_health,
        recentActivity: dto.recent_activity,
      };
    },
  });
}

export function useUsage(days: number) {
  return useQuery({
    queryKey: ["usage", days],
    // Keep showing the previous range while the next one loads
    placeholderData: keepPreviousData,
    queryFn: async (): Promise<Usage> => {
      const dto = await apiGet<UsageDto>("/usage", { days });
      return {
        days: dto.days,
        providers: dto.providers,
        chart: dto.points.map((p) => ({ date: p.date, ...p.values })),
        breakdown: dto.breakdown,
      };
    },
  });
}

export function useProviders() {
  return useQuery({
    queryKey: PROVIDERS_KEY,
    queryFn: async (): Promise<Provider[]> => {
      const dto = await apiGet<ProviderDto[]>("/providers");
      return dto.map(mapProvider);
    },
  });
}

export function useModels() {
  return useQuery({
    queryKey: MODELS_KEY,
    queryFn: async (): Promise<ModelEntry[]> => {
      const dto = await apiGet<ModelDto[]>("/models");
      return dto.map(mapModel);
    },
  });
}

export function useAlerts() {
  return useQuery({
    queryKey: ["alerts"],
    queryFn: async (): Promise<AlertsResult> => {
      const dto = await apiGet<AlertsDto>("/alerts");
      return { alerts: dto.alerts, unreadCount: dto.unread_count };
    },
  });
}
