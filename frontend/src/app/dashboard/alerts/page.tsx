import { AlertsList } from "@/components/dashboard/alerts-list";

export default function AlertsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Alerts</h2>
        <p className="text-sm text-muted-foreground">
          Quota warnings, provider errors and model fallbacks.
        </p>
      </div>
      <AlertsList />
    </div>
  );
}
