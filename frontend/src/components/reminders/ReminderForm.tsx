"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, CalendarClock, Clock, Pill, Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { BackLink } from "@/components/ui/back-link";
import { Chip } from "@/components/ui/chip";
import { fieldLabel as label, Tile } from "@/components/ui/tile";
import { Input, selectStyle } from "@/components/ui/input";
import SameNameWarning from "@/components/medicine-safety/SameNameWarning";
import { useDoses } from "@/lib/doses-context";
import { errorMessage, localDate } from "@/lib/utils";
import { Frequency, ReminderInput, Unit, UNITS } from "@/types/reminder";

export const DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];


export const emptyReminder = (medicineName = ""): ReminderInput => ({
  medicine_name: medicineName,
  amount: "",
  unit: "tablet",
  frequency: "daily",
  days: [],
  times: ["08:00"],
  start_date: localDate(),
  end_date: null,
  instructions: "",
  is_active: true,
});

export default function ReminderForm({
  title,
  initial,
  onSave,
}: {
  title: string;
  initial: ReminderInput;
  onSave: (data: ReminderInput) => Promise<unknown>;
}) {
  const router = useRouter();
  const { refresh } = useDoses();
  const [data, setData] = useState<ReminderInput>(initial);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const set = (changes: Partial<ReminderInput>) => setData((old) => ({ ...old, ...changes }));

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!/^\d{1,5}([./]\d{1,3})?$/.test(data.amount.trim())) {
      setError("Enter the amount as a number, such as 1, 2.5 or 1/2.");
      return;
    }
    if (data.frequency === "days" && !data.days.length) {
      setError("Choose at least one day.");
      return;
    }
    setIsSaving(true);
    try {
      await onSave(data);
      await refresh();
      router.push("/reminders");
    } catch (err) {
      setError(errorMessage(err, "Could not save the reminder. Please try again."));
      setIsSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-5 pb-12">
      <BackLink href="/reminders">Reminders</BackLink>
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-text-primary">{title}</h1>
        <p className="mt-1 text-sm text-text-secondary sm:text-base">Enter it the way your doctor or the strip says.</p>
      </div>

      <form onSubmit={handleSave} className="space-y-5">
        <Tile title="Medicine" icon={Pill} tone="green" order={1}>
          <div className="space-y-4">
            <div>
              <label htmlFor="medicine" className={label}>Name</label>
              <Input
                id="medicine"
                placeholder="Such as Dolo 650"
                value={data.medicine_name}
                onChange={(e) => set({ medicine_name: e.target.value })}
                maxLength={120}
                required
              />
              <SameNameWarning medicine={{ name: data.medicine_name }} className="mt-3" />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label htmlFor="amount" className={label}>Amount each time</label>
                <Input
                  id="amount"
                  placeholder="Such as 1 or 1/2"
                  value={data.amount}
                  onChange={(e) => set({ amount: e.target.value })}
                  required
                />
              </div>
              <div>
                <label htmlFor="unit" className={label}>Unit</label>
                <select id="unit" value={data.unit} onChange={(e) => set({ unit: e.target.value as Unit })} className={selectStyle}>
                  {Object.entries(UNITS).map(([value, text]) => (
                    <option key={value} value={value}>{text}</option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label htmlFor="instructions" className={label}>Note (optional)</label>
              <Input
                id="instructions"
                placeholder="Such as after food"
                value={data.instructions}
                onChange={(e) => set({ instructions: e.target.value })}
                maxLength={500}
              />
            </div>
          </div>
        </Tile>

        <Tile title="Schedule" icon={CalendarClock} tone="orange" order={2}>
          <div className="space-y-5">
            <div>
              <label htmlFor="frequency" className={label}>How often</label>
              <select
                id="frequency"
                value={data.frequency}
                onChange={(e) => {
                  const frequency = e.target.value as Frequency;
                  set({ frequency, times: frequency === "as_needed" ? [] : data.times.length ? data.times : ["08:00"] });
                }}
                className={selectStyle}
              >
                <option value="daily">Every day</option>
                <option value="days">On chosen days</option>
                <option value="as_needed">Only when needed (no alerts)</option>
              </select>
            </div>

            {data.frequency === "days" && (
              <div className="flex flex-wrap gap-2">
                {DAY_NAMES.map((name, day) => {
                  const chosen = data.days.includes(day);
                  return (
                    <Chip
                      key={name}
                      chosen={chosen}
                      onClick={() => set({ days: chosen ? data.days.filter((d) => d !== day) : [...data.days, day] })}
                    >
                      {name}
                    </Chip>
                  );
                })}
              </div>
            )}

            {data.frequency !== "as_needed" && (
              <div className="space-y-3">
                <span className={label}>Times</span>
                {data.times.map((time, i) => (
                  <div key={i} className="flex items-center gap-3">
                    <div className="relative flex-1">
                      <Clock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted" />
                      <Input
                        type="time"
                        aria-label={`Time ${i + 1}`}
                        value={time}
                        onChange={(e) => set({ times: data.times.map((t, j) => (j === i ? e.target.value : t)) })}
                        className="pl-9"
                        required
                      />
                    </div>
                    {data.times.length > 1 && (
                      <button
                        type="button"
                        aria-label={`Remove time ${i + 1}`}
                        onClick={() => set({ times: data.times.filter((_, j) => j !== i) })}
                        className="w-10 h-10 rounded-lg flex items-center justify-center text-danger hover:bg-danger-light transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                ))}
                {data.times.length < 12 && (
                  <Button type="button" variant="outline" onClick={() => set({ times: [...data.times, "20:00"] })}>
                    <Plus className="mr-2 h-4 w-4 text-brand" /> Add another time
                  </Button>
                )}
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="start" className={label}>First day</label>
                <Input id="start" type="date" value={data.start_date} onChange={(e) => set({ start_date: e.target.value })} required />
              </div>
              <div>
                <label htmlFor="end" className={label}>Last day (optional)</label>
                <Input
                  id="end"
                  type="date"
                  min={data.start_date}
                  value={data.end_date ?? ""}
                  onChange={(e) => set({ end_date: e.target.value || null })}
                />
              </div>
            </div>
          </div>
        </Tile>

        {error && (
          <p role="alert" className="flex items-center gap-2 p-4 rounded-2xl bg-danger-light text-danger text-sm font-semibold">
            <AlertCircle className="w-4 h-4 shrink-0" /> {error}
          </p>
        )}

        <div className="flex gap-3">
          <Button type="submit" size="lg" className="text-sm" disabled={isSaving}>{isSaving ? "Saving…" : "Save reminder"}</Button>
          <Button type="button" size="lg" className="text-sm" variant="outline" onClick={() => router.push("/reminders")}>Cancel</Button>
        </div>
      </form>
    </div>
  );
}
