"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { useDoses } from "@/lib/doses-context";
import { cn } from "@/lib/utils";
import motion from "@/components/ui/motion.module.css";
import { Search, Bell, Menu, LogOut, Settings } from "lucide-react";
import { 
  DropdownMenu, 
  DropdownMenuContent, 
  DropdownMenuItem, 
  DropdownMenuSeparator, 
  DropdownMenuTrigger 
} from "@/components/ui/dropdown-menu";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";

export default function AppHeader({ onMenu }: { onMenu: () => void }) {
  const router = useRouter();
  const { user, logout } = useAuth();
  const { due } = useDoses();
  const [searchQuery, setSearchQuery] = useState("");

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const query = searchQuery.trim().toLowerCase();
    if (!query) return;
    if (/record|document|vaccination|prescription|report/.test(query)) {
      router.push("/health-locker");
    } else {
      router.push(`/medidex?q=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  return (
    <header className="h-20 shrink-0 bg-surface border-b border-border px-4 md:px-10 sticky top-0 z-30 flex items-center">
      <div className="flex items-center gap-2 md:gap-6 w-full">
          <button
            onClick={onMenu}
            aria-label="Open menu"
            className="md:hidden shrink-0 w-10 h-10 -ml-2 rounded-full flex items-center justify-center text-text-secondary hover:bg-surface-muted"
          >
            <Menu className="w-5 h-5" />
          </button>

        {/* Search */}
        <div className="flex-1 min-w-0">
          <form onSubmit={handleSearchSubmit} role="search" className="group w-full max-w-xl relative">
            <Search className="w-5 h-5 text-text-muted absolute left-4 top-1/2 -translate-y-1/2 transition-colors group-focus-within:text-brand" />
            <input
              type="search"
              aria-label="Search medicines or records"
              placeholder="Medicines or records"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full h-12 pl-11 pr-2 md:pl-12 md:pr-4 bg-surface-muted text-sm text-text-primary placeholder:text-text-muted rounded-full border border-transparent focus:bg-surface focus:border-brand focus:ring-4 focus:ring-brand-light focus:outline-none transition-[box-shadow,background-color,border-color] font-medium"
            />
          </form>
        </div>

        {/* Doses and account */}
        <div className="flex shrink-0 items-center gap-2 md:gap-4">
          {/* Doses that are due */}
          <button
            onClick={() => router.push("/reminders")}
            aria-label={due.length ? `Reminders, ${due.length} due` : "Reminders"}
            className="relative w-10 h-10 rounded-full flex items-center justify-center text-text-secondary hover:bg-surface-muted transition-colors"
          >
            <Bell className={cn("w-5 h-5", due.length > 0 && motion.ringing)} />
            {due.length > 0 && (
              <span className="absolute top-1 right-1 min-w-4.5 h-4.5 px-1 bg-danger text-[10px] text-white font-bold rounded-full flex items-center justify-center">
                {due.length}
              </span>
            )}
          </button>

          <div className="w-[1px] h-6 bg-border" />

          {/* User Profile Dropdown */}
          <DropdownMenu>
            <DropdownMenuTrigger className="flex items-center gap-3 cursor-pointer rounded-full select-none">
              <Avatar className="w-9 h-9 border border-border">
                <AvatarFallback className="bg-brand-dark text-mint font-bold text-sm">
                  {user?.name?.[0]?.toUpperCase() || "A"}
                </AvatarFallback>
              </Avatar>
              <div className="hidden lg:block max-w-44 truncate">
                <span className="text-sm font-semibold text-text-primary leading-none">
                  {user?.name}
                </span>
              </div>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-60 mt-1 p-1.5">
              <div className="px-3 py-2 text-xs text-text-secondary border-b border-border mb-1">
                Signed in as <span className="font-semibold text-text-primary">{user?.email}</span>
              </div>
              <DropdownMenuItem 
                onClick={() => router.push("/settings")}
                className="flex items-center gap-2 px-3 py-2 text-sm text-text-secondary hover:text-text-primary hover:bg-surface-hover rounded-md cursor-pointer transition-colors"
              >
                <Settings className="w-4 h-4" />
                <span>Account and settings</span>
              </DropdownMenuItem>
              <DropdownMenuSeparator className="h-[1px] bg-border my-1" />
              <DropdownMenuItem 
                onClick={logout}
                className="flex items-center gap-2 px-3 py-2 text-sm text-danger hover:bg-danger-light rounded-md cursor-pointer transition-colors"
              >
                <LogOut className="w-4 h-4" />
                <span>Log out</span>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  );
}
