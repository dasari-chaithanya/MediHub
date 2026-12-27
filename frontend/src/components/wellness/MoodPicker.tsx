import React from "react";
import { cn } from "@/lib/utils";
import { MOODS, type Mood } from "@/types/wellness";
import MoodFace from "./MoodFace";

/** Five faces. Choosing the chosen one again clears it. */
export default function MoodPicker({ mood, onChange }: { mood: Mood | null; onChange: (mood: Mood | null) => void }) {
  return (
    <div role="group" aria-label="Mood" className="grid grid-cols-5 gap-1.5 sm:gap-2">
      {([1, 2, 3, 4, 5] as const).map((value) => (
        <button
          key={value}
          type="button"
          aria-pressed={mood === value}
          onClick={() => onChange(mood === value ? null : value)}
          className={cn(
            "flex min-w-0 cursor-pointer flex-col items-center gap-1.5 rounded-2xl px-1 py-3 text-center text-xs font-semibold leading-tight transition-[color,background-color,transform] duration-200 active:scale-[0.94]",
            mood === value ? "bg-[#6b3fa0] text-white" : "bg-[#f3ebf9] text-[#6b3fa0] hover:bg-[#e8daf4]"
          )}
        >
          <MoodFace mood={value} className="h-8 w-8" />
          {MOODS[value]}
        </button>
      ))}
    </div>
  );
}
