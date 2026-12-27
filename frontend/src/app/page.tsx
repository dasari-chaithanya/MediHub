"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

export default function RootPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading) {
      if (user) {
        router.replace("/dashboard");
      } else {
        router.replace("/login");
      }
    }
  }, [user, isLoading, router]);

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center">
      <div className="flex flex-col items-center gap-3">
        {/* Loading Indicator */}
        <div className="w-12 h-12 rounded-full border-4 border-brand-light border-t-brand animate-spin" />
        <p className="text-sm font-medium text-text-secondary">Loading Ayuva…</p>
      </div>
    </div>
  );
}
