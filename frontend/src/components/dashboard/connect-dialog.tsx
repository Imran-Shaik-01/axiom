"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ExternalLink, Eye, EyeOff, Loader2, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ApiError, apiPut } from "@/lib/api";
import { MODELS_KEY, PROVIDERS_KEY } from "@/lib/queries";
import type { Provider } from "@/lib/api-types";

/**
 * Sends the key once to the backend and forgets it.
 *
 * The key lives only in this component's state while the dialog is open. It is
 * deliberately NOT passed through React Query's useMutation (which keeps request
 * data in memory for a few minutes), and it is never written to browser storage.
 * The parent gives this component a new `key` each time it opens, so state resets.
 */
export function ConnectDialog({
  provider,
  onClose,
}: {
  provider: Provider | null;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [apiKey, setApiKey] = useState("");
  const [show, setShow] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function close() {
    setApiKey("");
    setShow(false);
    setError(null);
    onClose();
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!provider || saving) return;

    const value = apiKey.trim();
    if (!value) {
      setError("Paste your API key.");
      return;
    }

    setError(null);
    setSaving(true);
    try {
      await apiPut(`/providers/${provider.id}/key`, { api_key: value });
      // Connecting also loads the provider's models, so refresh both lists.
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: PROVIDERS_KEY }),
        queryClient.invalidateQueries({ queryKey: MODELS_KEY }),
      ]);
      toast.success(`${provider.name} connected`, {
        description: "Key verified and stored securely.",
      });
      close();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
      setSaving(false);
    }
  }

  const updating = provider?.status === "connected" || provider?.status === "invalid";

  return (
    <Dialog open={provider !== null} onOpenChange={(open) => !open && !saving && close()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>
            {updating ? "Update" : "Connect"} {provider?.name}
          </DialogTitle>
          <DialogDescription>
            Axiom tests the key with {provider?.name} first and saves it only if it works.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div className="space-y-2">
            <Label htmlFor="api-key">API key</Label>
            <div className="relative">
              <Input
                id="api-key"
                type={show ? "text" : "password"}
                autoComplete="off"
                autoCorrect="off"
                autoCapitalize="off"
                spellCheck={false}
                placeholder={provider?.placeholder}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                disabled={saving}
                aria-invalid={!!error}
                className="pr-10"
              />
              <button
                type="button"
                aria-label={show ? "Hide key" : "Show key"}
                onClick={() => setShow((s) => !s)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
              >
                {show ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
              </button>
            </div>
            {error && (
              <p role="alert" className="text-xs text-destructive">
                {error}
              </p>
            )}
          </div>

          {provider && provider.instructions.length > 0 && (
            <div className="space-y-2 rounded-lg border p-3">
              <p className="text-sm font-medium">How to get a {provider.name} key</p>
              <ol className="list-decimal space-y-1 pl-5 text-xs text-muted-foreground">
                {provider.instructions.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
            </div>
          )}

          {provider && (
            <a
              href={provider.keyUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 text-sm text-primary hover:underline"
            >
              Get an API key from {provider.name}
              <ExternalLink className="size-3.5" />
            </a>
          )}

          <div className="flex items-start gap-2 rounded-lg bg-muted p-3 text-xs text-muted-foreground">
            <ShieldCheck className="mt-0.5 size-4 shrink-0 text-success" />
            Your key is encrypted on our server and never shown again. Only the last four
            characters are displayed so you can recognise it.
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={close} disabled={saving}>
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={saving}
              className="bg-brand-gradient text-white hover:opacity-90"
            >
              {saving && <Loader2 className="size-4 animate-spin" />}
              {saving ? "Verifying…" : "Verify & save"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
