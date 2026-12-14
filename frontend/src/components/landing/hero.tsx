"use client";

import Link from "next/link";
import { motion } from "motion/react";
import { ArrowRight, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { HeroPreview } from "@/components/landing/hero-preview";

export function Hero() {
  return (
    <section className="relative overflow-hidden px-6 pb-24 pt-32 sm:pt-40">
      <div className="bg-grid absolute inset-0 -z-10 [mask-image:radial-gradient(ellipse_at_top,black,transparent_70%)]" />
      <div className="bg-brand-gradient absolute left-1/2 top-0 -z-10 h-72 w-[40rem] -translate-x-1/2 rounded-full opacity-20 blur-3xl" />

      <div className="mx-auto max-w-4xl text-center">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <Badge variant="secondary" className="gap-1.5 px-3 py-1">
            <Sparkles className="size-3" /> Bring your own API keys
          </Badge>
        </motion.div>

        <motion.h1
          className="mt-6 text-4xl font-bold sm:text-6xl lg:text-7xl"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.1 }}
        >
          One platform.
          <br />
          <span className="text-gradient">Every AI model.</span>
        </motion.h1>

        <motion.p
          className="mx-auto mt-6 max-w-2xl text-base text-muted-foreground sm:text-lg"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
        >
          Connect multiple AI providers, watch your usage in real time, and keep
          tasks running when a quota runs out or a rate limit hits. Axiom
          continues your work on another model without losing context.
        </motion.p>

        <motion.div
          className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
        >
          <Button
            size="lg"
            asChild
            className="bg-brand-gradient glow text-white hover:opacity-90"
          >
            <Link href="/register">
              Get started free <ArrowRight className="size-4" />
            </Link>
          </Button>
          <Button size="lg" variant="outline" asChild>
            <a href="#how-it-works">See how it works</a>
          </Button>
        </motion.div>
      </div>

      <HeroPreview />
    </section>
  );
}
