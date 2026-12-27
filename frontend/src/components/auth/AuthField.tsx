"use client";

import React, { useState } from "react";
import { AlertCircle, Eye, EyeOff, type LucideIcon } from "lucide-react";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

interface AuthFieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  id: string;
  label: string;
  icon: LucideIcon;
  error?: string;
}

/** A labelled box with an icon. Passwords get a button that shows them. */
export default function AuthField({ id, label, icon: Icon, error, type, ...input }: AuthFieldProps) {
  const [isShown, setIsShown] = useState(false);
  const isPassword = type === "password";

  return (
    <div>
      <label htmlFor={id} className="mb-2 block text-sm font-semibold text-text-primary">
        {label}
      </label>
      <div className="relative">
        <Icon className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-text-muted" />
        <Input
          id={id}
          type={isPassword && isShown ? "text" : type}
          aria-invalid={!!error}
          aria-describedby={error ? `${id}-error` : undefined}
          className={cn("h-13 rounded-2xl pl-12 text-base", isPassword && "pr-13", error && "border-danger focus-visible:ring-danger")}
          {...input}
        />
        {isPassword && (
          <button
            type="button"
            aria-label={isShown ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`}
            onClick={() => setIsShown(!isShown)}
            className="absolute right-1.5 top-1/2 flex h-10 w-10 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full text-text-secondary hover:bg-surface-hover"
          >
            {isShown ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
          </button>
        )}
      </div>
      {error && <FieldError id={`${id}-error`}>{error}</FieldError>}
    </div>
  );
}

export function FieldError({ id, children }: { id?: string; children: React.ReactNode }) {
  return (
    <p id={id} className="mt-1.5 flex items-center gap-1.5 text-sm font-medium text-danger">
      <AlertCircle className="h-4 w-4 shrink-0" /> {children}
    </p>
  );
}

export function FormError({ children }: { children: React.ReactNode }) {
  return (
    <p role="alert" className="flex items-center gap-3 rounded-2xl bg-danger-light p-4 text-sm font-medium text-danger">
      <AlertCircle className="h-5 w-5 shrink-0" /> {children}
    </p>
  );
}
