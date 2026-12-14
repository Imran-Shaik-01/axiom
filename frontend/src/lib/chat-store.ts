import { create } from "zustand";
import { initialChatMessages, type ChatMessage } from "@/lib/mock-data";
import type { ChatModel } from "@/lib/chat-models";

export type { ChatModel };

export interface Conversation {
  id: number;
  title: string;
  messages: ChatMessage[];
}

let idCounter = 1000;
const nextId = () => ++idCounter;
let runId = 0; // bumps whenever a mock reply is cancelled

const fence = "`".repeat(3);

function buildReply(modelName: string) {
  return [
    `Here's a mock response from **${modelName}**. Nothing is being sent to a real model yet.`,
    "",
    "A few things this chat already does:",
    "",
    "- Streams the answer word by word, like the real thing will",
    "- Renders **Markdown**, including `inline code` and code blocks",
    "- Keeps your conversations in the sidebar",
    "",
    `${fence}python`,
    "def run_with_fallback(task, providers):",
    "    for provider in providers:",
    "        try:",
    "            return provider.run(task)",
    "        except RateLimitError:",
    "            continue  # switch to the next model",
    fence,
    "",
    "Real model responses arrive in a later phase.",
  ].join("\n");
}

const seed: Conversation[] = [
  { id: 1, title: "Quarterly report summary", messages: initialChatMessages },
  {
    id: 2,
    title: "Refactor auth middleware",
    messages: [
      { id: 21, role: "user", content: "How should I structure auth middleware in FastAPI?" },
      {
        id: 22,
        role: "assistant",
        content:
          "Split it into two layers: one dependency that verifies the token and loads the user, and another that checks permissions. That keeps each piece easy to test.",
        model: "Claude Sonnet · Anthropic",
      },
    ],
  },
  {
    id: 3,
    title: "Marketing email ideas",
    messages: [
      { id: 31, role: "user", content: "Give me 3 subject lines for a product launch email." },
      {
        id: 32,
        role: "assistant",
        content:
          "1. Meet the fastest way to switch AI models\n2. Your AI never has to stop mid-task again\n3. One dashboard. Every model. Zero downtime.",
        model: "GPT-5 · OpenAI",
      },
    ],
  },
  {
    id: 4,
    title: "SQL query optimization",
    messages: [
      { id: 41, role: "user", content: "Why is my JOIN query slow?" },
      {
        id: 42,
        role: "assistant",
        content:
          "Most often it is a missing index on the join column. Run EXPLAIN on the query and look for sequential scans on large tables.",
        model: "Llama 3.3 70B · Groq",
      },
    ],
  },
  {
    id: 5,
    title: "Trip itinerary draft",
    messages: [
      { id: 51, role: "user", content: "Plan a relaxed 3 day trip to Goa." },
      {
        id: 52,
        role: "assistant",
        content:
          "Day 1: arrive, beach and sunset. Day 2: old Goa churches and local food. Day 3: a slow morning and departure.",
        model: "Gemini 2.5 Pro · Google Gemini",
      },
    ],
  },
];

interface ChatState {
  conversations: Conversation[];
  activeId: number | null; // null means a new, empty chat
  model: ChatModel | null; // the model chosen in the picker
  generating: boolean;
  setModel: (model: ChatModel) => void;
  newChat: () => void;
  setActive: (id: number) => void;
  send: (text: string) => void;
  stop: () => void;
}

export const useChatStore = create<ChatState>((set, get) => {
  const patch = (convId: number, msgId: number, content: string) =>
    set((s) => ({
      conversations: s.conversations.map((c) =>
        c.id === convId
          ? { ...c, messages: c.messages.map((m) => (m.id === msgId ? { ...m, content } : m)) }
          : c
      ),
    }));

  const cancel = () => {
    runId++;
    set((s) => ({
      generating: false,
      conversations: s.conversations.map((c) => ({
        ...c,
        messages: c.messages.filter((m) => !(m.role === "assistant" && m.content === "")),
      })),
    }));
  };

  return {
    conversations: seed,
    activeId: null,
    model: null,
    generating: false,

    setModel: (model) => set({ model }),

    newChat: () => {
      cancel();
      set({ activeId: null });
    },

    setActive: (id) => {
      if (id === get().activeId) return;
      cancel();
      set({ activeId: id });
    },

    stop: () => cancel(),

    send: (text) => {
      const content = text.trim();
      const { generating, model } = get();
      if (!content || generating) return;

      const userMsg: ChatMessage = { id: nextId(), role: "user", content };
      const assistantId = nextId();
      const assistantMsg: ChatMessage = {
        id: assistantId,
        role: "assistant",
        content: "",
        model: model ? `${model.name} · ${model.provider}` : undefined,
      };

      let convId = get().activeId;
      if (convId === null) {
        convId = nextId();
        const title = content.length > 42 ? `${content.slice(0, 42)}…` : content;
        set((s) => ({
          activeId: convId,
          generating: true,
          conversations: [{ id: convId!, title, messages: [userMsg, assistantMsg] }, ...s.conversations],
        }));
      } else {
        const id = convId;
        set((s) => ({
          generating: true,
          conversations: s.conversations.map((c) =>
            c.id === id ? { ...c, messages: [...c.messages, userMsg, assistantMsg] } : c
          ),
        }));
      }

      // Mock streaming. Real SSE streaming arrives in Phase 6.
      const myRun = ++runId;
      const targetConv = convId;
      const tokens = buildReply(model?.name ?? "the model").match(/\S+\s*/g) ?? [];
      let i = 0;
      let acc = "";

      const step = () => {
        if (myRun !== runId) return;
        acc += tokens.slice(i, i + 3).join("");
        i += 3;
        patch(targetConv, assistantId, acc);
        if (i >= tokens.length) {
          set({ generating: false });
          return;
        }
        setTimeout(step, 45);
      };

      setTimeout(step, 800); // short "thinking" pause
    },
  };
});
