"use client";

import React, { useState } from "react";
import { ChevronLeft, ChevronRight, Clock, Flame, Pill, PillBottle, X } from "lucide-react";
import { Tile } from "@/components/ui/tile";
import { useDoses } from "@/lib/doses-context";
import { cn, dayStart, formatTime, localDate } from "@/lib/utils";
import { amountText, type DoseDay, type DoseStatus, type PastDose, type Reminder } from "@/types/reminder";
import MedicineStrip from "./MedicineStrip";
import { datesFrom, plannedOn, pocketOf, streakOf } from "./use-history";

/** Four strips of a week each */
export const HISTORY_DAYS = 28;

interface HistoryTileProps {
  /** The last HISTORY_DAYS days, ending today */
  days: DoseDay[];
  reminders: Reminder[];
  order: number;
  onMark: (dose: PastDose, status: DoseStatus) => Promise<void>;
}

const longDate = (day: string) => dayStart(day).toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });
const shortDate = (day: string) => dayStart(day).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

/** "7 to 13 Dec", or "28 Dec to 3 Jan" */
const rangeOf = (strip: string[]) =>
  `${strip[0].slice(0, 7) === strip[6].slice(0, 7) ? dayStart(strip[0]).getDate() : shortDate(strip[0])} to ${shortDate(strip[6])}`;

/** The weeks up to this one. The first strip starts on the day of the first dose, so nobody starts with empty days. */
function stripsOf(days: DoseDay[]): string[][] {
  const today = localDate();
  const monday = dayStart(today);
  monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7) - 21);
  const oldest = localDate(monday);
  const firstDose = days.find((day) => day.doses.length)?.date ?? today;
  const all = datesFrom(firstDose > oldest ? firstDose : oldest, HISTORY_DAYS);
  return [0, 7, 14, 21].map((i) => all.slice(i, i + 7)).filter((strip) => strip[0] <= today);
}

/** The doses as a medicine strip. Choosing a day opens its doses, so a forgotten one can still be added. */
export default function HistoryTile({ days, reminders, order, onMark }: HistoryTileProps) {
  const [chosen, setChosen] = useState<string | null>(null);
  const [weeksBack, setWeeksBack] = useState(0);
  const [saving, setSaving] = useState(false);

  const today = localDate();
  const strips = stripsOf(days);
  const index = Math.max(0, strips.length - 1 - weeksBack);
  const strip = strips[index];
  const open = days.find((day) => day.date === chosen && day.doses.length);
  const past = days.filter((day) => strip.includes(day.date)).flatMap((day) => day.doses).filter((dose) => dose.date !== today || dose.status);
  const taken = past.filter((dose) => dose.status === "taken").length;
  const streak = streakOf(days);

  const mark = async (dose: PastDose, status: DoseStatus) => {
    setSaving(true);
    await onMark(dose, status);
    setSaving(false);
  };
  const turn = (by: number) => {
    setWeeksBack(strips.length - 1 - index - by);
    setChosen(null);
  };
  const turnButton = "flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-text-secondary hover:bg-surface-muted disabled:cursor-default disabled:opacity-30";

  return (
    <Tile
      title="Medicine strip"
      icon={PillBottle}
      tone="green"
      order={order}
      action={
        <div className="flex items-center gap-1">
          {strips.length > 1 && (
            <button type="button" aria-label="Week before" disabled={index === 0} onClick={() => turn(-1)} className={turnButton}><ChevronLeft className="h-5 w-5" /></button>
          )}
          <span className="whitespace-nowrap text-sm font-semibold text-text-secondary">{rangeOf(strip)}</span>
          {strips.length > 1 && (
            <button type="button" aria-label="Week after" disabled={index === strips.length - 1} onClick={() => turn(1)} className={turnButton}><ChevronRight className="h-5 w-5" /></button>
          )}
        </div>
      }
    >
      <p className="-mt-2 mb-4 text-sm leading-relaxed text-text-secondary">
        Each tablet is a day. Take all of its doses, and it pops out.
      </p>
      <MedicineStrip
        dates={strip}
        stateOf={(date) => pocketOf(date, days, reminders)}
        chosen={chosen}
        onChoose={(date) => setChosen(chosen === date ? null : date)}
      />

      <div className="mt-5">
        {open ? (
          <div>
            <div className="flex items-center justify-between gap-3">
              <h3 className="text-base font-bold text-text-primary">{longDate(open.date)}</h3>
              <button
                type="button"
                aria-label="Close this day"
                onClick={() => setChosen(null)}
                className="flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-text-secondary hover:bg-surface-muted"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <ul className="mt-3 divide-y divide-border">
              {open.doses.map((dose) => (
                <li key={`${dose.reminder_id}-${dose.time}`} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
                  <div className="min-w-0 flex-1 basis-40">
                    <p className="break-words text-sm font-bold text-text-primary">{dose.medicine_name}</p>
                    <p className="text-xs text-text-secondary">{amountText(dose)} at {formatTime(dose.time)}</p>
                  </div>
                  {dose.can_change ? (
                    <div role="group" aria-label={`${dose.medicine_name} at ${formatTime(dose.time)}`} className="flex rounded-full bg-surface-muted p-1">
                      {(["taken", "skipped"] as const).map((status) => (
                        <button
                          key={status}
                          type="button"
                          aria-pressed={dose.status === status}
                          disabled={saving}
                          onClick={() => mark(dose, dose.status === status ? null : status)}
                          className={cn(
                            "h-9 cursor-pointer rounded-full px-4 text-xs font-bold transition-colors",
                            dose.status !== status ? "text-text-secondary hover:text-text-primary" : status === "taken" ? "bg-brand text-white" : "bg-text-secondary text-white"
                          )}
                        >
                          {status === "taken" ? "Taken" : "Skipped"}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <span className="text-xs font-bold text-text-secondary">{dose.status === "taken" ? "Taken" : "Skipped"}</span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <div className="grid gap-3 md:grid-cols-3">
            <NextDose reminders={reminders} />
            <div className={cn(CARD, "bg-[#f3ebf9]")}>
              <Flame className="h-6 w-6 shrink-0 text-[#6b3fa0]" />
              <div>
                <p className="text-xs font-semibold text-text-secondary">Days in a row</p>
                <p className="text-base font-bold leading-snug text-text-primary">{streak} {streak === 1 ? "day" : "days"} with every dose taken</p>
              </div>
            </div>
            <div className={cn(CARD, "bg-[#e8f0fc]")}>
              <Pill className="h-6 w-6 shrink-0 text-[#1d5fc4]" />
              <div>
                <p className="text-xs font-semibold text-text-secondary">This strip</p>
                <p className="text-base font-bold leading-snug text-text-primary">{taken === past.length ? `${taken || "No"} ${taken === 1 ? "dose" : "doses"} taken` : `${taken} of ${past.length} doses taken`}</p>
                {taken < past.length && <p className="text-sm text-text-secondary">Forgot to mark one? Choose its day.</p>}
              </div>
            </div>
          </div>
        )}
      </div>
    </Tile>
  );
}

const CARD = "flex items-center gap-4 rounded-2xl p-4";

/** The dose to take next: one that is due, a later one today, or the first one in the coming week. */
function NextDose({ reminders }: { reminders: Reminder[] }) {
  const { doses, due, isLoading } = useDoses();
  if (isLoading) return <div className="h-20 animate-pulse rounded-2xl bg-surface-muted" />;

  const today = localDate();
  let next: { name: string; when: string } | null = null;
  const dose = due[0] ?? doses.find((d) => !d.status);
  if (dose) {
    next = { name: dose.medicine_name, when: due[0] ? `${amountText(dose)}, due since ${formatTime(dose.time)}` : `${amountText(dose)} today at ${formatTime(dose.time)}` };
  } else {
    for (const [i, date] of datesFrom(today, 8).entries()) {
      if (i === 0) continue;
      const first = plannedOn(reminders, date)
        .map((r) => ({ reminder: r, time: [...r.times].sort()[0] }))
        .sort((a, b) => a.time.localeCompare(b.time))[0];
      if (first) {
        const day = i === 1 ? "tomorrow" : `on ${dayStart(date).toLocaleDateString("en-IN", { weekday: "long" })}`;
        next = { name: first.reminder.medicine_name, when: `${amountText(first.reminder)} ${day} at ${formatTime(first.time)}` };
        break;
      }
    }
  }

  return (
    <div className={cn(CARD, due.length ? "bg-[#fef1e8]" : "bg-surface-muted")}>
      <Clock className="h-6 w-6 shrink-0 text-[#c2570c]" />
      <div className="min-w-0">
        <p className="text-xs font-semibold text-text-secondary">Next dose</p>
        <p className="break-words text-base font-bold leading-snug text-text-primary">{next?.name ?? "Nothing planned this week"}</p>
        {next && <p className="text-sm text-text-secondary">{next.when}</p>}
      </div>
    </div>
  );
}
