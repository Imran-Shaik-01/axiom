// Frontend (camelCase) types. The backend sends snake_case; see queries.ts.

export type HealthStatus = "healthy" | "warning" | "limited";
export type ActivityType = "fallback" | "warning" | "connected" | "error";

export interface Stat {
  label: string;
  value: string;
  change: string;
  positive: boolean;
}

export interface ProviderHealthItem {
  name: string;
  used: number;
  status: HealthStatus;
  label: string;
}

export interface ActivityItem {
  id: number;
  type: ActivityType;
  title: string;
  detail: string;
  time: string;
}

export interface Overview {
  stats: Stat[];
  providerHealth: ProviderHealthItem[];
  recentActivity: ActivityItem[];
}

export interface BreakdownRow {
  name: string;
  tokens: string;
  requests: number;
  used: number;
  status: HealthStatus;
  label: string;
}

export interface Usage {
  days: number;
  providers: { key: string; name: string }[];
  // One flat record per day, ready for the charts: { date, groq, gemini, ... }
  chart: Record<string, string | number>[];
  breakdown: BreakdownRow[];
}

export type ConnectionStatus = "connected" | "invalid" | "disconnected";

export interface Provider {
  id: string;
  name: string;
  description: string;
  models: string[];
  keyUrl: string;
  placeholder: string;
  status: ConnectionStatus;
  keyHint: string | null;
  lastCheckedAt: string | null;
  instructions: string[];
  modelCount: number;
}

export type AlertSeverity = "warning" | "error" | "fallback" | "info";

export interface AlertItem {
  id: number;
  severity: AlertSeverity;
  title: string;
  detail: string;
  provider: string;
  time: string;
  read: boolean;
}

export interface AlertsResult {
  alerts: AlertItem[];
  unreadCount: number;
}

export interface Profile {
  id: string;
  email: string | null;
  displayName: string | null;
  photoUrl: string | null;
  provider: string | null;
  emailVerified: boolean;
  createdAt: string;
  lastLoginAt: string | null;
}

export interface ModelSettings {
  temperature: number | null;
  maxOutputTokens: number | null;
}

export interface ModelEntry {
  providerId: string;
  modelId: string;
  name: string;
  contextWindow: number | null;
  maxOutputTokens: number | null;
  refreshedAt: string | null;
  testStatus: string | null;
  testedAt: string | null;
  testLatencyMs: number | null;
  settings: ModelSettings;
}

export interface ModelTestResult {
  ok: boolean;
  status: string;
  message: string;
  reply: string | null;
  latencyMs: number | null;
  inputTokens: number | null;
  outputTokens: number | null;
  model: ModelEntry;
}
