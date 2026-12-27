"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell } from "lucide-react";
import { useDoses } from "@/lib/doses-context";
import { formatTime } from "@/lib/utils";

/** Shown on every page while a dose is due. The dashboard and reminders pages list the doses themselves. */
export default function DueBanner() {
  const { due } = useDoses();
  const pathname = usePathname();
  if (!due.length || pathname === "/dashboard" || pathname === "/reminders") return null;

  return (
    <Link
      href="/reminders"
      role="status"
      className="flex items-center gap-3 px-5 md:px-10 py-3 bg-[#fef1e8] border-b border-[#f7d3b8] text-sm font-semibold text-[#7c3203] hover:bg-[#fde6d5] transition-colors"
    >
      <Bell className="w-4 h-4 shrink-0" />
      <span>
        {due.length === 1 ? `${due[0].medicine_name} was due at ${formatTime(due[0].time)}.` : `${due.length} doses are due.`}{" "}
        <span className="underline">Mark as taken</span>
      </span>
    </Link>
  );
}
