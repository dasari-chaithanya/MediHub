import React from "react";
import { AlertCircle, type LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import styles from "./motion.module.css";

// The soft colours from the design pictures, one for each kind of thing
export const TONES = {
  green: "bg-brand-light text-brand",
  orange: "bg-[#fef1e8] text-[#c2570c]",
  violet: "bg-[#f3ebf9] text-[#6b3fa0]",
  blue: "bg-[#e9f1fd] text-[#1d5fc4]",
  red: "bg-danger-light text-danger",
};
export type Tone = keyof typeof TONES;

interface TileProps {
  title: string;
  icon: LucideIcon;
  iconClassName?: string;
  tone: Tone;
  /** Place in the order the tiles appear */
  order: number;
  /** Shown at the right of the title */
  action?: React.ReactNode;
  id?: string;
  className?: string;
  children: React.ReactNode;
}

/** One widget: an icon, a title and what belongs to it. */
export function Tile({ title, icon: Icon, iconClassName, tone, order, action, id, className, children }: TileProps) {
  return (
    <div className={cn(styles.rise, className)} style={{ "--order": order } as React.CSSProperties}>
      <section
        id={id}
        tabIndex={id ? -1 : undefined}
        aria-label={title}
        className={cn(styles.tile, "h-full scroll-mt-6 rounded-3xl border border-border bg-surface p-5 sm:p-6")}
      >
        <div className="mb-5 flex items-center gap-3">
          <span className={cn(styles.icon, "flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl", TONES[tone])}>
            <Icon className={cn("h-5 w-5", iconClassName)} />
          </span>
          <h2 className="mr-auto text-base font-bold text-text-primary">{title}</h2>
          {action}
        </div>
        {children}
      </section>
    </div>
  );
}

/** Opens and closes its content in place. Closed content can't be reached with the keyboard. */
export function Reveal({ open, children }: { open: boolean; children: React.ReactNode }) {
  return (
    <div className={cn(styles.reveal, open && styles.revealOpen)} inert={!open}>
      <div>{children}</div>
    </div>
  );
}

export type Result = { type: "success" | "error"; text: string } | null;

/** Says how a save went. */
export function ResultLine({ result }: { result: Result }) {
  if (!result) return null;
  const success = result.type === "success";
  return (
    <p
      role={success ? "status" : "alert"}
      className={cn("flex items-center gap-2 text-sm font-medium", success ? "text-brand" : "text-danger")}
    >
      {success ? (
        <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" aria-hidden="true">
          <path className={styles.tick} d="M5 13l4 4L19 7" pathLength={1} fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      ) : (
        <AlertCircle className="h-4 w-4 shrink-0" />
      )}
      {result.text}
    </p>
  );
}

export const fieldLabel = "block text-xs font-semibold text-text-secondary mb-1.5";
