"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { AuthLoader } from "@/components/auth/auth-loader";
import { useAuth } from "@/components/auth/auth-provider";

/** Shows its children only to signed-in users. Everyone else goes to /login. */
export function AuthGuard({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !user) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [loading, user, router, pathname]);

  if (loading || !user) return <AuthLoader />;
  return <>{children}</>;
}
