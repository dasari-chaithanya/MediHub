"use client";

import { useCallback, useEffect, useState } from "react";
import { changeWellnessDay, listWellnessDays } from "@/lib/api";
import { errorMessage, localDate } from "@/lib/utils";
import type { WellnessChanges, WellnessDay } from "@/types/wellness";

/** The check-ins of the last 7 days, oldest first. The last one is today. */
export function useWeek() {
  const [days, setDays] = useState<WellnessDay[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    () =>
      listWellnessDays(localDate(), 7)
        .then(setDays)
        .catch((err) => setError(errorMessage(err, "Could not load your check-ins."))),
    []
  );
  useEffect(() => {
    load();
  }, [load]);

  const change = useCallback(async (day: string, changes: WellnessChanges) => {
    setError(null);
    try {
      const saved = await changeWellnessDay(day, changes);
      // Only what this tap changed, so a slower reply can't undo a newer tap on something else
      setDays((all) =>
        all?.some((d) => d.date === day)
          ? all.map((d) =>
              d.date === day
                ? {
                    ...d,
                    ...("mood" in changes && { mood: saved.mood }),
                    ...("sleep_hours" in changes && { sleep_hours: saved.sleep_hours }),
                    ...("water_glasses" in changes && { water_glasses: saved.water_glasses }),
                    breathing_minutes: Math.max(d.breathing_minutes, saved.breathing_minutes),
                  }
                : d
            )
          : all
      );
    } catch (err) {
      setError(errorMessage(err, "Could not save. Please try again."));
    }
  }, []);

  return { days, error, load, change };
}
