"use client";

import { useState } from "react";
import { ArrowRightLeft, Check, Copy, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Markdown } from "@/components/dashboard/markdown";
import type { ChatMessage } from "@/lib/mock-data";

export function ChatMessageView({
  message,
  streaming,
}: {
  message: ChatMessage;
  streaming: boolean;
}) {
  const [copied, setCopied] = useState(false);

  if (message.role === "notice") {
    return (
      <div className="mx-auto flex w-fit max-w-full items-center gap-2 rounded-lg border border-success/30 bg-success/10 px-3 py-2 text-xs text-success">
        <ArrowRightLeft className="size-3.5 shrink-0" /> {message.content}
      </div>
    );
  }

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl bg-muted px-4 py-2.5 text-[15px] leading-relaxed sm:max-w-[75%]">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-4">
      <span className="bg-brand-gradient mt-0.5 grid size-8 shrink-0 place-items-center rounded-lg text-white">
        <Sparkles className="size-4" />
      </span>

      <div className="min-w-0 flex-1">
        {message.content ? (
          <Markdown>{message.content}</Markdown>
        ) : (
          <div className="flex gap-1 py-3">
            {[0, 150, 300].map((d) => (
              <span
                key={d}
                className="size-1.5 animate-bounce rounded-full bg-muted-foreground"
                style={{ animationDelay: `${d}ms` }}
              />
            ))}
          </div>
        )}

        {!streaming && message.content && (
          <div className="mt-2 flex items-center gap-1 text-xs text-muted-foreground">
            <Button
              variant="ghost"
              size="icon"
              className="size-8"
              aria-label="Copy response"
              onClick={() => {
                navigator.clipboard.writeText(message.content).catch(() => {});
                setCopied(true);
                setTimeout(() => setCopied(false), 1500);
              }}
            >
              {copied ? <Check className="size-4" /> : <Copy className="size-4" />}
            </Button>
            {message.model && <span>{message.model}</span>}
          </div>
        )}
      </div>
    </div>
  );
}
