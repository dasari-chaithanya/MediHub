"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { listDoseHistory } from "@/lib/api";
import { useDoses } from "@/lib/doses-context";
import { dayStart, errorMessage, localDate } from "@/lib/utils";
import type { DoseDay, DoseStatus, PastDose, Reminder } from "@/types/reminder";

const isSame = (a: PastDose, b: PastDose) => a.reminder_id === b.reminder_id && a.date === b.date && a.time === b.time;

/** The doses of the last days, oldest first. Today's follow what is marked anywhere else on the page. */
export function useHistory(count: number) {
  const { doses: today, isLoading, record } = useDoses();
  const [days, setDays] = useState<DoseDay[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    () =>
      listDoseHistory(localDate(), count)
        .then(setDays)
        .catch((err) => setError(errorMessage(err, "Could not load your dose history."))),
    [count]
  );
  useEffect(() => {
    load();
  }, [load]);

  const mark = useCallback(
    async (dose: PastDose, status: DoseStatus) => {
      setError(null);
      try {
        await record(dose, status);
        setDays((all) => all && all.map((day) => ({ ...day, doses: day.doses.map((d) => (isSame(d, dose) ? { ...d, status } : d)) })));
      } catch (err) {
        setError(errorMessage(err, "Could not save. Please try again."));
      }
    },
    [record]
  );

  const shown = useMemo(() => {
    if (!days || isLoading) return days;
    return days.map((day) => {
      if (day.date !== localDate()) return day;
      const old = day.doses.filter((dose) => !dose.can_change);
      return { ...day, doses: [...old, ...today.filter((dose) => dose.date === day.date).map((dose) => ({ ...dose, can_change: true }))] };
    });
  }, [days, today, isLoading]);

  return { days: shown, error, load, mark };
}

export type DayResult = "none" | "all" | "some" | "missed" | "open";

/** How a day went. Today stays open until every dose is marked. */
export function resultOf(day: DoseDay): DayResult {
  if (!day.doses.length) return "none";
  const taken = day.doses.filter((dose) => dose.status === "taken").length;
  if (taken === day.doses.length) return "all";
  if (day.date === localDate() && day.doses.some((dose) => !dose.status)) return "open";
  return taken ? "some" : "missed";
}

/** Days in a row with every dose taken, up to today. Days without doses don't break it. */
export function streakOf(days: DoseDay[]): number {
  let streak = 0;
  for (const day of [...days].reverse()) {
    const result = resultOf(day);
    if (result === "all") streak += 1;
    else if (result === "some" || result === "missed") break;
  }
  return streak;
}

/** "2027-01-04" and the days after it */
export function datesFrom(first: string, count: number): string[] {
  return Array.from({ length: count }, (_, i) => {
    const date = dayStart(first);
    date.setDate(date.getDate() + i);
    return localDate(date);
  });
}

/** The reminders that will ask for a dose on a later day. */
export function plannedOn(reminders: Reminder[], date: string): Reminder[] {
  const weekday = (dayStart(date).getDay() + 6) % 7;
  return reminders.filter(
    (r) =>
      r.is_active &&
      r.times.length > 0 &&
      r.start_date <= date &&
      (!r.end_date || date <= r.end_date) &&
      (r.frequency === "daily" || (r.frequency === "days" && r.days.includes(weekday)))
  );
}

/** What the medicine strip shows for a day. "sealed" is a day to come. */
export type PocketState = DayResult | "sealed" | "today";

export const POCKETS: Record<PocketState, string> = {
  none: "No doses",
  sealed: "Still to come",
  today: "Today, nothing taken yet",
  open: "Today, still going",
  some: "Some taken",
  all: "All taken",
  missed: "None taken",
};

export function pocketOf(date: string, days: DoseDay[], reminders: Reminder[]): PocketState {
  if (date > localDate()) return plannedOn(reminders, date).length ? "sealed" : "none";
  const day = days.find((d) => d.date === date);
  if (!day) return "none";
  const result = resultOf(day);
  return result === "open" && !day.doses.some((dose) => dose.status === "taken") ? "today" : result;
}
