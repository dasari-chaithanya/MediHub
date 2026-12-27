import React from "react";
import type { Mood } from "@/types/wellness";

const MOUTHS: Record<Mood, string> = {
  1: "M13 29c3-7 11-7 14 0",
  2: "M14 28c3-4 9-4 12 0",
  3: "M14 26.5h12",
  4: "M13 24c3 5 11 5 14 0",
  5: "M12 23c1 9 15 9 16 0Z",
};

/** A face for each mood. It takes the text colour. */
export default function MoodFace({ mood, className }: { mood: Mood; className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="20" cy="20" r="17" />
      {mood === 1 && <path d="M11 13l5 2M29 13l-5 2" />}
      <path d={mood === 5 ? "M12 17c1-3 4-3 5 0M23 17c1-3 4-3 5 0" : "M14.5 17v1M25.5 17v1"} />
      <path d={MOUTHS[mood]} fill={mood === 5 ? "currentColor" : "none"} />
    </svg>
  );
}
