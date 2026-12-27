import React from "react";
import { Minus, Plus } from "lucide-react";

interface StepperProps {
  /** What is counted, such as "Water" */
  name: string;
  value: number | null;
  /** The value in words, such as "3 glasses" */
  text: string;
  /** Where the first tap on plus goes when nothing is filled in */
  first: number;
  step: number;
  max: number;
  onChange: (value: number) => void;
  /** A small picture of the value */
  children?: React.ReactNode;
}

const button =
  "flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-full bg-surface-muted text-text-primary transition-[background-color,transform] duration-200 hover:bg-brand-light active:scale-90 disabled:cursor-default disabled:opacity-40";

export default function Stepper({ name, value, text, first, step, max, onChange, children }: StepperProps) {
  return (
    <div role="group" aria-label={name} className="flex items-center gap-3">
      {children}
      <div className="mr-auto min-w-0">
        <p className="text-sm font-semibold text-text-secondary">{name}</p>
        <p aria-live="polite" className="text-lg font-extrabold leading-tight text-text-primary">{text}</p>
      </div>
      <button type="button" aria-label={`Less ${name.toLowerCase()}`} disabled={!value} onClick={() => onChange(Math.max(0, (value ?? 0) - step))} className={button}>
        <Minus className="h-4 w-4" />
      </button>
      <button
        type="button"
        aria-label={`More ${name.toLowerCase()}`}
        disabled={value !== null && value >= max}
        onClick={() => onChange(value === null ? first : Math.min(max, value + step))}
        className={button}
      >
        <Plus className="h-4 w-4" />
      </button>
    </div>
  );
}
