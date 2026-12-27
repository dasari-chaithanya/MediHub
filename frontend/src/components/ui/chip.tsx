import React from "react";
import { cn } from "@/lib/utils";

/** One choice in a row of choices. */
export function Chip({ chosen, className, ...props }: { chosen?: boolean } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      aria-pressed={chosen}
      className={cn(
        "inline-flex h-10 shrink-0 cursor-pointer items-center gap-2 rounded-full border px-4 text-sm font-semibold transition-[color,background-color,border-color,transform] duration-200 active:scale-[0.96]",
        chosen
          ? "border-brand-dark bg-brand-dark text-white"
          : "border-border bg-surface text-text-secondary hover:border-brand-muted hover:bg-brand-light hover:text-brand-dark",
        className
      )}
      {...props}
    />
  );
}
