"use client";

import { usePathname } from "next/navigation";
import Link from "next/link";
import { Bell } from "lucide-react";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";
import { allNav } from "@/lib/nav";
import { useChatStore } from "@/lib/chat-store";

export function DashboardHeader() {
  const pathname = usePathname();
  const chatTitle = useChatStore(
    (s) => s.conversations.find((c) => c.id === s.activeId)?.title ?? "New chat"
  );

  const onChat = pathname.startsWith("/dashboard/chat");
  const current =
    [...allNav]
      .sort((a, b) => b.href.length - a.href.length)
      .find((n) =>
        n.href === "/dashboard" ? pathname === n.href : pathname.startsWith(n.href)
      )?.title ?? "Dashboard";

  return (
    <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center gap-2 border-b bg-background/80 px-4 backdrop-blur-xl">
      <SidebarTrigger className="-ml-1" />
      <Separator orientation="vertical" className="mr-2 h-5" />
      <h1 className="truncate font-heading text-lg font-semibold">
        {onChat ? chatTitle : current}
      </h1>

      <div className="ml-auto flex items-center gap-1">
        <Button variant="ghost" size="icon" asChild className="relative" aria-label="Alerts">
          <Link href="/dashboard/alerts">
            <Bell className="size-4" />
            <span className="absolute right-2 top-2 size-2 rounded-full bg-destructive" />
          </Link>
        </Button>
        <ThemeToggle />
      </div>
    </header>
  );
}
