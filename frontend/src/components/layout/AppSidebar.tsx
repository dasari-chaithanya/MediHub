"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import AyuvaLogo from "@/components/art/AyuvaLogo";
import LotusIcon from "@/components/art/LotusIcon";
import { Reveal } from "@/components/ui/tile";
import { cn } from "@/lib/utils";
import { 
  Bell,
  ClipboardPlus,
  Home, 
  Sparkles, 
  Pill, 
  FolderHeart, 
  MapPin, 
  AlertCircle, 
  Settings, 
  LogOut, 
  ChevronDown,
  Search,
  ScanLine,
  ShieldAlert,
} from "lucide-react";
import React, { useState } from "react";

interface SidebarItem {
  name: string;
  href: string;
  icon: React.ElementType;
  subItems?: { name: string; href: string; icon: React.ElementType }[];
}

export default function AppSidebar() {
  const pathname = usePathname();
  const { logout } = useAuth();

  // Accordion menu states
  const [openMenus, setOpenMenus] = useState<Record<string, boolean>>({
    MediDex: pathname.startsWith("/medidex")
  });

  const toggleMenu = (menuName: string) => {
    setOpenMenus((prev) => ({
      ...prev,
      [menuName]: !prev[menuName]
    }));
  };

  const topNavItems: SidebarItem[] = [
    { name: "Home", href: "/dashboard", icon: Home },
    { name: "AI Assistant", href: "/assistant", icon: Sparkles },
    { 
      name: "MediDex", 
      href: "/medidex", 
      icon: Pill,
      subItems: [
        { name: "Search medicines", href: "/medidex", icon: Search },
        { name: "Scan a medicine", href: "/medidex/scan", icon: ScanLine }
      ]
    },
    { name: "Medicine Safety", href: "/medicine-safety", icon: ShieldAlert },
    { name: "Health Profile", href: "/health-profile", icon: ClipboardPlus },
    { name: "Health Locker", href: "/health-locker", icon: FolderHeart },
    { name: "Reminders", href: "/reminders", icon: Bell },
    { name: "Wellness", href: "/wellness", icon: LotusIcon },
    { name: "Find Care", href: "/find-care", icon: MapPin },
    { name: "Emergency", href: "/emergency", icon: AlertCircle },
  ];

  const bottomNavItems = [
    { name: "Settings", href: "/settings", icon: Settings },
  ];

  const renderItem = (item: SidebarItem) => {
    const isActive = pathname === item.href;
    const isParentActive = item.href !== "/dashboard" && pathname.startsWith(item.href);
    const hasSubItems = !!item.subItems;
    const isOpen = openMenus[item.name] || false;

    if (hasSubItems) {
      return (
        <div key={item.name} className="space-y-1">
          <button
            aria-expanded={isOpen}
            onClick={() => toggleMenu(item.name)}
            className={cn(
              "group w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm transition-colors text-left font-semibold cursor-pointer",
              isParentActive 
                ? "bg-brand-light text-brand" 
                : "text-text-secondary hover:bg-surface-hover hover:text-text-primary"
            )}
          >
            <div className="flex items-center gap-3">
              <item.icon className={cn("w-5 h-5", isParentActive ? "text-brand" : "text-text-muted")} />
              <span>{item.name}</span>
            </div>
            <ChevronDown className={cn("w-4 h-4 text-text-muted transition-transform duration-300", isOpen && "rotate-180")} />
          </button>

          <Reveal open={isOpen}>
            <div className="ml-5 space-y-1 border-l-2 border-brand-muted py-1 pl-4">
              {item.subItems?.map((sub) => {
                const isSubActive = pathname === sub.href;
                return (
                  <Link
                    key={sub.name}
                    href={sub.href}
                    className={cn(
                      "flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors",
                      isSubActive 
                        ? "text-brand font-bold bg-brand-light/50" 
                        : "text-text-secondary font-medium hover:text-text-primary hover:bg-surface-hover"
                    )}
                  >
                    <sub.icon className={cn("w-3.5 h-3.5", isSubActive ? "text-brand" : "text-text-muted")} />
                    <span>{sub.name}</span>
                  </Link>
                );
              })}
            </div>
          </Reveal>
        </div>
      );
    }

    return (
      <Link
        key={item.name}
        href={item.href}
        aria-current={isActive ? "page" : undefined}
        className={cn(
          "flex items-center justify-between px-3 py-2.5 rounded-lg text-sm transition-colors relative group font-semibold",
          item.name === "Emergency" 
            ? "text-danger bg-danger-light/50 border border-danger/10 hover:bg-danger-light" 
            : isActive 
              ? "bg-brand-dark text-white" 
              : "text-text-secondary hover:bg-surface-hover hover:text-text-primary"
        )}
      >
        <div className="flex items-center gap-3">
          <item.icon className={cn(
            "w-5 h-5 transition-transform duration-300 group-hover:scale-110 group-hover:-rotate-6",
            item.name === "Emergency" 
              ? "text-danger" 
              : isActive 
                ? "text-mint" 
                : "text-text-muted"
          )} />
          <span>{item.name}</span>
        </div>
      </Link>
    );
  };

  return (
    <aside className="w-72 bg-sidebar-bg border-r border-border flex flex-col h-screen sticky top-0 overflow-y-auto select-none justify-between shrink-0">
      <div>
        <Link href="/dashboard" className="flex h-20 items-center gap-3 border-b border-border px-6">
          <AyuvaLogo className="h-11 w-11 shrink-0" />
          <span>
            <span className="block text-xl font-extrabold leading-none tracking-tight text-brand-dark">AYUVA</span>
            <span className="mt-1 block text-xs font-medium text-text-secondary">Health Companion</span>
          </span>
        </Link>

        {/* Navigation items */}
        <nav aria-label="Main" className="px-4 py-5 space-y-1">
          {topNavItems.map(renderItem)}

          <div className="my-4 border-t border-border" />

          {bottomNavItems.map(renderItem)}

          {/* Log out button */}
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-text-secondary font-semibold hover:bg-surface-hover hover:text-text-primary transition-colors text-left cursor-pointer"
          >
            <LogOut className="w-5 h-5 text-text-muted" />
            <span>Log out</span>
          </button>
        </nav>
      </div>
    </aside>
  );
}
