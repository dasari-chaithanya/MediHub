import React from "react";
import { CalendarDays } from "lucide-react";
import { Tile } from "@/components/ui/tile";
import { cn, dayStart } from "@/lib/utils";
import { MOODS, type WellnessDay } from "@/types/wellness";
import MoodFace from "./MoodFace";

const HEIGHT = 56;

/** Seven days side by side, one row for each measure. Choosing a day opens it in the check-in. */
export default function WeekTile({ days, chosen, onChoose, order, className }: {
  days: WellnessDay[];
  chosen: string;
  onChoose: (day: string) => void;
  order: number;
  className?: string;
}) {
  const known = (values: (number | null)[]) => values.filter((v): v is number => v !== null);
  const sleep = known(days.map((d) => d.sleep_hours));
  const water = known(days.map((d) => d.water_glasses));
  const breathing = days.reduce((sum, d) => sum + d.breathing_minutes, 0);
  const average = (values: number[]) => (values.reduce((a, b) => a + b, 0) / values.length).toFixed(1).replace(/\.0$/, "");

  const facts = [
    sleep.length > 1 && `Slept ${average(sleep)} h a night on average, over ${sleep.length} nights.`,
    breathing > 0 && `${breathing} ${breathing === 1 ? "minute" : "minutes"} of breathing exercise.`,
  ].filter(Boolean);

  return (
    <Tile title="Your last 7 days" icon={CalendarDays} tone="green" order={order} className={className}>
      <div className="grid grid-cols-7 gap-1">
        {days.map((day) => {
          const date = dayStart(day.date);
          const label = [
            date.toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" }),
            day.mood ? `mood ${MOODS[day.mood].toLowerCase()}` : "no mood",
            day.sleep_hours !== null ? `${day.sleep_hours} hours of sleep` : "no sleep filled in",
            day.water_glasses !== null ? `${day.water_glasses} glasses of water` : "no water filled in",
          ].join(", ");
          return (
            <button
              key={day.date}
              type="button"
              aria-label={label}
              title={label}
              aria-pressed={chosen === day.date}
              onClick={() => onChoose(day.date)}
              className={cn(
                "flex min-w-0 cursor-pointer flex-col items-center rounded-2xl px-0.5 py-3 transition-colors",
                chosen === day.date ? "bg-brand-light" : "hover:bg-surface-muted"
              )}
            >
              <span className="text-xs font-semibold text-text-secondary">{date.toLocaleDateString("en-IN", { weekday: "short" })}</span>
              <span className="text-sm font-extrabold text-text-primary">{date.getDate()}</span>
              <span className="mt-3 flex h-8 items-center">
                {day.mood ? <MoodFace mood={day.mood} className="h-7 w-7 text-[#6b3fa0]" /> : <span className="h-2 w-2 rounded-full bg-border-strong" />}
              </span>
              <Bar value={day.sleep_hours} max={Math.max(8, ...sleep)} colour="bg-[#8c68c4]" />
              <Bar value={day.water_glasses} max={Math.max(8, ...water)} colour="bg-[#3f82d8]" />
            </button>
          );
        })}
      </div>
      <ul className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-xs font-semibold text-text-secondary">
        <li className="flex items-center gap-2"><span className="h-3 w-3 rounded bg-[#8c68c4]" /> Hours of sleep</li>
        <li className="flex items-center gap-2"><span className="h-3 w-3 rounded bg-[#3f82d8]" /> Glasses of water</li>
      </ul>
      {facts.length > 0 && <p className="mt-3 text-sm leading-relaxed text-text-secondary">{facts.join(" ")}</p>}
      <p className="mt-3 text-sm text-text-secondary">Choose a day to fill it in or change it.</p>
    </Tile>
  );
}

function Bar({ value, max, colour }: { value: number | null; max: number; colour: string }) {
  return (
    <span className="mt-3 flex w-full flex-col items-center justify-end" style={{ height: HEIGHT + 18 }}>
      <span className="text-xs font-bold text-text-primary">{value ?? ""}</span>
      <span
        className={cn("w-4 rounded-t transition-[height] duration-500 ease-out", value === null ? "bg-border" : colour)}
        style={{ height: value === null ? 2 : Math.max(2, (value / max) * HEIGHT) }}
      />
    </span>
  );
}
