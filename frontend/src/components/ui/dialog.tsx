"use client";

import React from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import { X } from "lucide-react";

/** A window over the page. Escape and a click outside close it, and the keyboard stays inside. */
export function Dialog({
  open,
  title,
  description,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  description?: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={(next) => !next && onClose()}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-brand-dark/50 animate-fade-in" />
        <div className="pointer-events-none fixed inset-0 z-50 flex items-end justify-center p-4 sm:items-center">
          <DialogPrimitive.Content
            {...(description ? {} : { "aria-describedby": undefined })}
            className="pointer-events-auto max-h-full w-full max-w-md overflow-y-auto rounded-3xl bg-surface p-6 shadow-lg animate-slide-up focus:outline-none"
          >
            <div className="mb-5 flex items-start justify-between gap-4">
              <div>
                <DialogPrimitive.Title className="text-lg font-extrabold tracking-tight text-text-primary">{title}</DialogPrimitive.Title>
                {description && (
                  <DialogPrimitive.Description className="mt-1 text-sm text-text-secondary">{description}</DialogPrimitive.Description>
                )}
              </div>
              <DialogPrimitive.Close
                aria-label="Close"
                className="-mr-2 -mt-2 flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-full text-text-secondary hover:bg-surface-hover"
              >
                <X className="h-5 w-5" />
              </DialogPrimitive.Close>
            </div>
            {children}
          </DialogPrimitive.Content>
        </div>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
