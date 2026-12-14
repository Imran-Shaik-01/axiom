"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ApiError, apiPut } from "@/lib/api";
import type { ModelEntry } from "@/lib/api-types";
import { MODELS_KEY } from "@/lib/queries";

/**
 * Edits a model's saved defaults. The parent gives this component a new `key` each time it
 * opens, so the form always starts from the model's current saved values.
 */
export function ModelSettingsDialog({
  model,
  onClose,
}: {
  model: ModelEntry | null;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const maxTemperature = model?.providerId === "anthropic" ? 1 : 2;
  const outputLimit = model?.maxOutputTokens ?? 65536;

  const [customTemperature, setCustomTemperature] = useState(model?.settings.temperature != null);
  const [temperature, setTemperature] = useState(model?.settings.temperature ?? 1);
  const [maxTokens, setMaxTokens] = useState(
    model?.settings.maxOutputTokens != null ? String(model.settings.maxOutputTokens) : ""
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(values: { temperature: number | null; maxOutputTokens: number | null }) {
    if (!model) return;
    setSaving(true);
    setError(null);
    try {
      await apiPut("/models/settings", {
        provider_id: model.providerId,
        model_id: model.modelId,
        temperature: values.temperature,
        max_output_tokens: values.maxOutputTokens,
      });
      await queryClient.invalidateQueries({ queryKey: MODELS_KEY });
      toast.success("Settings saved", { description: model.name });
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the settings.");
      setSaving(false);
    }
  }

  function handleSave(e: React.FormEvent) {
    e.preventDefault();

    let tokens: number | null = null;
    if (maxTokens.trim() !== "") {
      const parsed = Number(maxTokens);
      if (!Number.isInteger(parsed) || parsed < 1) {
        setError("Enter a whole number of tokens, or leave it empty for the provider default.");
        return;
      }
      if (parsed > outputLimit) {
        setError(`This model's output limit is ${outputLimit.toLocaleString()} tokens.`);
        return;
      }
      tokens = parsed;
    }

    save({ temperature: customTemperature ? temperature : null, maxOutputTokens: tokens });
  }

  return (
    <Dialog open={model !== null} onOpenChange={(open) => !open && !saving && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Model settings</DialogTitle>
          <DialogDescription>
            Defaults for {model?.name}. They are used when you test the model and, later, in chat.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSave} className="space-y-6" noValidate>
          <div className="space-y-3">
            <div className="flex items-center justify-between gap-4">
              <div>
                <Label htmlFor="custom-temperature">Temperature</Label>
                <p className="text-xs text-muted-foreground">
                  Lower is more focused, higher is more creative.
                </p>
              </div>
              <Switch
                id="custom-temperature"
                checked={customTemperature}
                onCheckedChange={setCustomTemperature}
                aria-label="Use a custom temperature"
              />
            </div>

            {customTemperature ? (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">0</span>
                  <span className="font-medium">{temperature.toFixed(1)}</span>
                  <span className="text-muted-foreground">{maxTemperature}</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={maxTemperature}
                  step={0.1}
                  value={temperature}
                  onChange={(e) => setTemperature(Number(e.target.value))}
                  aria-label="Temperature"
                  className="w-full accent-[var(--primary)]"
                />
              </div>
            ) : (
              <p className="text-xs text-muted-foreground">Using the provider&apos;s default.</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="max-tokens">Maximum output tokens</Label>
            <Input
              id="max-tokens"
              type="number"
              inputMode="numeric"
              min={1}
              max={outputLimit}
              placeholder="Provider default"
              value={maxTokens}
              onChange={(e) => setMaxTokens(e.target.value)}
              disabled={saving}
            />
            <p className="text-xs text-muted-foreground">
              {model?.maxOutputTokens
                ? `This model allows up to ${model.maxOutputTokens.toLocaleString()} tokens.`
                : "Leave empty to use the provider's default."}
            </p>
          </div>

          {error && (
            <p role="alert" className="text-xs text-destructive">
              {error}
            </p>
          )}

          <DialogFooter className="gap-2 sm:justify-between">
            <Button
              type="button"
              variant="ghost"
              onClick={() => save({ temperature: null, maxOutputTokens: null })}
              disabled={saving}
            >
              Reset to defaults
            </Button>
            <div className="flex gap-2">
              <Button type="button" variant="outline" onClick={onClose} disabled={saving}>
                Cancel
              </Button>
              <Button
                type="submit"
                disabled={saving}
                className="bg-brand-gradient text-white hover:opacity-90"
              >
                {saving && <Loader2 className="size-4 animate-spin" />}
                Save
              </Button>
            </div>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
