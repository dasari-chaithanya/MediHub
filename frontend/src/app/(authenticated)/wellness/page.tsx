"use client";

import React, { useState } from "react";
import { AlertCircle, HeartHandshake, Phone } from "lucide-react";
import Breathing, { choice } from "@/components/wellness/Breathing";
import CheckInTile from "@/components/wellness/CheckInTile";
import Grounding from "@/components/wellness/Grounding";
import WeekTile from "@/components/wellness/WeekTile";
import { useWeek } from "@/components/wellness/use-week";
import { Button, buttonVariants } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Ground } from "@/components/ui/page-hero";
import { deleteWellnessDays } from "@/lib/api";
import { cn, errorMessage, localDate } from "@/lib/utils";
import styles from "@/components/ui/motion.module.css";

const EXERCISES = ["Breathing", "Grounding"] as const;

export default function WellnessPage() {
  const { days, error, load, change } = useWeek();
  const [exercise, setExercise] = useState<(typeof EXERCISES)[number]>("Breathing");
  const [chosen, setChosen] = useState<string | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const day = days?.find((d) => d.date === chosen) ?? days?.at(-1);

  const deleteAll = async () => {
    setDeleteError(null);
    try {
      await deleteWellnessDays();
      await load();
      setIsDeleting(false);
    } catch (err) {
      setDeleteError(errorMessage(err, "Could not delete them. Please try again."));
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-5 pb-12">
      <section className={cn(styles.rise, "relative overflow-hidden rounded-3xl bg-brand-dark px-4 pb-10 pt-8 text-white sm:px-8")}>
        <Ground />
        <div className="relative">
          <div className="text-center">
            <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">Wellness</h1>
            <p className="mt-2 text-sm text-mint sm:text-base">Take a few quiet minutes.</p>
            <div className="mt-5 inline-flex rounded-full bg-white/10 p-1.5" role="group" aria-label="Exercise">
              {EXERCISES.map((name) => (
                <button key={name} type="button" aria-pressed={exercise === name} onClick={() => setExercise(name)} className={choice(exercise === name)}>
                  {name}
                </button>
              ))}
            </div>
          </div>
          <div className="mt-6">
            {exercise === "Breathing" ? <Breathing onBreathed={(minutes) => change(localDate(), { add_breathing_minutes: minutes })} /> : <Grounding />}
          </div>
        </div>
      </section>

      {error && (
        <p role="alert" className="flex items-center gap-3 rounded-2xl bg-danger-light p-4 text-sm font-semibold text-danger">
          <AlertCircle className="h-5 w-5 shrink-0" /> {error}
        </p>
      )}

      {days && day ? (
        <div className="grid gap-5 lg:grid-cols-2">
          <CheckInTile day={day} order={1} onChange={(changes) => change(day.date, changes)} className="min-w-0" />
          <WeekTile days={days} chosen={day.date} onChoose={setChosen} order={2} className="min-w-0" />
        </div>
      ) : (
        !error && <div className="h-80 animate-pulse rounded-3xl bg-surface-muted" role="status" aria-label="Loading your check-ins" />
      )}

      <div className="flex flex-col gap-4 rounded-3xl bg-[#f3ebf9] p-5 sm:flex-row sm:items-center sm:p-6">
        <HeartHandshake className="h-8 w-8 shrink-0 text-[#6b3fa0]" />
        <p className="flex-1 text-sm leading-relaxed text-text-primary">
          <span className="block text-base font-bold">Feeling low for days, or need to talk?</span>
          Tele-MANAS is free, open 24 hours and answers in many Indian languages.
        </p>
        <a href="tel:14416" className={cn(buttonVariants({ size: "lg" }), "shrink-0 gap-2 bg-[#6b3fa0] px-5 text-sm hover:bg-[#59338a]")}>
          <Phone className="h-4 w-4" /> Call 14416
        </a>
      </div>

      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-1 text-sm text-text-secondary">
        <button type="button" onClick={() => setIsDeleting(true)} className="cursor-pointer font-semibold underline hover:text-danger">Delete all check-ins</button>
      </div>

      <Dialog open={isDeleting} title="Delete all check-ins?" description="Your mood, sleep, water and breathing of every day will be deleted. This can't be undone." onClose={() => setIsDeleting(false)}>
        {deleteError && <p role="alert" className="mb-4 text-sm font-semibold text-danger">{deleteError}</p>}
        <div className="flex gap-3">
          <Button variant="destructive" onClick={deleteAll}>Delete</Button>
          <Button variant="outline" onClick={() => setIsDeleting(false)}>Keep</Button>
        </div>
      </Dialog>
    </div>
  );
}
