import React from "react";
import { Moon, NotebookPen } from "lucide-react";
import { Tile } from "@/components/ui/tile";
import { dayStart, localDate } from "@/lib/utils";
import type { WellnessChanges, WellnessDay } from "@/types/wellness";
import MoodPicker from "./MoodPicker";
import Stepper from "./Stepper";
import WaterStepper from "./WaterStepper";

const hours = (value: number) => {
  const whole = Math.floor(value);
  return value === whole ? `${whole} h` : `${whole} h 30 min`;
};

/** Mood, sleep and water of one day. Each tap is saved at once. */
export default function CheckInTile({ day, order, onChange, className }: {
  day: WellnessDay;
  order: number;
  onChange: (changes: WellnessChanges) => void;
  className?: string;
}) {
  const isToday = day.date === localDate();
  const name = dayStart(day.date).toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "short" });

  return (
    <Tile
      title={isToday ? "Today's check-in" : `Check-in for ${name}`}
      icon={NotebookPen}
      tone="violet"
      order={order}
      className={className}
    >
      <p className="mb-3 text-sm font-semibold text-text-secondary">{isToday ? "How do you feel?" : "How did you feel?"}</p>
      <MoodPicker mood={day.mood} onChange={(mood) => onChange({ mood })} />
      <div className="mt-6 space-y-5">
        <Stepper
          name="Sleep"
          value={day.sleep_hours}
          text={day.sleep_hours === null ? "Not filled in" : hours(day.sleep_hours)}
          first={7}
          step={0.5}
          max={24}
          onChange={(sleep_hours) => onChange({ sleep_hours })}
        >
          <span className="flex h-12 w-10 shrink-0 items-center justify-center text-[#6b3fa0]">
            <Moon className="h-8 w-8" />
          </span>
        </Stepper>
        <WaterStepper glasses={day.water_glasses} onChange={(water_glasses) => onChange({ water_glasses })} />
      </div>
    </Tile>
  );
}
