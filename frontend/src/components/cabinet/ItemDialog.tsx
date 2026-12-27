"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowRight, Bell, Trash2 } from "lucide-react";
import MedicinePicker from "@/components/medicine-safety/MedicinePicker";
import { kindOf } from "@/components/medidex/form-look";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, selectStyle } from "@/components/ui/input";
import { fieldLabel } from "@/components/ui/tile";
import { addToCabinet, changeInCabinet, removeFromCabinet } from "@/lib/api";
import { cn, dayStart, errorMessage, localDate } from "@/lib/utils";
import { alarmOf, daysLeft, leftToday, type CabinetInput, type CabinetItem } from "@/types/cabinet";
import type { ChosenMedicine } from "@/types/medicine-safety";

export type Draft = Partial<CabinetItem>;

const MONTHS = Array.from({ length: 12 }, (_, i) => ({
  value: String(i + 1).padStart(2, "0"),
  name: new Date(2026, i, 1).toLocaleDateString("en-IN", { month: "long" }),
}));

const ADVICE = {
  expired: "This pack has expired, so don't take it. Ask a pharmacy how to throw it away safely.",
  empty: "By your count, this pack is finished.",
  low: "Time to get the next pack. If it needs a prescription, check that yours is still valid.",
  expires: "This pack expires soon.",
};

interface ItemDialogProps {
  /** What is known already: a saved item, a medicine from MediDex, or nothing */
  draft: Draft;
  onClose: () => void;
  onSaved: () => void;
}

/** Adds a medicine to the cabinet, or changes one. */
export default function ItemDialog({ draft, onClose, onSaved }: ItemDialogProps) {
  const [medicine, setMedicine] = useState<ChosenMedicine | null>(
    draft.name
      ? { medicine_id: draft.medicine_id ?? undefined, name: draft.name, dosage_form: draft.dosage_form, generic_composition: draft.generic_composition }
      : null
  );
  const [month, setMonth] = useState(draft.expires?.slice(5) ?? "");
  const [year, setYear] = useState(draft.expires?.slice(0, 4) ?? "");
  const startLeft = draft.item_id ? leftToday(draft as CabinetItem) : (draft.left ?? null);
  const [left, setLeft] = useState(startLeft === null ? "" : String(startLeft));
  const [perDay, setPerDay] = useState(draft.per_day ? String(draft.per_day) : "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const kind = kindOf(medicine?.dosage_form);
  const isCounted = !medicine?.dosage_form || kind === "tablet" || kind === "capsule";
  const unit = kind === "capsule" ? "Capsules" : kind === "tablet" ? "Tablets" : "Tablets or capsules";
  const thisYear = new Date().getFullYear();
  const years = [...new Set([...(year ? [Number(year)] : []), ...Array.from({ length: 8 }, (_, i) => thisYear - 1 + i)])].sort();

  const numbers: CabinetInput = {
    medicine_id: medicine?.medicine_id ?? null,
    name: medicine?.name ?? "",
    expires: month && year ? `${year}-${month}` : null,
    left: left === "" ? null : Number(left),
    per_day: perDay === "" ? null : Number(perDay),
    counted_on: left === "" ? null : localDate(),
  };
  const lasts = daysLeft(numbers);
  const alarm = alarmOf(numbers);

  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError("");
    try {
      await action();
      onSaved();
    } catch (err) {
      setError(errorMessage(err, "Could not save. Please try again."));
      setBusy(false);
    }
  };

  const save = (e: React.FormEvent) => {
    e.preventDefault();
    if (!medicine) return setError("Choose a medicine first.");
    if (!!month !== !!year) return setError("Choose both the month and the year.");
    run(() => (draft.item_id ? changeInCabinet(draft.item_id, numbers) : addToCabinet(numbers)));
  };

  return (
    <Dialog
      open
      title={medicine ? medicine.name : "Add a medicine"}
      description={medicine ? medicine.generic_composition || undefined : "Search for one you have at home."}
      onClose={onClose}
    >
      <form onSubmit={save} className="space-y-5">
        {!medicine ? (
          <MedicinePicker label="Medicine" onChoose={(m) => { setMedicine(m); setError(""); }} />
        ) : (
          <>
            <fieldset>
              <legend className={fieldLabel}>Expiry month on the pack (EXP)</legend>
              <div className="grid grid-cols-2 gap-3">
                <select aria-label="Expiry month" className={selectStyle} value={month} onChange={(e) => setMonth(e.target.value)}>
                  <option value="">Month</option>
                  {MONTHS.map((m) => <option key={m.value} value={m.value}>{m.name}</option>)}
                </select>
                <select aria-label="Expiry year" className={selectStyle} value={year} onChange={(e) => setYear(e.target.value)}>
                  <option value="">Year</option>
                  {years.map((y) => <option key={y} value={y}>{y}</option>)}
                </select>
              </div>
            </fieldset>
            {isCounted && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="cabinet-left" className={fieldLabel}>{unit} left</label>
                  <Input id="cabinet-left" type="number" inputMode="decimal" min={0} max={2000} step={0.5} placeholder="Such as 15" value={left} onChange={(e) => setLeft(e.target.value)} />
                </div>
                <div>
                  <label htmlFor="cabinet-day" className={fieldLabel}>You take each day</label>
                  <Input id="cabinet-day" type="number" inputMode="decimal" min={0.5} max={50} step={0.5} placeholder="Such as 2" value={perDay} onChange={(e) => setPerDay(e.target.value)} />
                </div>
              </div>
            )}
            <p className={cn("rounded-2xl p-4 text-sm leading-relaxed text-text-primary", alarm ? "bg-[#fef1e8]" : "bg-surface-muted")} aria-live="polite">
              {alarm
                ? ADVICE[alarm.kind]
                : lasts !== null
                  ? `Enough until ${lastDay(lasts)}. Ayuva counts down from today.`
                  : isCounted
                    ? "All of this is optional. With both numbers, Ayuva tells you before the pack runs out."
                    : "Ayuva tells you before the pack expires."}
            </p>
          </>
        )}

        {error && <p role="alert" className="text-sm font-semibold text-danger">{error}</p>}

        {medicine && (
          <div className="flex gap-3">
            <Button type="submit" disabled={busy} className="flex-1">{draft.item_id ? "Save" : "Add to my cabinet"}</Button>
            {draft.item_id && (
              <Button type="button" variant="outline" disabled={busy} className="gap-2 text-danger" onClick={() => run(() => removeFromCabinet(draft.item_id!))}>
                <Trash2 className="h-4 w-4" /> Remove
              </Button>
            )}
          </div>
        )}

        {draft.item_id && (
          <div className="flex flex-wrap gap-x-5 gap-y-2 border-t border-border pt-4 text-sm font-semibold text-brand">
            {draft.medicine_id && (
              <Link href={`/medicines/${encodeURIComponent(draft.medicine_id)}`} className="inline-flex items-center gap-1.5 hover:underline">
                See its page <ArrowRight className="h-4 w-4" />
              </Link>
            )}
            <Link href={`/reminders/create?medicine=${encodeURIComponent(draft.name!)}`} className="inline-flex items-center gap-1.5 hover:underline">
              <Bell className="h-4 w-4" /> Set a reminder
            </Link>
          </div>
        )}
      </form>
    </Dialog>
  );
}

function lastDay(days: number): string {
  const day = dayStart(localDate());
  day.setDate(day.getDate() + days - 1);
  return day.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
}
