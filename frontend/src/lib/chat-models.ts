import { useMemo } from "react";
import { useModels, useProviders } from "@/lib/queries";

/** A model the user can pick in the chat. `id` is unique across providers. */
export interface ChatModel {
  id: string;
  name: string;
  provider: string;
  providerId: string;
  modelId: string;
  testStatus: string | null;
  testLatencyMs: number | null;
}

// Results that prove a model cannot be used with the user's key. Everything else
// (untested, working, or a temporary problem such as a rate limit) stays pickable.
const UNUSABLE = new Set(["model_not_found", "invalid", "forbidden", "malformed"]);

function rank(status: string | null): number {
  if (status === "valid") return 0;
  if (status === null) return 1;
  return 2;
}

/**
 * The models offered in the chat picker: only providers with a working key, with models
 * known to be unusable hidden, and proven models listed first.
 */
export function useChatModels() {
  const modelsQuery = useModels();
  const providersQuery = useProviders();
  const models = modelsQuery.data;
  const providers = providersQuery.data;

  const { available, hidden } = useMemo(() => {
    if (!models || !providers) return { available: [] as ChatModel[], hidden: 0 };

    const available: ChatModel[] = [];
    let hidden = 0;

    for (const provider of providers) {
      if (provider.status !== "connected") continue;

      const mine = models
        .filter((m) => m.providerId === provider.id)
        .sort(
          (a, b) => rank(a.testStatus) - rank(b.testStatus) || a.name.localeCompare(b.name)
        );

      for (const m of mine) {
        if (m.testStatus !== null && UNUSABLE.has(m.testStatus)) {
          hidden += 1;
          continue;
        }
        available.push({
          id: `${m.providerId}/${m.modelId}`,
          name: m.name,
          provider: provider.name,
          providerId: m.providerId,
          modelId: m.modelId,
          testStatus: m.testStatus,
          testLatencyMs: m.testLatencyMs,
        });
      }
    }
    return { available, hidden };
  }, [models, providers]);

  return {
    models: available,
    hiddenCount: hidden,
    isLoading: !modelsQuery.error && !providersQuery.error && (!models || !providers),
    error: modelsQuery.error ?? providersQuery.error ?? null,
  };
}
