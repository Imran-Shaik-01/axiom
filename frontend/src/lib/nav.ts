import {
  Bell,
  BarChart3,
  Cpu,
  KeyRound,
  LayoutDashboard,
  MessageSquare,
  Settings,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  title: string;
  href: string;
  icon: LucideIcon;
}

export const mainNav: NavItem[] = [
  { title: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { title: "Chat", href: "/dashboard/chat", icon: MessageSquare },
  { title: "Providers", href: "/dashboard/providers", icon: KeyRound },
  { title: "Models", href: "/dashboard/models", icon: Cpu },
  { title: "Usage", href: "/dashboard/usage", icon: BarChart3 },
  { title: "Alerts", href: "/dashboard/alerts", icon: Bell },
];

// Settings is reached from the profile menu (bottom of the sidebar),
// so it is not part of the sidebar list. It is kept here for page titles.
export const allNav: NavItem[] = [
  ...mainNav,
  { title: "Settings", href: "/dashboard/settings", icon: Settings },
];
