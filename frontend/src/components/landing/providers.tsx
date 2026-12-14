import { Reveal } from "@/components/reveal";
import { SectionHeading } from "@/components/section-heading";
import { supportedProviders } from "@/lib/mock-data";

export function Providers() {
  return (
    <section id="providers" className="px-6 py-24">
      <div className="mx-auto max-w-4xl">
        <SectionHeading
          eyebrow="Providers"
          title="Works with the models you already use"
          description="Start with these providers. More are on the way."
        />

        <Reveal className="mt-12 flex flex-wrap items-center justify-center gap-3">
          {supportedProviders.map((name) => (
            <div
              key={name}
              className="rounded-full border bg-card px-6 py-3 text-sm font-medium transition-colors hover:border-primary/50 hover:bg-accent"
            >
              {name}
            </div>
          ))}
          <div className="rounded-full border border-dashed px-6 py-3 text-sm text-muted-foreground">
            + more soon
          </div>
        </Reveal>
      </div>
    </section>
  );
}
