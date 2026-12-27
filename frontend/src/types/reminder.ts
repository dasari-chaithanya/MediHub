export const UNITS = {
  tablet: "tablets",
  capsule: "capsules",
  mg: "mg",
  g: "g",
  ml: "ml",
  drops: "drops",
  units: "units",
  puffs: "puffs",
} as const;

export type Unit = keyof typeof UNITS;

/** "1 tablet", "1/2 tablet" or "2 tablets" */
export function amountText({ amount, unit }: { amount: string; unit: Unit }): string {
  const [top, bottom = "1"] = amount.split("/");
  const isOne = Number(top) / Number(bottom) <= 1;
  return `${amount} ${isOne ? UNITS[unit].replace(/s$/, "") : UNITS[unit]}`;
}
export type Frequency = "daily" | "days" | "as_needed";

export interface ReminderInput {
  medicine_name: string;
  amount: string;
  unit: Unit;
  frequency: Frequency;
  /** 0 is Monday */
  days: number[];
  /** "08:00" */
  times: string[];
  /** "2027-01-04" */
  start_date: string;
  end_date: string | null;
  instructions: string;
  is_active: boolean;
}

export interface Reminder extends ReminderInput {
  reminder_id: string;
}

export type DoseStatus = "taken" | "skipped" | null;

/** A dose of an earlier day. One from before the times were changed can't be marked any more. */
export interface PastDose extends Dose {
  can_change: boolean;
}

export interface DoseDay {
  date: string;
  doses: PastDose[];
}

export interface Dose {
  reminder_id: string;
  medicine_name: string;
  amount: string;
  unit: Unit;
  instructions: string;
  date: string;
  time: string;
  status: DoseStatus;
}
