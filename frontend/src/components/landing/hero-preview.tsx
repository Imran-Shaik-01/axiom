"use client";

import { motion } from "motion/react";
import { AlertTriangle, ArrowRightLeft } from "lucide-react";
import { providerUsage, type ProviderStatus } from "@/lib/mock-data";
import { cn } from "@/lib/utils";

const barColor: Record<ProviderStatus, string> = {
  healthy: "bg-success",
  warning: "bg-warning",
  limited: "bg-destructive",
};

const timeline = [
  { type: "user", text: "Summarize this 40-page report and draft action items." },
  { type: "ai", text: "Analyzing section 3 of 8 on Groq…" },
  { type: "alert", text: "Groq rate limit reached" },
  { type: "switch", text: "Switched to Gemini · context preserved" },
  { type: "ai", text: "Continuing from section 3. Key risks identified so far…" },
] as const;

export function HeroPreview() {
  return (
    <div className="glow mx-auto mt-16 max-w-5xl overflow-hidden rounded-2xl border bg-card/80 backdrop-blur">
      {/* window bar */}
      <div className="flex items-center gap-2 border-b px-4 py-3">
        <span className="size-3 rounded-full bg-destructive/70" />
        <span className="size-3 rounded-full bg-warning/70" />
        <span className="size-3 rounded-full bg-success/70" />
        <span className="ml-3 text-xs text-muted-foreground">Axiom · Workspace</span>
      </div>

      <div className="grid md:grid-cols-[260px_1fr]">
        {/* provider usage */}
        <div className="border-b p-5 md:border-b-0 md:border-r">
          <p className="mb-4 text-xs font-semibold uppercase tracking-widest text-muted-foreground">
            Connected providers
          </p>
          <div className="space-y-4">
            {providerUsage.map((p, i) => (
              <div key={p.name}>
                <div className="mb-1.5 flex items-center justify-between text-sm">
                  <span>{p.name}</span>
                  <span className="text-xs text-muted-foreground">{p.label}</span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                  <motion.div
                    className={cn("h-full rounded-full", barColor[p.status])}
                    initial={{ width: 0 }}
                    animate={{ width: `${p.used}%` }}
                    transition={{ duration: 0.9, delay: 0.4 + i * 0.1, ease: "easeOut" }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* chat timeline */}
        <div className="space-y-3 p-5 text-left">
          {timeline.map((item, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.6 + i * 0.5 }}
            >
              {item.type === "user" && (
                <div className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-primary/15 px-4 py-2.5 text-sm">
                  {item.text}
                </div>
              )}
              {item.type === "ai" && (
                <div className="w-fit max-w-[85%] rounded-2xl rounded-bl-sm bg-muted px-4 py-2.5 text-sm">
                  {item.text}
                </div>
              )}
              {item.type === "alert" && (
                <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
                  <AlertTriangle className="size-3.5" /> {item.text}
                </div>
              )}
              {item.type === "switch" && (
                <div className="flex items-center gap-2 rounded-lg border border-success/30 bg-success/10 px-3 py-2 text-xs text-success">
                  <ArrowRightLeft className="size-3.5" /> {item.text}
                </div>
              )}
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
}
