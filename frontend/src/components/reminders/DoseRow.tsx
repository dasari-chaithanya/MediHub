"use client";

import React, { useState } from "react";
import { Check, Pill, Undo2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useDoses } from "@/lib/doses-context";
import { cn, errorMessage, formatTime } from "@/lib/utils";
import styles from "@/components/ui/motion.module.css";
import { Dose, DoseStatus, amountText } from "@/types/reminder";

/** One dose of today, with buttons to mark it as taken or skipped. */
export default function DoseRow({ dose }: { dose: Dose }) {
  const { due, record } = useDoses();
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isDue = due.includes(dose);

  const mark = async (status: DoseStatus) => {
    setIsSaving(true);
    setError(null);
    try {
      await record(dose, status);
    } catch (err) {
      setError(errorMessage(err, "Could not save. Please try again."));
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className={cn("rounded-2xl p-3 transition-colors", isDue && "bg-[#fef1e8]")}>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-3">
        <span
          className={cn(
            "flex h-10 w-10 shrink-0 items-center justify-center rounded-xl transition-colors duration-300",
            dose.status === "taken" ? "bg-brand text-white" : isDue ? "bg-surface text-[#c2570c]" : "bg-surface-muted text-text-secondary"
          )}
        >
          {dose.status === "taken" ? (
            <svg viewBox="0 0 24 24" className="h-5 w-5" aria-hidden="true">
              <path className={styles.tick} d="M5 13l4 4L19 7" pathLength={1} fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          ) : (
            <Pill className="h-5 w-5" />
          )}
        </span>
        <div className="min-w-0 flex-1">
          <p className="break-words text-sm font-bold text-text-primary">{dose.medicine_name}</p>
          <p className="break-words text-xs text-text-secondary">
            {amountText(dose)}
            {dose.instructions && `. ${dose.instructions}`}
          </p>
        </div>
        <div className="shrink-0 text-right">
          <p className="text-sm font-bold text-text-primary">{formatTime(dose.time)}</p>
          {isDue && <p className="text-xs font-bold text-[#c2570c]">Due</p>}
          {dose.status && (
            <p className={cn("text-xs font-bold", dose.status === "taken" ? "text-brand" : "text-text-secondary")}>
              {dose.status === "taken" ? "Taken" : "Skipped"}
            </p>
          )}
        </div>

        {dose.status ? (
          <button
            onClick={() => mark(null)}
            disabled={isSaving}
            aria-label={`Undo ${dose.medicine_name}`}
            className="flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-text-secondary transition-colors hover:bg-surface-hover hover:text-text-primary"
          >
            <Undo2 className="h-4 w-4" />
          </button>
        ) : (
          isDue && (
            <div className="flex w-full gap-2 pl-[52px]">
              <Button size="sm" onClick={() => mark("taken")} disabled={isSaving} className="gap-1.5">
                <Check className="h-3.5 w-3.5" /> Taken
              </Button>
              <Button size="sm" variant="outline" onClick={() => mark("skipped")} disabled={isSaving}>
                Skip
              </Button>
            </div>
          )
        )}
      </div>
      {error && <p role="alert" className="mt-2 text-xs font-semibold text-danger">{error}</p>}
    </div>
  );
}
