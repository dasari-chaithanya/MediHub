import React from "react";
import Stepper from "./Stepper";

/** A glass that fills as the count goes up. 8 glasses only fill the picture: it is not a target. */
export default function WaterStepper({ glasses, onChange }: { glasses: number | null; onChange: (glasses: number) => void }) {
  const level = Math.min(1, (glasses ?? 0) / 8);
  return (
    <Stepper
      name="Water"
      value={glasses}
      text={glasses === null ? "Not filled in" : `${glasses} ${glasses === 1 ? "glass" : "glasses"}`}
      first={1}
      step={1}
      max={30}
      onChange={onChange}
    >
      <svg viewBox="0 0 40 48" className="h-12 w-10 shrink-0" aria-hidden="true">
        <defs>
          <clipPath id="glass">
            <path d="M6 4h28l-4 40H10Z" />
          </clipPath>
        </defs>
        <g clipPath="url(#glass)">
          <rect width="40" height="48" className="fill-[#e9f1fd]" />
          <rect width="40" height="48" className="fill-[#5b9bea] transition-transform duration-500 ease-out" style={{ transform: `translateY(${44 - level * 34}px)` }} />
        </g>
        <path d="M6 4h28l-4 40H10Z" fill="none" stroke="#1d5fc4" strokeWidth="2.4" strokeLinejoin="round" />
      </svg>
    </Stepper>
  );
}
