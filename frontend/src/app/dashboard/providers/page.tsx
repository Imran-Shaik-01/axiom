import { ProvidersManager } from "@/components/dashboard/providers-manager";

export default function ProvidersPage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Providers</h2>
        <p className="text-sm text-muted-foreground">
          Connect your own API keys to unlock models from each provider.
        </p>
      </div>
      <ProvidersManager />
    </div>
  );
}
