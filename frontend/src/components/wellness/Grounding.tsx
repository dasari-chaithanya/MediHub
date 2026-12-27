"use client";

import React, { useState } from "react";
import { Check, Ear, Eye, Flower2, Hand, Utensils, type LucideIcon } from "lucide-react";
import { heroButton, heroButtonQuiet } from "@/components/ui/page-hero";
import { cn } from "@/lib/utils";
import styles from "@/components/ui/motion.module.css";

const STEPS: { count: number; what: string; icon: LucideIcon }[] = [
  { count: 5, what: "things you can see", icon: Eye },
  { count: 4, what: "things you can touch", icon: Hand },
  { count: 3, what: "things you can hear", icon: Ear },
  { count: 2, what: "things you can smell", icon: Flower2 },
  { count: 1, what: "thing you can taste", icon: Utensils },
];

/** The 5-4-3-2-1 exercise: notice things around you, one tap for each. */
export default function Grounding() {
  const [step, setStep] = useState(0);
  const [found, setFound] = useState(0);

  const next = () => {
    setStep(step + 1);
    setFound(0);
  };
  const again = () => {
    setStep(0);
    setFound(0);
  };

  if (step === STEPS.length) {
    return (
      <div className="flex min-h-96 flex-col items-center justify-center text-center">
        <p role="status" className="text-3xl font-extrabold">Well done</p>
        <p className="mt-2 max-w-sm text-mint">Take one slow breath, and notice how you feel now.</p>
        <button type="button" onClick={again} className={cn(heroButton, "mt-6 px-8")}>Start again</button>
      </div>
    );
  }

  const { count, what, icon: Icon } = STEPS[step];
  return (
    <div className="flex min-h-96 flex-col items-center justify-center text-center">
      <div key={step} className={cn(styles.rise, "flex flex-col items-center")}>
        <span className="flex h-20 w-20 items-center justify-center rounded-full bg-[#dccbf2] text-[#6b3fa0]">
          <Icon className="h-10 w-10" />
        </span>
        <p aria-live="polite" className="mt-5 text-3xl font-extrabold">Find {count} {what}</p>
        <p className="mt-2 text-mint">Tap a circle for each one.</p>
        <div className="mt-6 flex gap-3">
          {Array.from({ length: count }, (_, i) => (
            <button
              key={i}
              type="button"
              aria-label={`${i + 1} of ${count}`}
              aria-pressed={i < found}
              onClick={() => (i + 1 === count && found === count - 1 ? next() : setFound(i < found ? i : i + 1))}
              className={cn(
                "flex h-13 w-13 cursor-pointer items-center justify-center rounded-full border-2 transition-[background-color,border-color,transform] duration-200 active:scale-90 focus-visible:outline-white",
                i < found ? "border-[#8fd6b4] bg-[#8fd6b4] text-brand-dark" : "border-white/40 hover:border-white"
              )}
            >
              {i < found && <Check className="h-6 w-6" strokeWidth={3} />}
            </button>
          ))}
        </div>
      </div>
      <button type="button" onClick={next} className={cn(heroButtonQuiet, "mt-8")}>Next</button>
      <p className="mt-4 text-sm text-mint">Step {step + 1} of {STEPS.length}</p>
    </div>
  );
}
