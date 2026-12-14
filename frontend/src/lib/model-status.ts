/** How a model's last test result is shown. `null` means the model has not been tested yet. */

export type StatusGroup = "working" | "untested" | "issues";

interface StatusInfo {
  label: string;
  className: string;
  hint: string;
}

const STATUSES: Record<string, StatusInfo> = {
  valid: { label: "Works", className: "bg-success/15 text-success", hint: "The last test succeeded." },
  model_not_found: {
    label: "Not available",
    className: "bg-destructive/15 text-destructive",
    hint: "The provider lists this model but does not offer it to your key.",
  },
  invalid: { label: "Key rejected", className: "bg-destructive/15 text-destructive", hint: "The provider rejected your API key." },
  forbidden: { label: "Not allowed", className: "bg-destructive/15 text-destructive", hint: "Check the key's permissions, region and billing." },
  malformed: { label: "Invalid key", className: "bg-destructive/15 text-destructive", hint: "The saved key looks malformed." },
  rate_limited: { label: "Rate limited", className: "bg-warning/15 text-warning", hint: "The provider is limiting requests. Try again soon." },
  timeout: { label: "Too slow", className: "bg-warning/15 text-warning", hint: "The model took too long to answer." },
  bad_request: { label: "Settings rejected", className: "bg-warning/15 text-warning", hint: "The provider rejected the model settings." },
  network_error: { label: "Unreachable", className: "bg-warning/15 text-warning", hint: "The provider could not be reached." },
  provider_error: { label: "Provider down", className: "bg-warning/15 text-warning", hint: "The provider reported a problem." },
  unexpected: { label: "Unexpected", className: "bg-warning/15 text-warning", hint: "The provider returned an unexpected answer." },
};

const UNTESTED: StatusInfo = {
  label: "Not tested",
  className: "text-muted-foreground",
  hint: "Run a test to find out whether this model works with your key.",
};

export function statusInfo(status: string | null): StatusInfo {
  if (status === null) return UNTESTED;
  return STATUSES[status] ?? { label: status, className: "bg-warning/15 text-warning", hint: "" };
}

export function statusGroup(status: string | null): StatusGroup {
  if (status === null) return "untested";
  return status === "valid" ? "working" : "issues";
}

/** 1048576 -> "1M", 131072 -> "131K", 4096 -> "4K". */
export function formatTokens(n: number): string {
  if (n >= 1_000_000) return `${Math.round(n / 100_000) / 10}M`.replace(".0M", "M");
  if (n >= 1_000) return `${Math.round(n / 1_000)}K`;
  return String(n);
}

export function formatLatency(ms: number): string {
  return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`;
}
