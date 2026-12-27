import { dayStart, localDate } from "@/lib/utils";

/** A medicine at home, as it is saved */
export interface CabinetInput {
  /** null for a name as the person typed it */
  medicine_id: string | null;
  name: string;
  /** The month on the pack: "2027-03". It can be used until the end of that month. */
  expires: string | null;
  /** Tablets or capsules left on the day of counted_on */
  left: number | null;
  per_day: number | null;
  counted_on: string | null;
}

export interface CabinetItem extends CabinetInput {
  item_id: string;
  /** Empty for a typed name */
  dosage_form: string;
  generic_composition: string;
}

const DAY = 24 * 60 * 60 * 1000;
const daysUntil = (day: Date) => Math.round((day.getTime() - dayStart(localDate()).getTime()) / DAY);

/** Tablets left today, if one day's number was taken on every day since they were counted. */
export function leftToday(item: CabinetInput): number | null {
  if (item.left === null || !item.counted_on) return item.left;
  const days = Math.max(0, -daysUntil(dayStart(item.counted_on)));
  return Math.max(0, item.left - days * (item.per_day ?? 0));
}

/** For how many days the tablets last, today included. */
export function daysLeft(item: CabinetInput): number | null {
  const left = leftToday(item);
  return left === null || !item.per_day ? null : Math.floor(left / item.per_day);
}

export const monthName = (month: string) => dayStart(`${month}-01`).toLocaleDateString("en-IN", { month: "short", year: "numeric" });

export type Alarm = { kind: "expired" | "expires" | "empty" | "low"; text: string };

/** What needs attention first, or null. */
export function alarmOf(item: CabinetInput): Alarm | null {
  let days = Infinity;
  if (item.expires) {
    const [year, month] = item.expires.split("-").map(Number);
    days = daysUntil(new Date(year, month, 0)); // the last day of that month
  }
  if (days < 0) return { kind: "expired", text: "Expired" };
  const lasts = daysLeft(item);
  if (lasts === 0 || leftToday(item) === 0) return { kind: "empty", text: "Run out" };
  if (lasts !== null && lasts <= 7) return { kind: "low", text: lasts === 1 ? "1 day left" : `${lasts} days left` };
  if (days <= 60) return { kind: "expires", text: `Until ${dayStart(`${item.expires}-01`).toLocaleDateString("en-IN", { month: "short" })}` };
  return null;
}
