"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, Bell, CalendarCheck, Pause, Pencil, Play, Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { heroButton, PageHero } from "@/components/ui/page-hero";
import { Tile } from "@/components/ui/tile";
import DayLine from "@/components/reminders/DayLine";
import DoseRow from "@/components/reminders/DoseRow";
import HistoryTile, { HISTORY_DAYS } from "@/components/reminders/HistoryTile";
import NotificationSwitch from "@/components/reminders/NotificationSwitch";
import { DAY_NAMES } from "@/components/reminders/ReminderForm";
import { useHistory } from "@/components/reminders/use-history";
import { deleteReminder, listReminders, updateReminder } from "@/lib/api";
import { useDoses } from "@/lib/doses-context";
import { cn, errorMessage, formatDate, formatTime, localDate } from "@/lib/utils";
import { Reminder, amountText } from "@/types/reminder";
import styles from "@/components/ui/motion.module.css";

const days = (reminder: Reminder) =>
  ({ as_needed: "only when needed", daily: "every day", days: reminder.days.map((d) => DAY_NAMES[d]).join(", ") })[reminder.frequency];

/** Only what still matters: a first day that is to come, and the last day. */
const dates = (reminder: Reminder) =>
  [
    reminder.start_date > localDate() && `From ${formatDate(`${reminder.start_date}T00:00`)}`,
    reminder.end_date && `Until ${formatDate(`${reminder.end_date}T00:00`)}`,
  ].filter(Boolean).join(". ");

export default function RemindersPage() {
  const { doses, due, refresh, isLoading: dosesLoading, error: dosesError } = useDoses();
  const history = useHistory(HISTORY_DAYS);
  const [reminders, setReminders] = useState<Reminder[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<Reminder | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(
    () =>
      listReminders()
        .then(setReminders)
        .catch((err) => setError(errorMessage(err, "Could not load your reminders."))),
    []
  );

  useEffect(() => {
    load();
  }, [load]);

  const change = async (action: () => Promise<unknown>) => {
    setError(null);
    setBusy(true);
    try {
      await action();
      await Promise.all([load(), refresh(), history.load()]);
      setDeleting(null);
    } catch (err) {
      setDeleting(null);
      setError(errorMessage(err, "Could not save the change. Please try again."));
    } finally {
      setBusy(false);
    }
  };

  const taken = doses.filter((dose) => dose.status === "taken").length;

  return (
    <div className="mx-auto max-w-5xl space-y-6 pb-12">
      <PageHero
        title="Reminders"
        text={
          dosesLoading
            ? "Loading today's doses…"
            : doses.length
              ? `${taken} of ${doses.length} doses taken today${due.length ? `, and ${due.length} due now` : ""}.`
              : "No doses today."
        }
        wide={
          <>
            {doses.length > 0 && <DayLine doses={doses} due={due} />}
            <Link href="/reminders/create" className={cn(heroButton, doses.length > 0 && "mt-6")}>
              <Plus className="h-5 w-5" /> New reminder
            </Link>
          </>
        }
      />

      {(error || dosesError || history.error) && (
        <p role="alert" className="flex items-center gap-3 rounded-2xl bg-danger-light p-4 text-sm font-semibold text-danger">
          <AlertCircle className="h-5 w-5 shrink-0" /> {error || dosesError || history.error}
        </p>
      )}

      {doses.length > 0 && (
        <Tile title="Today" icon={CalendarCheck} tone="green" order={1}>
          <div className="-mx-3 space-y-1">
            {doses.map((dose) => <DoseRow key={`${dose.reminder_id}-${dose.time}`} dose={dose} />)}
          </div>
        </Tile>
      )}

      {history.days && reminders && reminders.length > 0 && <HistoryTile days={history.days} reminders={reminders} order={2} onMark={history.mark} />}

      <NotificationSwitch />

      <section className="space-y-4">
        <h2 className="text-xl font-extrabold tracking-tight text-text-primary">All reminders</h2>
        {reminders === null ? (
          !error && <div className="h-28 animate-pulse rounded-3xl bg-surface-muted" role="status" aria-label="Loading your reminders" />
        ) : reminders.length === 0 ? (
          <div className="rounded-3xl border border-border bg-surface px-5 py-12 text-center">
            <Bell className="mx-auto h-10 w-10 text-[#c2570c]" />
            <p className="mt-3 text-base font-bold text-text-primary">You have no reminders yet</p>
            <p className="mt-1 text-sm text-text-secondary">Add a medicine, and Ayuva shows when each dose is due.</p>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {reminders.map((r, i) => (
              <div key={r.reminder_id} className={cn(styles.rise, "min-w-0")} style={{ "--order": i + 2 } as React.CSSProperties}>
                <article className={cn(styles.tile, "flex h-full flex-col rounded-3xl border border-border p-5", r.is_active ? "bg-surface" : "bg-surface-muted")}>
                  <div className="flex items-start gap-3">
                    <h3 className="min-w-0 flex-1 break-words text-base font-bold leading-snug text-text-primary">{r.medicine_name}</h3>
                    {!r.is_active && <span className="rounded-full bg-border px-3 py-0.5 text-xs font-bold text-text-secondary">Paused</span>}
                  </div>
                  <p className="mt-0.5 text-sm text-text-secondary">
                    {amountText(r)}, {days(r)}
                  </p>
                  {r.times.length > 0 && r.frequency !== "as_needed" && (
                    <ul className="mt-3 flex flex-wrap gap-2">
                      {r.times.map((time) => (
                        <li key={time} className="rounded-full bg-brand-light px-3 py-1 text-xs font-bold text-brand-dark">{formatTime(time)}</li>
                      ))}
                    </ul>
                  )}
                  <p className="mb-4 mt-3 break-words text-xs leading-relaxed text-text-secondary">
                    {r.frequency !== "as_needed" && dates(r)}
                    {r.instructions && <span className="block text-sm text-text-primary">{r.instructions}</span>}
                  </p>
                  <div className="-mx-2 -mb-2 mt-auto flex gap-1">
                    <Button asChild size="sm" variant="ghost" className="gap-2 text-text-secondary">
                      <Link href={`/reminders/${r.reminder_id}`}><Pencil className="h-4 w-4" /> Edit</Link>
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="gap-2 text-text-secondary"
                      disabled={busy}
                      onClick={() => change(() => updateReminder(r.reminder_id, { ...r, is_active: !r.is_active }))}
                    >
                      {r.is_active ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />} {r.is_active ? "Pause" : "Resume"}
                    </Button>
                    <Button size="sm" variant="ghost" className="ml-auto gap-2 text-text-secondary hover:text-danger" onClick={() => setDeleting(r)}>
                      <Trash2 className="h-4 w-4" /> Delete
                    </Button>
                  </div>
                </article>
              </div>
            ))}
          </div>
        )}
      </section>

      <Dialog
        open={!!deleting}
        title="Delete this reminder?"
        description={deleting ? `${deleting.medicine_name} and its dose history will be deleted. This can't be undone.` : undefined}
        onClose={() => setDeleting(null)}
      >
        <div className="flex gap-3">
          <Button variant="destructive" disabled={busy} onClick={() => deleting && change(() => deleteReminder(deleting.reminder_id))}>Delete</Button>
          <Button variant="outline" disabled={busy} onClick={() => setDeleting(null)}>Keep</Button>
        </div>
      </Dialog>
    </div>
  );
}
