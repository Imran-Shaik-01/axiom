"use client";

import { useState } from "react";
import Link from "next/link";
import { Check, ChevronDown, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import type { ChatModel } from "@/lib/chat-models";
import { formatLatency, statusInfo } from "@/lib/model-status";
import { cn } from "@/lib/utils";

const MAX_PER_PROVIDER = 40;

interface Group {
  provider: string;
  items: ChatModel[];
  total: number;
}

export function ModelPicker({
  models,
  selected,
  onSelect,
  hiddenCount,
  loading,
}: {
  models: ChatModel[];
  selected: ChatModel | null;
  onSelect: (model: ChatModel) => void;
  hiddenCount: number;
  loading: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");

  const needle = search.trim().toLowerCase();
  const groups: Group[] = [];
  for (const m of models) {
    if (needle && !m.name.toLowerCase().includes(needle) && !m.modelId.toLowerCase().includes(needle)) {
      continue;
    }
    let group = groups.find((g) => g.provider === m.provider);
    if (!group) {
      group = { provider: m.provider, items: [], total: 0 };
      groups.push(group);
    }
    group.total += 1;
    if (group.items.length < MAX_PER_PROVIDER) group.items.push(m);
  }

  function choose(model: ChatModel) {
    onSelect(model);
    setOpen(false);
    setSearch("");
  }

  const label = selected ? selected.name : loading ? "Loading models…" : "Choose a model";

  return (
    <>
      <Button
        type="button"
        variant="ghost"
        size="sm"
        onClick={() => setOpen(true)}
        className="max-w-[16rem] gap-1.5 rounded-lg font-medium normal-case tracking-normal text-muted-foreground"
      >
        <span className="truncate">{label}</span>
        <ChevronDown className="size-3.5 shrink-0" />
      </Button>

      <Dialog
        open={open}
        onOpenChange={(next) => {
          setOpen(next);
          if (!next) setSearch("");
        }}
      >
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>Choose a model</DialogTitle>
            <DialogDescription>
              Models from your connected providers. Proven models are listed first.
            </DialogDescription>
          </DialogHeader>

          {models.length === 0 ? (
            <div className="space-y-4 py-6 text-center">
              <p className="text-sm text-muted-foreground">
                {loading
                  ? "Loading your models…"
                  : "No models available yet. Connect a provider and load its models."}
              </p>
              {!loading && (
                <Button asChild className="bg-brand-gradient text-white hover:opacity-90">
                  <Link href="/dashboard/providers">Go to Providers</Link>
                </Button>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search models"
                  aria-label="Search models"
                  className="pl-9"
                />
              </div>

              <div className="max-h-[22rem] space-y-4 overflow-y-auto pr-1">
                {groups.length === 0 && (
                  <p className="py-6 text-center text-sm text-muted-foreground">No models match.</p>
                )}
                {groups.map((group) => (
                  <div key={group.provider}>
                    <p className="mb-1 px-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      {group.provider}
                    </p>
                    <ul>
                      {group.items.map((m) => {
                        const info = statusInfo(m.testStatus);
                        const isSelected = selected?.id === m.id;
                        return (
                          <li key={m.id}>
                            <button
                              type="button"
                              onClick={() => choose(m)}
                              className={cn(
                                "flex w-full items-center gap-3 rounded-lg px-2 py-2 text-left text-sm transition-colors hover:bg-accent",
                                isSelected && "bg-accent"
                              )}
                            >
                              <span className="min-w-0 flex-1">
                                <span className="block truncate font-medium">{m.name}</span>
                                {m.name !== m.modelId && (
                                  <span className="block truncate font-mono text-xs text-muted-foreground">
                                    {m.modelId}
                                  </span>
                                )}
                              </span>
                              <span
                                className={cn(
                                  "shrink-0 rounded-md px-1.5 py-0.5 text-xs",
                                  info.className
                                )}
                                title={info.hint}
                              >
                                {m.testStatus === "valid" && m.testLatencyMs !== null
                                  ? `${info.label} · ${formatLatency(m.testLatencyMs)}`
                                  : info.label}
                              </span>
                              {isSelected && <Check className="size-4 shrink-0" />}
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                    {group.total > group.items.length && (
                      <p className="px-2 pt-1 text-xs text-muted-foreground">
                        Showing {group.items.length} of {group.total}. Keep typing to narrow it down.
                      </p>
                    )}
                  </div>
                ))}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3 text-xs text-muted-foreground">
                <span>
                  {hiddenCount > 0
                    ? `${hiddenCount} models are hidden because your key cannot use them.`
                    : "Test models on the Models page to see which ones work."}
                </span>
                <Link href="/dashboard/models" className="text-primary hover:underline">
                  Manage models
                </Link>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </>
  );
}
