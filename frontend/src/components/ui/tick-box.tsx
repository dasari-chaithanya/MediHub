import React from "react";
import { cn } from "@/lib/utils";

/** A checkbox or radio button with its label, big enough to tap. */
export function TickBox({ label, className, ...input }: { label: React.ReactNode } & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label
      className={cn(
        "flex min-h-12 cursor-pointer items-center gap-3 rounded-2xl border border-border bg-surface px-4 py-2.5 text-sm font-medium leading-snug text-text-primary transition-colors hover:border-brand-muted hover:bg-background has-[:checked]:border-brand has-[:checked]:bg-brand-light has-[:disabled]:cursor-default has-[:disabled]:opacity-60",
        className
      )}
    >
      <input type="checkbox" className="h-5 w-5 shrink-0 accent-brand" {...input} />
      <span>{label}</span>
    </label>
  );
}
