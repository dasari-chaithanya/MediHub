"use client";

import React, { useEffect, useRef, useState } from "react";
import { heroButton, heroButtonQuiet } from "@/components/ui/page-hero";
import { cn } from "@/lib/utils";
import Lotus from "./Lotus";

const IN = "Breathe in";
const HOLD = "Hold";
const OUT = "Breathe out";

const PATTERNS = [
  { name: "Calm", text: "In for 4 seconds, out for 6.", phases: [[IN, 4], [OUT, 6]] },
  { name: "Box", text: "In, hold, out, hold. 4 seconds each.", phases: [[IN, 4], [HOLD, 4], [OUT, 4], [HOLD, 4]] },
  { name: "Even", text: "In for 5 seconds, out for 5.", phases: [[IN, 5], [OUT, 5]] },
] as const;
const LENGTHS = [1, 3, 5, 10];

export const choice = (chosen: boolean) =>
  cn(
    "h-11 cursor-pointer rounded-full px-4 text-sm font-bold transition-colors focus-visible:outline-white sm:px-5",
    chosen ? "bg-white text-brand-dark" : "text-mint hover:text-white"
  );

/** A lotus to breathe with. onBreathed gets the whole minutes that were done. */
export default function Breathing({ onBreathed }: { onBreathed: (minutes: number) => void }) {
  const [pattern, setPattern] = useState<(typeof PATTERNS)[number]>(PATTERNS[0]);
  const [minutes, setMinutes] = useState(3);
  const [run, setRun] = useState<{ startedAt: number; seconds: number } | null>(null);
  const [passed, setPassed] = useState(0);
  const [isDone, setIsDone] = useState(false);

  const report = useRef(onBreathed);
  useEffect(() => {
    report.current = onBreathed;
  }, [onBreathed]);

  useEffect(() => {
    if (!run) return;
    // Measured from the clock, because browsers slow timers down in background tabs
    const timer = setInterval(() => {
      const now = (Date.now() - run.startedAt) / 1000;
      setPassed(Math.min(now, run.seconds));
      if (now >= run.seconds) {
        setRun(null);
        setIsDone(true);
        report.current(run.seconds / 60);
      }
    }, 200);
    return () => clearInterval(timer);
  }, [run]);

  const start = () => {
    setIsDone(false);
    setPassed(0);
    setRun({ startedAt: Date.now(), seconds: minutes * 60 });
  };
  const stop = () => {
    const done = Math.floor(passed / 60);
    if (done > 0) onBreathed(done);
    setRun(null);
  };

  const { phase, isOpen } = phaseAt(pattern.phases, passed);
  const left = run ? Math.ceil(run.seconds - passed) : 0;

  return (
    <div className="text-center">
      <Lotus isOpen={run ? isOpen : true} seconds={run ? phase[1] : 0.8} />
      <div className="mt-4 flex h-20 flex-col items-center justify-center">
        <p className="text-3xl font-extrabold">{run ? phase[0] : isDone ? "Well done" : "Ready when you are"}</p>
        {run && (
          <p className="mt-1 text-lg font-semibold tabular-nums text-mint">
            {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")} left
          </p>
        )}
      </div>
      {run ? (
        <button type="button" onClick={stop} className={cn(heroButtonQuiet, "mt-4 px-8")}>Stop</button>
      ) : (
        <div className="mt-4 flex flex-col items-center gap-4">
          <div className="flex flex-wrap justify-center gap-3">
            <div className="flex rounded-full bg-white/10 p-1.5" role="group" aria-label="Pattern">
              {PATTERNS.map((p) => (
                <button key={p.name} type="button" aria-pressed={p === pattern} onClick={() => setPattern(p)} className={choice(p === pattern)}>
                  {p.name}
                </button>
              ))}
            </div>
            <div className="flex rounded-full bg-white/10 p-1.5" role="group" aria-label="How long">
              {LENGTHS.map((n) => (
                <button key={n} type="button" aria-pressed={minutes === n} onClick={() => setMinutes(n)} className={cn(choice(minutes === n), "px-3 sm:px-4")}>
                  {n} min
                </button>
              ))}
            </div>
          </div>
          <button type="button" onClick={start} className={cn(heroButton, "px-10 text-base")}>{isDone ? "Start again" : "Start"}</button>
        </div>
      )}
      <p className="mt-5 text-sm text-mint">{pattern.text} Stop if you feel dizzy.</p>
    </div>
  );
}

type Phase = readonly [string, number];

/** Which part of the breath it is, and whether the lotus is open then. */
function phaseAt(phases: readonly Phase[], seconds: number): { phase: Phase; isOpen: boolean } {
  let rest = seconds % phases.reduce((sum, [, length]) => sum + length, 0);
  let isOpen = false;
  for (const phase of phases) {
    if (phase[0] === IN) isOpen = true;
    if (phase[0] === OUT) isOpen = false;
    if (rest < phase[1]) return { phase, isOpen };
    rest -= phase[1];
  }
  return { phase: phases[0], isOpen: true };
}
