import { ModelsView } from "@/components/dashboard/models-view";

export default function ModelsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Models</h2>
        <p className="text-sm text-muted-foreground">
          Every chat model your connected providers offer. Test them and set your defaults.
        </p>
      </div>
      <ModelsView />
    </div>
  );
}
