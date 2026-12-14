"use client";

import { useState, useSyncExternalStore } from "react";
import { useTheme } from "next-themes";
import { toast } from "sonner";
import { ArrowDown, ArrowUp, Monitor, Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ProfileCard } from "@/components/dashboard/profile-card";
import { cn } from "@/lib/utils";

const themes = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
];

export function SettingsForm() {
  const { theme, setTheme } = useTheme();
  const mounted = useSyncExternalStore(
    () => () => {},
    () => true,
    () => false
  );

  const [autoFallback, setAutoFallback] = useState(true);
  const [preserveContext, setPreserveContext] = useState(true);
  const [notify, setNotify] = useState(true);
  const [threshold, setThreshold] = useState(80);
  const [order, setOrder] = useState(["Google Gemini", "Groq", "OpenRouter", "OpenAI", "Anthropic"]);

  function move(index: number, dir: -1 | 1) {
    const next = [...order];
    const target = index + dir;
    if (target < 0 || target >= next.length) return;
    [next[index], next[target]] = [next[target], next[index]];
    setOrder(next);
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <ProfileCard />

      {/* Appearance */}
      <Card>
        <CardHeader>
          <CardTitle>Appearance</CardTitle>
          <CardDescription>Choose how Axiom looks on your device.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-3 gap-3">
            {themes.map((t) => (
              <button
                key={t.value}
                onClick={() => setTheme(t.value)}
                className={cn(
                  "flex flex-col items-center gap-2 rounded-xl border p-4 text-sm transition-colors hover:bg-accent",
                  mounted && theme === t.value && "border-primary bg-primary/10"
                )}
              >
                <t.icon className="size-5" />
                {t.label}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Fallback */}
      <Card>
        <CardHeader>
          <CardTitle>Fallback &amp; notifications</CardTitle>
          <CardDescription>
            Control what happens when a provider runs out of quota.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="text-sm font-medium">Automatic fallback</p>
              <p className="text-sm text-muted-foreground">
                Continue on another connected model when a limit is reached.
              </p>
            </div>
            <Switch checked={autoFallback} onCheckedChange={setAutoFallback} />
          </div>

          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="text-sm font-medium">Preserve conversation context</p>
              <p className="text-sm text-muted-foreground">
                Carry your history over when switching models.
              </p>
            </div>
            <Switch checked={preserveContext} onCheckedChange={setPreserveContext} />
          </div>

          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="text-sm font-medium">Usage warnings</p>
              <p className="text-sm text-muted-foreground">
                Notify me before a provider reaches its limit.
              </p>
            </div>
            <Switch checked={notify} onCheckedChange={setNotify} />
          </div>

          <div className={cn("space-y-3", !notify && "pointer-events-none opacity-50")}>
            <div className="flex items-center justify-between">
              <Label htmlFor="threshold">Warning threshold</Label>
              <span className="text-sm font-medium">{threshold}%</span>
            </div>
            <input
              id="threshold"
              type="range"
              min={50}
              max={95}
              step={5}
              value={threshold}
              onChange={(e) => setThreshold(Number(e.target.value))}
              className="w-full accent-[var(--primary)]"
            />
          </div>

          <div className={cn("space-y-3", !autoFallback && "pointer-events-none opacity-50")}>
            <p className="text-sm font-medium">Fallback priority</p>
            <ol className="space-y-2">
              {order.map((name, i) => (
                <li
                  key={name}
                  className="flex items-center gap-3 rounded-lg border bg-background px-3 py-2"
                >
                  <span className="grid size-6 place-items-center rounded-md bg-muted text-xs font-semibold">
                    {i + 1}
                  </span>
                  <span className="flex-1 text-sm">{name}</span>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Move ${name} up`}
                    disabled={i === 0}
                    onClick={() => move(i, -1)}
                  >
                    <ArrowUp className="size-4" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Move ${name} down`}
                    disabled={i === order.length - 1}
                    onClick={() => move(i, 1)}
                  >
                    <ArrowDown className="size-4" />
                  </Button>
                </li>
              ))}
            </ol>
          </div>
        </CardContent>
      </Card>

      <div className="flex justify-end">
        <Button
          className="bg-brand-gradient text-white hover:opacity-90"
          onClick={() =>
            toast.success("Preferences saved", {
              description: "Demo only. Fallback preferences aren't stored yet.",
            })
          }
        >
          Save preferences
        </Button>
      </div>
    </div>
  );
}
