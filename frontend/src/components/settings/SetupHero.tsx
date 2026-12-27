"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowRight, Minus } from "lucide-react";
import { cn } from "@/lib/utils";
import SetupPlant from "./SetupPlant";
import type { SetupStep } from "./use-setup";
import styles from "@/components/ui/motion.module.css";

const NUMBERS = ["", "One", "Two", "Three", "Four"];

function summary(steps: SetupStep[]): string {
  if (steps.some((step) => step.status === "loading")) return "Checking what's set up…";
  const done = steps.filter((step) => step.status === "done").length;
  if (done === steps.length) return "Everything is set up. Your plant is in full leaf.";
  if (steps.some((step) => step.status === "unknown")) return "Some of your setup couldn't be checked. Refresh to try again.";
  if (done === 0) return "Five quick safety steps to set up. Each one grows a leaf.";
  return `${NUMBERS[done]} of five safety steps ${done === 1 ? "is" : "are"} done. Each one grows a leaf.`;
}

/** The top of Settings: what is still worth setting up. */
export default function SetupHero({ steps, onShowAlerts }: { steps: SetupStep[]; onShowAlerts: () => void }) {
  const [active, setActive] = useState<SetupStep["key"] | null>(null);

  return (
    <section className={cn(styles.rise, "relative overflow-hidden rounded-3xl bg-brand-dark text-white")}>
      {/* The ground, the full width of the panel */}
      <svg viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-x-0 bottom-0 h-16 w-full">
        <path d="M0 20V15C30 15 45 2 72 2S94 7 100 9V20Z" fill="#0c4230" />
      </svg>

      <div className="relative p-6 sm:max-w-[62%] sm:p-8">
        <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight">Settings</h1>
        <p role="status" className="mt-2 text-sm sm:text-base text-mint">
          {summary(steps)}
        </p>

        <ul className="-mx-3 mt-5 grid max-w-md gap-0.5">
          {steps.map((step) => {
            const highlight = {
              onMouseEnter: () => setActive(step.key),
              onMouseLeave: () => setActive(null),
              onFocus: () => setActive(step.key),
              onBlur: () => setActive(null),
            };
            const row = "group flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left transition-colors hover:bg-white/10 focus-visible:outline-white";
            const content = <StepRow step={step} />;
            return (
              <li key={step.key}>
                {step.href.startsWith("#") ? (
                  <button type="button" className={cn(row, "cursor-pointer")} onClick={onShowAlerts} {...highlight}>
                    {content}
                  </button>
                ) : (
                  <Link href={step.href} className={row} {...highlight}>
                    {content}
                  </Link>
                )}
              </li>
            );
          })}
        </ul>
      </div>

      {/* Below the steps on phones, beside them on wider screens */}
      <div className="relative h-52 sm:absolute sm:right-4 sm:bottom-0 sm:h-[96%] sm:w-[40%]">
        <SetupPlant steps={steps} active={active} />
      </div>
    </section>
  );
}

function StepRow({ step }: { step: SetupStep }) {
  const done = step.status === "done";
  return (
    <>
      <span
        className={cn(
          "flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 transition-colors",
          done ? "border-mint bg-mint text-brand-dark" : "border-white/40",
          step.status === "loading" && "animate-pulse"
        )}
      >
        {done && (
          <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true">
            <path className={styles.tick} d="M5 13l4 4L19 7" pathLength={1} fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        )}
        {step.status === "unknown" && <Minus className="h-3.5 w-3.5" />}
      </span>
      <span className="min-w-0">
        <span className="block text-sm font-semibold leading-snug">
          {step.label}
          <span className="sr-only">
            {done ? ", done" : step.status === "todo" ? ", not done yet" : step.status === "unknown" ? ", couldn't be checked" : ""}
          </span>
        </span>
        {step.status === "todo" && <span className="block text-xs text-mint/80">{step.reason}</span>}
      </span>
      {step.status === "todo" && (
        <ArrowRight className="ml-auto h-4 w-4 shrink-0 text-mint transition-transform group-hover:translate-x-1" />
      )}
    </>
  );
}
