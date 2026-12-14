import { UsageExplorer } from "@/components/dashboard/usage-explorer";

export default function UsagePage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Usage analytics</h2>
        <p className="text-sm text-muted-foreground">
          Monitor token consumption and quota status across every provider.
        </p>
      </div>
      <UsageExplorer />
    </div>
  );
}
