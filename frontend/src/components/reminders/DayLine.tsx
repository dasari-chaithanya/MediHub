"use client";

import React, { useEffect, useState } from "react";
import { Check, Minus, Pill } from "lucide-react";
import { cn, formatTime } from "@/lib/utils";
import type { Dose } from "@/types/reminder";
import styles from "@/components/ui/motion.module.css";

const HOURS = ["12 AM", "6 AM", "12 PM", "6 PM", "12 AM"];
/** Doses closer than this share of the day are put above each other */
const CLOSE = 9;

const minutes = (time: string) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5));
const toPercent = (minute: number) => (minute / 1440) * 100;

/** Today from midnight to midnight, with every dose at its time. The list under it says the same in words. */
export default function DayLine({ doses, due }: { doses: Dose[]; due: Dose[] }) {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 30 * 1000);
    return () => clearInterval(timer);
  }, []);
  const passed = toPercent(now.getHours() * 60 + now.getMinutes());

  // Each dose goes in the lowest row that has room at its time
  const rowEnds: number[] = [];
  const placed = doses.map((dose) => {
    const left = toPercent(minutes(dose.time));
    const free = rowEnds.findIndex((end) => left - end >= CLOSE);
    const row = free === -1 ? rowEnds.length : free;
    rowEnds[row] = left;
    return { dose, left, row };
  });

  return (
    <div aria-hidden="true" className="px-4">
      <div className="relative" style={{ height: `${Math.max(1, rowEnds.length) * 38 + 14}px` }}>
        <div className="absolute inset-x-0 bottom-0 h-2 rounded-full bg-white/15">
          <div className="h-full rounded-full bg-[#5fc498]" style={{ width: `${passed}%` }} />
        </div>
        <div className="absolute -bottom-1 h-4 w-4 -translate-x-1/2 rounded-full border-4 border-brand-dark bg-white" style={{ left: `${passed}%` }} />
        {placed.map(({ dose, left, row }, i) => {
          const isDue = due.includes(dose);
          return (
            <div
              key={`${dose.reminder_id}-${dose.time}`}
              title={`${dose.medicine_name}, ${formatTime(dose.time)}`}
              className="absolute -translate-x-1/2"
              style={{ left: `${left}%`, bottom: `${row * 38 + 16}px` }}
            >
              <span
                className={cn(
                  styles.drop,
                  "flex h-8 w-8 items-center justify-center rounded-full transition-colors duration-500",
                  dose.status === "taken" ? "bg-[#8fd6b4] text-brand-dark" : isDue ? "bg-[#f7b27a] text-[#5c2502]" : dose.status ? "bg-white/20 text-white" : "bg-white text-brand-dark"
                )}
                style={{ "--order": i } as React.CSSProperties}
              >
                {dose.status === "taken" ? <Check className="h-4 w-4" strokeWidth={3} /> : dose.status ? <Minus className="h-4 w-4" /> : <Pill className="h-4 w-4" />}
              </span>
            </div>
          );
        })}
      </div>
      <div className="-mx-4 mt-3 flex justify-between text-xs font-medium text-mint">
        {HOURS.map((hour, i) => (
          <span key={i}>{hour}</span>
        ))}
      </div>
    </div>
  );
}
