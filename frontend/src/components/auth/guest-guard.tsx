"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { AuthLoader } from "@/components/auth/auth-loader";
import { useAuth } from "@/components/auth/auth-provider";
import { getPostLoginPath } from "@/lib/auth-redirect";

/** Login and register pages are for signed-out visitors only. */
export function GuestGuard({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) router.replace(getPostLoginPath());
  }, [loading, user, router]);

  if (loading || user) return <AuthLoader />;
  return <>{children}</>;
}
