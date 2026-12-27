import React from "react";
import styles from "@/components/ui/motion.module.css";
import { cn } from "@/lib/utils";

/** How many of today's doses are taken. The text beside it says the same, so it is hidden from screen readers. */
export default function DoseRing({ taken, total }: { taken: number; total: number }) {
  return (
    <span className="relative flex h-20 w-20 shrink-0 items-center justify-center" aria-hidden="true">
      <svg viewBox="0 0 80 80" className="absolute inset-0 -rotate-90">
        <circle cx="40" cy="40" r="34" fill="none" strokeWidth="8" className="stroke-mint" />
        {taken > 0 && (
          <circle
            cx="40"
            cy="40"
            r="34"
            fill="none"
            strokeWidth="8"
            strokeLinecap="round"
            pathLength={1}
            strokeDashoffset={1 - taken / total}
            className={cn(styles.ring, "stroke-brand")}
          />
        )}
      </svg>
      <span className="text-xl font-extrabold text-text-primary">{total ? `${taken}/${total}` : "–"}</span>
    </span>
  );
}
