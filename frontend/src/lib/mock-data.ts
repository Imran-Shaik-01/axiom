export type ProviderStatus = "healthy" | "warning" | "limited";

export interface ProviderUsage {
  name: string;
  used: number; // percent
  status: ProviderStatus;
  label: string;
}

export const providerUsage: ProviderUsage[] = [
  { name: "Groq", used: 100, status: "limited", label: "Rate limited" },
  { name: "Google Gemini", used: 42, status: "healthy", label: "Active" },
  { name: "OpenRouter", used: 78, status: "warning", label: "Near limit" },
  { name: "OpenAI", used: 18, status: "healthy", label: "Standby" },
  { name: "Anthropic", used: 9, status: "healthy", label: "Standby" },
];

export const supportedProviders = [
  "Groq",
  "Google Gemini",
  "OpenRouter",
  "OpenAI",
  "Anthropic",
];

/* ---------- Usage & analytics mock data ---------- */

export const providerKeys = [
  { key: "groq", name: "Groq", color: "var(--chart-1)" },
  { key: "gemini", name: "Gemini", color: "var(--chart-2)" },
  { key: "openrouter", name: "OpenRouter", color: "var(--chart-3)" },
  { key: "openai", name: "OpenAI", color: "var(--chart-4)" },
  { key: "anthropic", name: "Anthropic", color: "var(--chart-5)" },
] as const;

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Deterministic (no Math.random) so server and client render the same values.
// Values are in thousands of tokens.
export function generateUsage(days: number) {
  return Array.from({ length: days }, (_, i) => {
    const d = new Date(2026, 10, 27 - (days - 1 - i));
    const row: Record<string, string | number> = {
      date: `${MONTHS[d.getMonth()]} ${d.getDate()}`,
    };
    providerKeys.forEach((p, k) => {
      row[p.key] = Math.round(
        60 + (k + 1) * 18 + 35 * Math.sin(i * 0.7 + k * 1.3) + (i % 5) * 6
      );
    });
    return row;
  });
}

export const usage7 = generateUsage(7);
export const usage30 = generateUsage(30);

export const overviewStats = [
  { label: "Tokens today", value: "1.24M", change: "+12.4%", positive: true },
  { label: "Connected providers", value: "5", change: "All keys valid", positive: true },
  { label: "Fallbacks this week", value: "12", change: "+3 vs last week", positive: false },
  { label: "Requests today", value: "842", change: "+8.1%", positive: true },
] as const;

export type ActivityType = "fallback" | "warning" | "connected" | "error";

export const recentActivity: {
  id: number;
  type: ActivityType;
  title: string;
  detail: string;
  time: string;
}[] = [
  {
    id: 1,
    type: "fallback",
    title: "Switched from Groq to Gemini",
    detail: "Rate limit reached during “Quarterly report summary”",
    time: "12 min ago",
  },
  {
    id: 2,
    type: "warning",
    title: "OpenRouter is at 78% of its limit",
    detail: "Consider adding another key or enabling fallback",
    time: "1 hr ago",
  },
  {
    id: 3,
    type: "connected",
    title: "Anthropic key connected",
    detail: "Connection test passed",
    time: "Yesterday",
  },
  {
    id: 4,
    type: "error",
    title: "OpenAI request timed out",
    detail: "Retried automatically and succeeded",
    time: "Yesterday",
  },
];

export const providerTotals: Record<string, { tokens: string; requests: number }> = {
  Groq: { tokens: "412K", requests: 310 },
  "Google Gemini": { tokens: "366K", requests: 244 },
  OpenRouter: { tokens: "251K", requests: 160 },
  OpenAI: { tokens: "142K", requests: 82 },
  Anthropic: { tokens: "69K", requests: 46 },
};

/* ---------- Providers directory ---------- */

export type ConnectionStatus = "connected" | "disconnected";

export interface DirectoryProvider {
  id: string;
  name: string;
  description: string;
  models: string[];
  keyUrl: string;
  placeholder: string;
  status: ConnectionStatus;
}

export const providerDirectory: DirectoryProvider[] = [
  {
    id: "groq",
    name: "Groq",
    description: "Ultra-fast inference for open models, ideal for low-latency tasks.",
    models: ["Llama 3.3 70B", "Mixtral 8x7B"],
    keyUrl: "https://console.groq.com/keys",
    placeholder: "gsk_...",
    status: "connected",
  },
  {
    id: "gemini",
    name: "Google Gemini",
    description: "Google's multimodal models with very large context windows.",
    models: ["Gemini 2.5 Pro", "Gemini 2.5 Flash"],
    keyUrl: "https://aistudio.google.com/apikey",
    placeholder: "AIza...",
    status: "connected",
  },
  {
    id: "openrouter",
    name: "OpenRouter",
    description: "One key that routes to hundreds of models from many labs.",
    models: ["Auto router", "100+ models"],
    keyUrl: "https://openrouter.ai/keys",
    placeholder: "sk-or-...",
    status: "connected",
  },
  {
    id: "openai",
    name: "OpenAI",
    description: "GPT models for chat, reasoning, coding and more.",
    models: ["GPT-5", "GPT-5 mini"],
    keyUrl: "https://platform.openai.com/api-keys",
    placeholder: "sk-...",
    status: "connected",
  },
  {
    id: "anthropic",
    name: "Anthropic",
    description: "Claude models, strong at writing, analysis and long tasks.",
    models: ["Claude Sonnet", "Claude Haiku"],
    keyUrl: "https://console.anthropic.com/settings/keys",
    placeholder: "sk-ant-...",
    status: "connected",
  },
];

/* ---------- Alerts ---------- */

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

export const alertsData: AlertItem[] = [
  {
    id: 1,
    severity: "fallback",
    title: "Switched from Groq to Gemini",
    detail: "Groq rate limit was reached during “Quarterly report summary”. Context was preserved.",
    provider: "Groq",
    time: "12 min ago",
    read: false,
  },
  {
    id: 2,
    severity: "error",
    title: "Groq rate limit reached",
    detail: "Requests are temporarily blocked. Limit resets in about 45 minutes.",
    provider: "Groq",
    time: "14 min ago",
    read: false,
  },
  {
    id: 3,
    severity: "warning",
    title: "OpenRouter at 78% of quota",
    detail: "You may reach the limit soon. Consider enabling fallback or adding another key.",
    provider: "OpenRouter",
    time: "1 hr ago",
    read: false,
  },
  {
    id: 4,
    severity: "error",
    title: "OpenAI request timed out",
    detail: "The request was retried automatically and succeeded.",
    provider: "OpenAI",
    time: "Yesterday",
    read: true,
  },
  {
    id: 5,
    severity: "info",
    title: "Anthropic key connected",
    detail: "Connection test passed. 2 models are now available.",
    provider: "Anthropic",
    time: "Yesterday",
    read: true,
  },
  {
    id: 6,
    severity: "warning",
    title: "Gemini usage crossed 40%",
    detail: "Usage is healthy. This is just an early heads-up.",
    provider: "Google Gemini",
    time: "2 days ago",
    read: true,
  },
];

/* ---------- Chat ---------- */

export const chatModels = [
  { id: "gemini-pro", name: "Gemini 2.5 Pro", provider: "Google Gemini" },
  { id: "llama-70b", name: "Llama 3.3 70B", provider: "Groq" },
  { id: "gpt-5", name: "GPT-5", provider: "OpenAI" },
  { id: "claude-sonnet", name: "Claude Sonnet", provider: "Anthropic" },
  { id: "or-auto", name: "Auto router", provider: "OpenRouter" },
];

export const chatConversations = [
  { id: 1, title: "Quarterly report summary", time: "Today" },
  { id: 2, title: "Refactor auth middleware", time: "Today" },
  { id: 3, title: "Marketing email ideas", time: "Yesterday" },
  { id: 4, title: "SQL query optimization", time: "Yesterday" },
  { id: 5, title: "Trip itinerary draft", time: "Last week" },
];

export interface ChatMessage {
  id: number;
  role: "user" | "assistant" | "notice";
  content: string;
  model?: string;
}

export const initialChatMessages: ChatMessage[] = [
  {
    id: 1,
    role: "user",
    content: "Summarize this 40-page report and draft action items.",
  },
  {
    id: 2,
    role: "assistant",
    content: "Analyzing section 3 of 8. So far the main themes are rising infrastructure costs and delayed vendor deliveries…",
    model: "Llama 3.3 70B · Groq",
  },
  {
    id: 3,
    role: "notice",
    content: "Groq rate limit reached. Switched to Gemini 2.5 Pro with context preserved.",
  },
  {
    id: 4,
    role: "assistant",
    content:
      "Continuing from section 3. Key risks identified:\n\n1. Vendor delays may push the Q1 launch by 3 to 4 weeks.\n2. Infrastructure spend is 18% over forecast.\n3. Two teams share a single critical dependency.\n\nWant me to draft the action items next?",
    model: "Gemini 2.5 Pro · Google Gemini",
  },
];
