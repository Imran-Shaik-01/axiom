import { Reveal } from "@/components/reveal";
import { SectionHeading } from "@/components/section-heading";

const steps = [
  {
    title: "Connect your providers",
    description:
      "Add API keys from the providers you already use. Axiom validates and stores them securely.",
  },
  {
    title: "Work with any model",
    description:
      "Pick a model and start chatting. Axiom tracks usage for every key in the background.",
  },
  {
    title: "Stay uninterrupted",
    description:
      "When a limit is reached, Axiom switches to another connected model and continues from where you left off.",
  },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="bg-muted/30 px-6 py-24">
      <div className="mx-auto max-w-6xl">
        <SectionHeading
          eyebrow="How it works"
          title="From setup to seamless in three steps"
          description="No complicated configuration. Connect, chat, and let Axiom handle the rest."
        />

        <div className="mt-14 grid gap-6 md:grid-cols-3">
          {steps.map((s, i) => (
            <Reveal key={s.title} delay={i * 0.1}>
              <div className="relative h-full rounded-2xl border bg-card p-7">
                <span className="text-gradient font-heading text-5xl font-bold">
                  0{i + 1}
                </span>
                <h3 className="mt-4 text-lg font-semibold">{s.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                  {s.description}
                </p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
