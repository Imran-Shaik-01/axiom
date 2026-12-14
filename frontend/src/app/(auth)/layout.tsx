import { ArrowRightLeft, KeyRound, ShieldCheck } from "lucide-react";
import { GuestGuard } from "@/components/auth/guest-guard";
import { Logo } from "@/components/logo";
import { ThemeToggle } from "@/components/theme-toggle";

const points = [
  { icon: KeyRound, text: "Bring your own keys from five providers" },
  { icon: ArrowRightLeft, text: "Automatic fallback when a limit is reached" },
  { icon: ShieldCheck, text: "Encrypted key storage, never exposed to the browser" },
];

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      {/* Form side */}
      <div className="flex flex-col px-6 py-6 sm:px-10">
        <div className="flex items-center justify-between">
          <Logo />
          <ThemeToggle />
        </div>
        <div className="flex flex-1 items-center justify-center py-10">
          <div className="w-full max-w-sm">
            <GuestGuard>{children}</GuestGuard>
          </div>
        </div>
      </div>

      {/* Brand side */}
      <div className="bg-brand-gradient relative hidden overflow-hidden lg:block">
        <div className="bg-grid absolute inset-0 opacity-30 [mask-image:radial-gradient(ellipse_at_center,black,transparent_80%)]" />
        <div className="relative flex h-full flex-col justify-between p-12 text-white">
          <div />
          <div className="space-y-8">
            <h2 className="text-4xl font-bold leading-tight">
              Never lose your place when a limit hits.
            </h2>
            <ul className="space-y-4">
              {points.map((p) => (
                <li key={p.text} className="flex items-center gap-3 text-white/90">
                  <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-white/15 backdrop-blur">
                    <p.icon className="size-4" />
                  </span>
                  {p.text}
                </li>
              ))}
            </ul>

            <div className="max-w-sm rounded-2xl border border-white/20 bg-white/10 p-4 text-sm backdrop-blur">
              <p className="flex items-center gap-2 text-white/80">
                <ArrowRightLeft className="size-4" /> Groq rate limit reached
              </p>
              <p className="mt-1 font-medium">Switched to Gemini · context preserved</p>
            </div>
          </div>
          <p className="text-xs text-white/70">© 2026 Axiom</p>
        </div>
      </div>
    </div>
  );
}
