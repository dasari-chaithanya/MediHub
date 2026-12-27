"use client";

import React, { useState } from "react";
import { FileCheck, Loader2, UploadCloud } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input, selectStyle } from "@/components/ui/input";
import { fieldLabel, ResultLine } from "@/components/ui/tile";
import { cn, errorMessage } from "@/lib/utils";
import type { HealthDocument, HealthDocumentType } from "@/types/medicine";
import { formatBytes, RECORD_TYPES } from "./record-types";

const withoutEnding = (fileName: string) => fileName.replace(/\.[^/.]+$/, "");

interface RecordFormProps {
  /** The record to change. Without it, the form asks for a file */
  record?: HealthDocument;
  /** A file that was dropped on the page */
  firstFile?: File | null;
  onSave: (title: string, type: HealthDocumentType, file: File | null) => Promise<void>;
  onCancel: () => void;
}

/** The name, kind and file of one record. */
export default function RecordForm({ record, firstFile = null, onSave, onCancel }: RecordFormProps) {
  const [file, setFile] = useState<File | null>(firstFile);
  const [title, setTitle] = useState(record?.title ?? (firstFile ? withoutEnding(firstFile.name) : ""));
  const [type, setType] = useState<HealthDocumentType>(record?.document_type ?? "Prescription");
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");

  const chooseFile = (chosen: File | undefined) => {
    if (!chosen) return;
    setFile(chosen);
    setError("");
    if (!title.trim()) setTitle(withoutEnding(chosen.name));
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!record && !file) {
      setError("Choose a file first.");
      return;
    }
    setIsSaving(true);
    setError("");
    try {
      await onSave(title.trim(), type, file);
    } catch (e) {
      setError(errorMessage(e, "The record couldn't be saved. Please try again."));
      setIsSaving(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-5">
      {!record && (
        <label
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            e.stopPropagation();
            chooseFile(e.dataTransfer.files[0]);
          }}
          className={cn(
            "flex cursor-pointer items-center gap-4 rounded-2xl border-2 border-dashed p-4 transition-colors focus-within:border-brand hover:border-brand hover:bg-brand-light",
            file ? "border-brand bg-brand-light" : "border-border-strong bg-background"
          )}
        >
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-brand text-white">
            {file ? <FileCheck className="h-5 w-5" /> : <UploadCloud className="h-5 w-5" />}
          </span>
          <span className="min-w-0">
            <span className="block break-words text-sm font-bold text-text-primary">{file ? file.name : "Choose a file or drop it here"}</span>
            <span className="block text-xs text-text-secondary">{file ? `${formatBytes(file.size)}. Tap to change it` : "PDF, JPG or PNG, up to 10 MB"}</span>
          </span>
          <input
            type="file"
            aria-label="File"
            accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
            onChange={(e) => chooseFile(e.target.files?.[0])}
            className="sr-only"
          />
        </label>
      )}
      <div>
        <label htmlFor="record-title" className={fieldLabel}>Name</label>
        <Input id="record-title" placeholder="Such as Blood test, June" value={title} onChange={(e) => setTitle(e.target.value)} required pattern=".*\S.*" />
      </div>
      <div>
        <label htmlFor="record-type" className={fieldLabel}>Kind</label>
        <select id="record-type" value={type} onChange={(e) => setType(e.target.value as HealthDocumentType)} className={selectStyle}>
          {RECORD_TYPES.map(({ type: option }) => (
            <option key={option}>{option}</option>
          ))}
        </select>
      </div>
      {error && <ResultLine result={{ type: "error", text: error }} />}
      <div className="flex gap-3">
        <Button type="submit" disabled={isSaving}>
          {isSaving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          {record ? "Save changes" : isSaving ? "Uploading" : "Upload"}
        </Button>
        <Button type="button" variant="outline" onClick={onCancel} disabled={isSaving}>Cancel</Button>
      </div>
    </form>
  );
}
