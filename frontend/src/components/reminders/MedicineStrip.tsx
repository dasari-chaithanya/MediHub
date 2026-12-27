"use client";

import React, { useId, useState } from "react";
import { cn, dayStart, localDate } from "@/lib/utils";
import { POCKETS, type PocketState } from "./use-history";
import styles from "./strip.module.css";

/** The hole that is left when a tablet has been pushed through the foil */
const TORN = "M97.0 50.0L89.5 59.0L90.5 69.5L80.5 74.3L79.3 86.7L67.6 86.5L60.0 93.9L50.0 89.0L39.5 95.8L32.4 86.5L21.9 85.2L19.5 74.3L7.7 70.4L10.5 59.0L5.0 50.0L12.0 41.3L7.7 29.6L18.3 24.7L21.9 14.8L33.1 14.9L39.5 4.2L50.0 9.5L60.0 6.1L66.9 14.9L79.3 13.3L81.7 24.7L90.5 30.5L88.0 41.3Z";

const TABLETS: Partial<Record<PocketState, { light: string; dark: string; line: string }>> = {
  sealed: { light: "#f4fbf8", dark: "#b3dcc9", line: "#8cc4ab" },
  today: { light: "#4fc398", dark: "#1a7c5b", line: "#145a40" },
  open: { light: "#4fc398", dark: "#1a7c5b", line: "#145a40" },
  some: { light: "#8fd6b4", dark: "#4bab84", line: "#2f8a65" },
  all: { light: "#4fc398", dark: "#1a7c5b", line: "#145a40" },
  missed: { light: "#fcdcc4", dark: "#ee9f69", line: "#c2703a" },
};

const LEFT_HALF = "M50 16a34 34 0 0 0 0 68Z";
const RIGHT_HALF = "M50 16a34 34 0 0 1 0 68Z";

/** One tablet in its bubble. It flies out when its state changes while the page is open, not when the page loads. */
function Pocket({ state }: { state: PocketState }) {
  const id = useId();
  // The state before the last change, to know which part leaves the strip
  const [seen, setSeen] = useState<{ now: PocketState; before: PocketState | null }>({ now: state, before: null });
  if (state !== seen.now) setSeen({ now: state, before: seen.now });
  const colours = TABLETS[state];
  if (!colours) {
    return (
      <svg viewBox="0 0 100 100" aria-hidden="true" className="w-full">
        <path d="M38 50h24" stroke="#a9b9b1" strokeWidth="4" strokeLinecap="round" />
      </svg>
    );
  }

  const isHalf = state === "some" || state === "open";
  const isEmpty = state === "all";
  const wasHalf = seen.before === "some" || seen.before === "open";
  const flies = seen.before !== null && seen.before !== "all" && (isEmpty || (isHalf && !wasHalf));
  const flyingHalf = isHalf ? LEFT_HALF : wasHalf ? RIGHT_HALF : null;

  return (
    <svg viewBox="0 0 100 100" aria-hidden="true" className="w-full overflow-visible">
      <defs>
        <radialGradient id={id} cx="0.35" cy="0.28" r="0.85">
          <stop offset="0" stopColor={colours.light} />
          <stop offset="1" stopColor={colours.dark} />
        </radialGradient>
      </defs>
      {state === "today" && <circle cx="50" cy="50" r="46" fill="none" stroke="#1a7c5b" strokeWidth="3" className={styles.glow} />}

      {(isHalf || isEmpty) && <path d={TORN} fill="#0c4230" stroke="#f7faf9" strokeWidth="2.5" strokeLinejoin="round" />}
      {isEmpty && (
        <path d="M34 51l11 11 21-23" pathLength={1} fill="none" stroke="#8fd6b4" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" className={flies ? styles.check : undefined} />
      )}
      {!isEmpty && (
        <>
          {!isHalf && <circle cx="50" cy="53" r="43" fill="#7f968b" opacity="0.28" />}
          {isHalf ? (
            <path d={RIGHT_HALF} fill={`url(#${id})`} />
          ) : (
            <>
              <circle cx="50" cy="50" r="42" fill="#ffffff" opacity="0.75" />
              <circle cx="50" cy="50" r="34" fill={`url(#${id})`} />
              <path d="M50 22v56" stroke={colours.line} strokeWidth="2.5" strokeLinecap="round" />
              {/* Light on the plastic bubble */}
              <path d="M20 40c4-12 12-19 23-22" stroke="#ffffff" strokeWidth="5" strokeLinecap="round" fill="none" opacity="0.9" />
            </>
          )}
        </>
      )}
      {flies && (
        <g key={state} className={styles.fly}>
          {flyingHalf ? <path d={flyingHalf} fill={`url(#${id})`} /> : (
            <>
              <circle cx="50" cy="50" r="34" fill={`url(#${id})`} />
              <path d="M50 22v56" stroke={colours.line} strokeWidth="2.5" strokeLinecap="round" />
            </>
          )}
        </g>
      )}
    </svg>
  );
}

interface MedicineStripProps {
  /** Seven days */
  dates: string[];
  stateOf: (date: string) => PocketState;
  chosen?: string | null;
  /** Makes the days with doses into buttons */
  onChoose?: (date: string) => void;
  /** Printed on the foil under a tablet */
  below?: (date: string) => React.ReactNode;
}

/** A foil strip with a tablet for each day of the week. Taking all doses of a day pushes its tablet out. */
export default function MedicineStrip({ dates, stateOf, chosen, onChoose, below }: MedicineStripProps) {
  const today = localDate();
  return (
    <div className={cn(styles.foil, "rounded-3xl p-2 sm:p-3")}>
      <ul className="grid grid-cols-4 gap-1 sm:grid-cols-7">
        {dates.map((date) => {
          const state = stateOf(date);
          const day = dayStart(date);
          const label = `${day.toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" })}, ${POCKETS[state].toLowerCase()}`;
          const content = (
            <>
              <span className={cn("text-xs font-bold", date === today ? "rounded-full bg-brand px-2.5 py-0.5 text-white" : "py-0.5 text-text-secondary")}>
                {date === today ? "Today" : day.toLocaleDateString("en-IN", { weekday: "short", day: "numeric" })}
              </span>
              <span className="w-full max-w-24 p-1">
                {/* The key keeps a tablet from flying when another week is shown */}
                <Pocket key={date} state={state} />
              </span>
              {below?.(date)}
            </>
          );
          const look = "flex h-full w-full flex-col items-center gap-1 rounded-2xl p-1.5";
          return (
            <li key={date}>
              {onChoose && state !== "none" && state !== "sealed" ? (
                <button
                  type="button"
                  aria-label={label}
                  aria-pressed={chosen === date}
                  title={label}
                  onClick={() => onChoose(date)}
                  className={cn(look, "cursor-pointer transition-colors hover:bg-white/60", chosen === date && "bg-white/80 ring-2 ring-brand")}
                >
                  {content}
                </button>
              ) : (
                <div className={look} title={label}>
                  <span className="sr-only">{label}</span>
                  {content}
                </div>
              )}
            </li>
          );
        })}
        {/* The eighth place of the two rows on a phone */}
        <li aria-hidden="true" className="flex flex-col items-center justify-center text-center text-[10px] font-bold uppercase leading-relaxed tracking-[0.2em] text-[#93a89d] sm:hidden">
          <span>Ayuva</span><span>7 days</span>
        </li>
      </ul>
    </div>
  );
}
