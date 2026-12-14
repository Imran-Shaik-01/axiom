import {
  Activity,
  Bell,
  KeyRound,
  LayoutDashboard,
  RefreshCcw,
  ShieldCheck,
} from "lucide-react";
import { Reveal } from "@/components/reveal";
import { SectionHeading } from "@/components/section-heading";

const features = [
  {
    icon: KeyRound,
    title: "Bring your own keys",
    description:
      "Connect Groq, Gemini, OpenRouter, OpenAI and Anthropic with your own API keys. No lock-in to a single provider.",
  },
  {
    icon: Activity,
    title: "Live usage intelligence",
    description:
      "See token consumption for every connected key, with clear charts and per-provider breakdowns.",
  },
  {
    icon: Bell,
    title: "Early limit warnings",
    description:
      "Get notified when a provider is approaching its quota, before your work is interrupted.",
  },
  {
    icon: RefreshCcw,
    title: "Resilient fallback",
    description:
      "If a quota runs out or a rate limit hits mid-task, Axiom continues on another eligible model.",
  },
  {
    icon: ShieldCheck,
    title: "Secure by design",
    description:
      "API keys are encrypted at rest and never exposed to the browser, logs or error messages.",
  },
  {
    icon: LayoutDashboard,
    title: "One unified workspace",
    description:
      "Chat with any connected model from a single, fast interface with full conversation history.",
  },
];

export function Features() {
  return (
    <section id="features" className="px-6 py-24">
      <div className="mx-auto max-w-6xl">
        <SectionHeading
          eyebrow="Features"
          title="Everything you need to run AI reliably"
          description="Axiom gives you visibility and resilience across all your AI providers in one place."
        />

        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((f, i) => (
            <Reveal key={f.title} delay={i * 0.06}>
              <div className="group h-full rounded-2xl border bg-card/60 p-6 transition-all duration-300 hover:-translate-y-1 hover:border-primary/40 hover:shadow-lg">
                <div className="bg-brand-gradient mb-5 grid size-11 place-items-center rounded-xl text-white transition-transform group-hover:scale-110">
                  <f.icon className="size-5" />
                </div>
                <h3 className="text-lg font-semibold">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                  {f.description}
                </p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
