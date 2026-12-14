"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { Sparkles } from "lucide-react";
import { useAuth } from "@/components/auth/auth-provider";
import { ChatComposer } from "@/components/dashboard/chat-composer";
import { ChatMessageView } from "@/components/dashboard/chat-message";
import { useChatModels } from "@/lib/chat-models";
import { useChatStore } from "@/lib/chat-store";
import { cn } from "@/lib/utils";

const suggestions = [
  "Explain how model fallback works",
  "Draft a project update email",
  "Help me debug a Python error",
];

export function ChatWorkspace() {
  const { firstName } = useAuth();
  const conversations = useChatStore((s) => s.conversations);
  const activeId = useChatStore((s) => s.activeId);
  const model = useChatStore((s) => s.model);
  const generating = useChatStore((s) => s.generating);
  const setModel = useChatStore((s) => s.setModel);
  const send = useChatStore((s) => s.send);
  const stop = useChatStore((s) => s.stop);

  const { models, hiddenCount, isLoading } = useChatModels();

  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  // The model in use: the one picked earlier if it is still available, otherwise the first one.
  const activeModel = models.find((m) => m.id === model?.id) ?? models[0] ?? null;

  const messages = useMemo(
    () => conversations.find((c) => c.id === activeId)?.messages ?? [],
    [conversations, activeId]
  );
  const empty = messages.length === 0;

  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, activeId]);

  function handleSend(text: string) {
    if (!activeModel) return;
    if (model?.id !== activeModel.id) setModel(activeModel);
    send(text);
    setInput("");
  }

  const composer = (placeholder: string) => (
    <ChatComposer
      value={input}
      onChange={setInput}
      onSend={() => handleSend(input)}
      onStop={stop}
      generating={generating}
      models={models}
      model={activeModel}
      onModelChange={setModel}
      hiddenCount={hiddenCount}
      loadingModels={isLoading}
      placeholder={placeholder}
    />
  );

  return (
    <div className="-m-4 flex h-[calc(100svh-4rem)] flex-col sm:-m-6">
      {empty ? (
        <div className="flex flex-1 flex-col items-center justify-center px-4 pb-12">
          <div className="w-full max-w-3xl">
            <div className="mb-8 text-center">
              <div className="bg-brand-gradient glow mx-auto mb-5 grid size-14 place-items-center rounded-2xl text-white">
                <Sparkles className="size-7" />
              </div>
              <h2 className="text-3xl font-semibold">
                What can I help you with{firstName ? `, ${firstName}` : ""}?
              </h2>
              <p className="mt-2 text-sm text-muted-foreground">
                {activeModel ? (
                  <>Chatting with {activeModel.name}</>
                ) : isLoading ? (
                  "Loading your models…"
                ) : (
                  <>
                    Connect a provider to choose a model.{" "}
                    <Link href="/dashboard/providers" className="text-primary hover:underline">
                      Go to Providers
                    </Link>
                  </>
                )}
              </p>
            </div>

            {composer("How can I help you today?")}

            <div className="mt-4 flex flex-wrap justify-center gap-2">
              {suggestions.map((s) => (
                <button
                  key={s}
                  onClick={() => handleSend(s)}
                  disabled={!activeModel}
                  className={cn(
                    "rounded-full border px-4 py-2 text-sm text-muted-foreground transition-colors hover:border-primary/40 hover:bg-accent hover:text-foreground",
                    "disabled:pointer-events-none disabled:opacity-50"
                  )}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <>
          <div ref={scrollRef} className="flex-1 overflow-y-auto">
            <div className="mx-auto w-full max-w-3xl space-y-8 px-4 py-8">
              {messages.map((m, i) => (
                <ChatMessageView
                  key={m.id}
                  message={m}
                  streaming={generating && i === messages.length - 1}
                />
              ))}
            </div>
          </div>

          <div className="px-4 pb-4">
            <div className="mx-auto w-full max-w-3xl">
              {composer("Reply to Axiom…")}
              <p className="mt-2 text-center text-xs text-muted-foreground">
                Axiom can make mistakes. Please double-check responses.
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
