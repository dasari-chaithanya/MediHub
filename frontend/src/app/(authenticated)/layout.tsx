"use client";

import React, { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import AppSidebar from "@/components/layout/AppSidebar";
import AppHeader from "@/components/layout/AppHeader";
import DueBanner from "@/components/reminders/DueBanner";
import { DosesProvider } from "@/lib/doses-context";

export default function AuthenticatedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  useEffect(() => {
    if (!isLoading && !user) {
      router.replace("/login");
    }
  }, [user, isLoading, router]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 rounded-full border-4 border-brand-light border-t-brand animate-spin" />
          <p className="text-xs font-semibold text-text-secondary">Checking your sign-in…</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return null; // Will redirect in useEffect
  }

  return (
    <DosesProvider key={user.user_id}>
    <div className="flex h-screen bg-background overflow-hidden print:block print:h-auto print:overflow-visible">
      {/* Persistent Sidebar on Desktop */}
      <div className="hidden md:block print:hidden">
        <AppSidebar />
      </div>

      {/* The same sidebar as a drawer on phones */}
      {isMenuOpen && (
        <div className="fixed inset-0 z-50 flex animate-fade-in md:hidden">
          <div
            onClick={(e) => {
              // Close after a link is followed, not when a group is opened
              if ((e.target as HTMLElement).closest("a")) setIsMenuOpen(false);
            }}
          >
            <AppSidebar />
          </div>
          <button aria-label="Close menu" onClick={() => setIsMenuOpen(false)} className="flex-1 bg-brand-dark/50" />
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex flex-col flex-1 min-w-0 h-full overflow-hidden print:block print:overflow-visible">
        <div className="contents print:hidden">
          <AppHeader onMenu={() => setIsMenuOpen(true)} />
          <DueBanner />
        </div>

        {/* Scrollable Viewport */}
        <main className="flex-1 overflow-y-auto print:overflow-visible p-4 sm:p-6 md:px-10 md:py-8">
          {/* The key plays the entrance again for each new page */}
          <div key={pathname} className="w-full animate-page">
            {children}
          </div>
        </main>
      </div>
    </div>
    </DosesProvider>
  );
}
