import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Reveal } from "@/components/reveal";

export function Cta() {
  return (
    <section className="px-6 pb-24">
      <Reveal>
        <div className="bg-brand-gradient glow relative mx-auto max-w-5xl overflow-hidden rounded-3xl px-8 py-16 text-center text-white">
          <div className="bg-grid absolute inset-0 opacity-30" />
          <div className="relative">
            <h2 className="text-3xl font-bold sm:text-4xl">
              Ready to stop worrying about limits?
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-white/85">
              Create your Axiom account and connect your first provider in
              minutes.
            </p>
            <Button
              size="lg"
              asChild
              className="mt-8 bg-white text-black hover:bg-white/90"
            >
              <Link href="/register">
                Get started free <ArrowRight className="size-4" />
              </Link>
            </Button>
          </div>
        </div>
      </Reveal>
    </section>
  );
}
