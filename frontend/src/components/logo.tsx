import Link from "next/link";
import { Hexagon } from "lucide-react";
import { cn } from "@/lib/utils";

export function Logo({ className }: { className?: string }) {
  return (
    <Link
      href="/"
      className={cn("flex items-center gap-2 font-heading text-xl font-semibold", className)}
    >
      <span className="bg-brand-gradient glow grid size-8 place-items-center rounded-lg">
        <Hexagon className="size-4 text-white" strokeWidth={2.5} />
      </span>
      Axiom
    </Link>
  );
}
