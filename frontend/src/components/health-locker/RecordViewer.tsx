"use client";

import React, { useEffect, useState } from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import { Loader2, X } from "lucide-react";
import { fetchHealthFile } from "@/lib/api";
import { errorMessage } from "@/lib/utils";
import type { HealthDocument } from "@/types/medicine";

/** Shows a record over the page, without saving it on the device. */
export default function RecordViewer({ record, onClose }: { record: HealthDocument; onClose: () => void }) {
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let current = true;
    let made = "";
    fetchHealthFile(record.document_id)
      .then((file) => {
        if (!current) return;
        // The kind that was checked at upload, so the browser never guesses another one
        made = URL.createObjectURL(new Blob([file], { type: record.mime_type }));
        setUrl(made);
      })
      .catch((e) => current && setError(errorMessage(e, "The file couldn't be opened.")));
    return () => {
      current = false;
      if (made) URL.revokeObjectURL(made);
    };
  }, [record]);

  return (
    <DialogPrimitive.Root open onOpenChange={(open) => !open && onClose()}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-brand-dark/70 animate-fade-in" />
        <DialogPrimitive.Content aria-describedby={undefined} className="fixed inset-3 z-50 mx-auto flex max-w-5xl flex-col overflow-hidden rounded-3xl bg-surface shadow-lg focus:outline-none sm:inset-6">
          <div className="flex items-center gap-4 border-b border-border py-3 pl-5 pr-3">
            <DialogPrimitive.Title className="min-w-0 flex-1 truncate text-base font-bold text-text-primary">{record.title}</DialogPrimitive.Title>
            <DialogPrimitive.Close aria-label="Close" className="flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-full text-text-secondary hover:bg-surface-hover">
              <X className="h-5 w-5" />
            </DialogPrimitive.Close>
          </div>
          <div className="flex min-h-0 flex-1 items-center justify-center overflow-auto bg-surface-muted">
            {error ? (
              <p role="alert" className="p-6 text-sm font-semibold text-danger">{error}</p>
            ) : !url ? (
              <Loader2 className="h-8 w-8 animate-spin text-brand" aria-label="Opening the record" />
            ) : record.mime_type.startsWith("image/") ? (
              // eslint-disable-next-line @next/next/no-img-element -- a file from memory, which next/image can't load
              <img src={url} alt={record.title} className="max-h-full max-w-full object-contain" />
            ) : (
              <iframe src={url} title={record.title} className="h-full w-full" />
            )}
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
