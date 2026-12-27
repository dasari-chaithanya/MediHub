import React from "react";
import { cn } from "@/lib/utils";
import type { SetupStep } from "./use-setup";
import styles from "@/components/ui/motion.module.css";

// Where each step's leaf joins the stem, from the ground up
const LEAVES = [
  "translate(171 252) rotate(8) scale(1.3)",
  "translate(181 211) scale(-1.25 1.25) rotate(4)",
  "translate(190 172) rotate(-4) scale(1.12)",
  "translate(186 130) scale(-1 1) rotate(-6)",
  "translate(191 52) rotate(-62) scale(0.9)",
];

/** Ayuva's sprout: one leaf for each setup step, filled in when the step is done. */
export default function SetupPlant({ steps, active }: { steps: SetupStep[]; active: SetupStep["key"] | null }) {
  return (
    <svg viewBox="0 -45 360 345" preserveAspectRatio="xMidYMax meet" aria-hidden="true" className="h-full w-full overflow-visible">
      <defs>
        <linearGradient id="settings-leaf" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#5fc498" />
          <stop offset="1" stopColor="#c4ecd6" />
        </linearGradient>
      </defs>

      {/* Leaves further back */}
      <g fill="#0f6a4c">
        <path d="M250 300C236 214 268 132 344 92c22 84-10 166-94 208Z" />
        <path d="M112 300C116 232 82 172 14 150c-8 70 28 128 98 150Z" />
      </g>

      <g className={styles.sway}>
        <path
          className={styles.stem}
          d="M170 300C160 230 205 190 186 130 176 95 186 70 191 52"
          pathLength={1}
          fill="none"
          stroke="#8fd6b4"
          strokeWidth="6"
          strokeLinecap="round"
        />
        {steps.map((step, i) => (
          <g key={step.key} transform={LEAVES[i]}>
            <g className={cn(styles.leaf, active === step.key && styles.leafActive)}>
              {step.status === "done" ? (
                <g className={styles.grow} style={{ "--order": i } as React.CSSProperties}>
                  <path d="M0 0C16-36 60-48 100-24 78 10 30 20 0 0Z" fill="url(#settings-leaf)" />
                  <path d="M0 0C34-10 66-18 100-24 78 10 30 20 0 0Z" fill="#1a7c5b" opacity="0.35" />
                  <path d="M0 0C34-10 60-17 84-21" fill="none" stroke="#e8f5f0" strokeWidth="1.5" strokeLinecap="round" />
                </g>
              ) : (
                <path
                  d="M0 0C16-36 60-48 100-24 78 10 30 20 0 0Z"
                  fill="#ffffff"
                  fillOpacity={active === step.key ? 0.22 : 0.07}
                  stroke="#a9dcc3"
                  strokeOpacity="0.75"
                  strokeWidth="1.5"
                  strokeDasharray="4 5"
                  strokeLinecap="round"
                />
              )}
            </g>
          </g>
        ))}
      </g>
    </svg>
  );
}
