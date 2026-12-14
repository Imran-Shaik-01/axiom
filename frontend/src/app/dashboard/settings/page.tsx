import { SettingsForm } from "@/components/dashboard/settings-form";

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <div className="mx-auto max-w-3xl">
        <h2 className="text-2xl font-bold">Settings</h2>
        <p className="text-sm text-muted-foreground">
          Manage your profile, appearance and fallback behavior.
        </p>
      </div>
      <SettingsForm />
    </div>
  );
}
