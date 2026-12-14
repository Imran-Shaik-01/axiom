"use client";

import { useEffect, useRef } from "react";
import { ArrowUp, Square } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ModelPicker } from "@/components/dashboard/model-picker";
import type { ChatModel } from "@/lib/chat-models";

export function ChatComposer({
  value,
  onChange,
  onSend,
  onStop,
  generating,
  models,
  model,
  onModelChange,
  hiddenCount,
  loadingModels,
  placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  onSend: () => void;
  onStop: () => void;
  generating: boolean;
  models: ChatModel[];
  model: ChatModel | null;
  onModelChange: (m: ChatModel) => void;
  hiddenCount: number;
  loadingModels: boolean;
  placeholder: string;
}) {
  const ref = useRef<HTMLTextAreaElement>(null);
  const canSend = value.trim().length > 0 && model !== null;

  useEffect(() => {
    ref.current?.focus();
  }, []);

  // Auto-grow the textarea up to a max height
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [value]);

  return (
    <div className="rounded-3xl border bg-card p-3 shadow-sm transition-colors focus-within:border-primary/50">
      <textarea
        ref={ref}
        rows={1}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            if (canSend && !generating) onSend();
          }
        }}
        className="block max-h-[200px] w-full resize-none bg-transparent px-2 py-1.5 text-base outline-none placeholder:text-muted-foreground"
      />

      <div className="mt-2 flex items-center justify-end gap-1">
        <ModelPicker
          models={models}
          selected={model}
          onSelect={onModelChange}
          hiddenCount={hiddenCount}
          loading={loadingModels}
        />

        {generating ? (
          <Button
            size="icon"
            aria-label="Stop generating"
            onClick={onStop}
            className="size-9 rounded-full"
          >
            <Square className="size-3.5 fill-current" />
          </Button>
        ) : (
          <Button
            size="icon"
            aria-label="Send message"
            disabled={!canSend}
            onClick={onSend}
            className="bg-brand-gradient size-9 rounded-full text-white hover:opacity-90"
          >
            <ArrowUp className="size-4" />
          </Button>
        )}
      </div>
    </div>
  );
}
