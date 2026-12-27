"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Archive, Plus, ShieldCheck } from "lucide-react";
import { kindOf } from "@/components/medidex/form-look";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { emptyCabinet, listCabinet, listReminders } from "@/lib/api";
import { cn, errorMessage } from "@/lib/utils";
import { alarmOf, leftToday, monthName, type Alarm, type CabinetItem } from "@/types/cabinet";
import type { Reminder } from "@/types/reminder";
import ItemDialog, { type Draft } from "./ItemDialog";
import Pack from "./Pack";
import styles from "./cabinet.module.css";

const STICKERS: Record<Alarm["kind"], string> = {
  expired: "bg-danger text-white",
  empty: "bg-[#c2570c] text-white",
  low: "bg-[#c2570c] text-white",
  expires: "bg-[#fbd9c0] text-[#7c3203]",
};

/** "2 packs have expired and 1 runs out this week." */
function summary(items: CabinetItem[]): string {
  const count = (...kinds: Alarm["kind"][]) => items.filter((item) => kinds.includes(alarmOf(item)?.kind as Alarm["kind"])).length;
  const expired = count("expired");
  const low = count("low", "empty");
  const soon = count("expires");
  const parts = [
    expired && `${expired} ${expired === 1 ? "pack has" : "packs have"} expired`,
    low && `${low} ${low === 1 ? "needs" : "need"} a new pack`,
    soon && `${soon} ${soon === 1 ? "expires" : "expire"} soon`,
  ].filter(Boolean);
  if (!parts.length) return `${items.length} ${items.length === 1 ? "medicine" : "medicines"}, and nothing needs your attention.`;
  return `${parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts.at(-1)}` : parts[0]}.`;
}

/** The number a reminder asks for in a day, when that is the same every day. */
function perDay(reminder: Reminder): number | null {
  if (reminder.frequency !== "daily" || !["tablet", "capsule"].includes(reminder.unit)) return null;
  const [top, bottom = "1"] = reminder.amount.split("/");
  const total = (Number(top) / Number(bottom)) * reminder.times.length;
  return total > 0 && total * 2 === Math.round(total * 2) ? total : null;
}

/** The medicines at home, on the shelves of a cupboard. */
export default function CabinetTile() {
  const [items, setItems] = useState<CabinetItem[] | null>(null);
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [error, setError] = useState("");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [isEmptying, setIsEmptying] = useState(false);

  const load = useCallback(
    () =>
      listCabinet()
        .then((all) => {
          setItems(all);
          setError("");
        })
        .catch((err) => setError(errorMessage(err, "Your cabinet couldn't be opened."))),
    []
  );
  useEffect(() => {
    load();
    listReminders().then(setReminders).catch(() => {}); // only for the suggestions
  }, [load]);

  // Medicines with a reminder that aren't in the cabinet yet
  const names = new Set(items?.map((item) => item.name.toLowerCase()));
  const suggested = reminders.filter(
    (r, i) => r.is_active && !names.has(r.medicine_name.toLowerCase()) && reminders.findIndex((o) => o.medicine_name.toLowerCase() === r.medicine_name.toLowerCase()) === i
  );
  const cell = cn(styles.item, "group flex h-full w-full cursor-pointer flex-col items-center px-1.5 text-center focus-visible:outline-offset-[-3px]");

  return (
    <section aria-label="My medicine cabinet" className="overflow-hidden rounded-3xl border border-border bg-surface">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3 p-5 sm:p-6">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-brand-light text-brand"><Archive className="h-5 w-5" /></span>
        <div className="min-w-0 flex-1 basis-52">
          <h2 className="text-base font-bold text-text-primary">My medicine cabinet</h2>
          <p role="status" className="text-sm text-text-secondary">
            {error || (items === null ? "Opening your cabinet…" : items.length ? summary(items) : "Keep track of the medicines you have at home.")}
          </p>
        </div>
        {items && items.length > 1 && (
          <Button asChild variant="outline" className="gap-2">
            <Link href="/medicine-safety?mine=1"><ShieldCheck className="h-4 w-4 text-brand" /> Check them together</Link>
          </Button>
        )}
        {error && <Button variant="outline" onClick={load}>Try again</Button>}
        {error.includes(".file_key") && <Button variant="outline" className="text-danger" onClick={() => setIsEmptying(true)}>Empty my cabinet</Button>}
      </div>

      {items && (
        <ul className={cn(styles.shelves, "grid grid-cols-2 border-t border-brand-muted bg-[#eef8f3] px-2 pt-3 sm:grid-cols-4 sm:px-4 lg:grid-cols-6")}>
          {items.map((item, i) => {
            const alarm = alarmOf(item);
            const left = leftToday(item);
            const details = [item.expires && `EXP ${monthName(item.expires)}`, left !== null && `${left} left`].filter(Boolean).join(", ");
            return (
              <li key={item.item_id}>
                <button type="button" className={cell} style={{ "--order": i } as React.CSSProperties} onClick={() => setDraft(item)}>
                  <span className={cn(styles.pack, "relative flex h-[7.5rem] shrink-0 items-end")}>
                    <Pack kind={item.dosage_form ? kindOf(item.dosage_form) : "tablet"} className="h-28" />
                    {alarm && (
                      <span className={cn("absolute -top-1 left-1/2 -translate-x-1/2 -rotate-3 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-bold shadow-sm", STICKERS[alarm.kind])}>
                        {alarm.text}
                      </span>
                    )}
                  </span>
                  <span className="mt-5 line-clamp-2 w-full break-words text-sm font-bold leading-tight text-text-primary">{item.name}</span>
                  <span className="mt-0.5 text-xs text-text-secondary">{details || "Add its expiry month"}</span>
                </button>
              </li>
            );
          })}
          {suggested.slice(0, 4).map((r, i) => (
            <li key={r.reminder_id}>
              <button
                type="button"
                className={cell}
                style={{ "--order": items.length + i } as React.CSSProperties}
                aria-label={`Add ${r.medicine_name} from your reminders`}
                onClick={() => setDraft({ name: r.medicine_name, per_day: perDay(r) })}
              >
                <span className={cn(styles.pack, "relative flex h-[7.5rem] shrink-0 items-end")}>
                  <Pack kind={r.unit === "capsule" ? "capsule" : r.unit === "ml" ? "liquid" : r.unit === "drops" ? "drops" : r.unit === "puffs" ? "inhaler" : "tablet"} className="h-28 opacity-35 grayscale" />
                  <span className="absolute left-1/2 top-12 flex h-9 w-9 -translate-x-1/2 items-center justify-center rounded-full bg-brand text-white"><Plus className="h-5 w-5" /></span>
                </span>
                <span className="mt-5 line-clamp-2 w-full break-words text-sm font-bold leading-tight text-text-primary">{r.medicine_name}</span>
                <span className="mt-0.5 text-xs text-text-secondary">From your reminders</span>
              </button>
            </li>
          ))}
          <li>
            <button type="button" className={cell} style={{ "--order": items.length + suggested.length } as React.CSSProperties} onClick={() => setDraft({})}>
              <span className={cn(styles.pack, "flex h-[7.5rem] shrink-0 items-end")}>
                <span className="flex h-24 w-20 items-center justify-center rounded-t-2xl border-2 border-b-0 border-dashed border-brand text-brand"><Plus className="h-8 w-8" /></span>
              </span>
              <span className="mt-5 text-sm font-bold leading-tight text-brand-dark">Add a medicine</span>
            </button>
          </li>
          {items.length + suggested.length < 3 && (
            <li className="hidden h-[7.5rem] items-center lg:col-span-3 lg:flex">
              <p className="rounded-2xl bg-white p-5 text-sm leading-relaxed text-text-secondary">
                <span className="block font-bold text-text-primary">Never find an empty strip or an old bottle again.</span>
                Add the expiry month and the tablets left, and Ayuva warns you here before a pack runs out or expires.
              </p>
            </li>
          )}
        </ul>
      )}

      {/* The only way out when the key that opens the cabinet is lost */}
      <Dialog open={isEmptying} title="Empty your cabinet?" description="Every medicine in it will be deleted. This can't be undone." onClose={() => setIsEmptying(false)}>
        <div className="flex gap-3">
          <Button variant="destructive" onClick={() => { setIsEmptying(false); emptyCabinet().then(load).catch((err) => setError(errorMessage(err, "Could not empty it. Please try again."))); }}>
            Empty it
          </Button>
          <Button variant="outline" onClick={() => setIsEmptying(false)}>Keep</Button>
        </div>
      </Dialog>

      {draft && (
        <ItemDialog
          draft={draft}
          onClose={() => setDraft(null)}
          onSaved={() => {
            setDraft(null);
            load();
          }}
        />
      )}
    </section>
  );
}
