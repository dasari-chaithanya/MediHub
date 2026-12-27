"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { Download, Loader2, MoreVertical, Pencil, Plus, Trash2, UploadCloud } from "lucide-react";
import { LockerArt } from "@/components/art/page-art";
import RecordForm from "@/components/health-locker/RecordForm";
import RecordViewer from "@/components/health-locker/RecordViewer";
import { RECORD_TYPES } from "@/components/health-locker/record-types";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Dialog } from "@/components/ui/dialog";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { heroButton, PageHero } from "@/components/ui/page-hero";
import { ResultLine, TONES } from "@/components/ui/tile";
import { deleteHealthDocument, downloadHealthDocument, listHealthDocuments, updateHealthDocument, uploadHealthDocument } from "@/lib/api";
import { cn, errorMessage, formatDate } from "@/lib/utils";
import type { HealthDocument, HealthDocumentType } from "@/types/medicine";
import styles from "@/components/ui/motion.module.css";

type Open = { window: "upload"; file: File | null } | { window: "view" | "edit" | "delete"; record: HealthDocument } | null;

const menuItem = "flex cursor-pointer items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium";

export default function HealthLockerPage() {
  const [records, setRecords] = useState<HealthDocument[] | null>(null);
  const [shownType, setShownType] = useState<HealthDocumentType | null>(null);
  const [error, setError] = useState("");
  const [open, setOpen] = useState<Open>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  // Moving over a child also fires leave and enter, so they are counted
  const dragDepth = useRef(0);

  const load = useCallback(
    () =>
      listHealthDocuments()
        .then((reply) => {
          setRecords(reply.documents);
          setError("");
        })
        .catch((e) => setError(errorMessage(e, "Your records couldn't be loaded."))),
    []
  );

  useEffect(() => {
    load();
  }, [load]);

  const all = records ?? [];
  const kinds = RECORD_TYPES.map((kind) => ({ ...kind, count: all.filter((r) => r.document_type === kind.type).length })).filter((kind) => kind.count > 0);
  // A kind whose last record was deleted shows everything again
  const filter = kinds.some((kind) => kind.type === shownType) ? shownType : null;
  const shown = filter ? all.filter((r) => r.document_type === filter) : all;

  const withRecord = async (record: HealthDocument, action: () => Promise<unknown>, failed: string) => {
    setBusyId(record.document_id);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(errorMessage(e, failed));
    } finally {
      setBusyId(null);
    }
  };

  const download = (record: HealthDocument) =>
    withRecord(record, () => downloadHealthDocument(record.document_id, record.file_name), "The file couldn't be downloaded.");

  const remove = (record: HealthDocument) => {
    setOpen(null);
    return withRecord(record, async () => {
      await deleteHealthDocument(record.document_id);
      await load();
    }, "The record couldn't be deleted.");
  };

  const hasFiles = (e: React.DragEvent) => e.dataTransfer.types.includes("Files");

  return (
    <div
      className="relative mx-auto max-w-5xl space-y-6 pb-12"
      onDragEnter={(e) => {
        if (!hasFiles(e)) return;
        dragDepth.current += 1;
        setIsDragging(true);
      }}
      onDragLeave={(e) => {
        if (!hasFiles(e)) return;
        dragDepth.current -= 1;
        if (dragDepth.current <= 0) setIsDragging(false);
      }}
      onDragOver={(e) => hasFiles(e) && e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        dragDepth.current = 0;
        setIsDragging(false);
        if (e.dataTransfer.files[0]) setOpen({ window: "upload", file: e.dataTransfer.files[0] });
      }}
    >
      <PageHero title="Health Locker" text="Your prescriptions, reports and scans, stored encrypted." art={<LockerArt />}>
        <button type="button" onClick={() => setOpen({ window: "upload", file: null })} className={heroButton}>
          <Plus className="h-5 w-5" /> Add a record
        </button>
      </PageHero>

      {kinds.length > 0 && (
        <div className="flex flex-wrap gap-2" role="group" aria-label="Kind of record">
          <Chip chosen={!filter} onClick={() => setShownType(null)}>
            All <Count chosen={!filter}>{all.length}</Count>
          </Chip>
          {kinds.map((kind) => (
            <Chip key={kind.type} chosen={filter === kind.type} onClick={() => setShownType(kind.type)}>
              <kind.icon className="h-4 w-4" /> {kind.many} <Count chosen={filter === kind.type}>{kind.count}</Count>
            </Chip>
          ))}
        </div>
      )}

      {error && (
        <div className="flex flex-wrap items-center gap-4 rounded-2xl bg-danger-light p-4">
          <ResultLine result={{ type: "error", text: error }} />
          {!records && <Button size="sm" variant="outline" onClick={load}>Try again</Button>}
        </div>
      )}

      {!records ? (
        !error && (
          <div className="grid gap-4 md:grid-cols-2" role="status" aria-label="Loading your records">
            {[1, 2, 3, 4].map((i) => <div key={i} className="h-24 animate-pulse rounded-3xl bg-surface-muted" />)}
          </div>
        )
      ) : shown.length ? (
        <ul className="grid gap-4 md:grid-cols-2">
          {shown.map((record, i) => {
            const { icon: Icon, tone } = RECORD_TYPES.find((kind) => kind.type === record.document_type) ?? RECORD_TYPES[RECORD_TYPES.length - 1];
            const isBusy = busyId === record.document_id;
            return (
              <li key={record.document_id} className={cn(styles.rise, "min-w-0")} style={{ "--order": Math.min(i, 8) / 2 } as React.CSSProperties}>
                <div className={cn(styles.tile, "flex h-full items-center gap-4 rounded-3xl border border-border bg-surface p-4 sm:p-5")}>
                  <button
                    type="button"
                    onClick={() => setOpen({ window: "view", record })}
                    className="group flex min-w-0 flex-1 cursor-pointer items-center gap-4 rounded-2xl text-left"
                  >
                    <span className={cn(styles.icon, "flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl", TONES[tone])}>
                      {isBusy ? <Loader2 className="h-6 w-6 animate-spin" /> : <Icon className="h-6 w-6" />}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block break-words text-base font-bold leading-snug text-text-primary group-hover:text-brand">{record.title}</span>
                      <span className="mt-0.5 block text-xs leading-relaxed text-text-secondary">
                        {record.document_type}, added {formatDate(record.uploaded_at)}
                      </span>
                    </span>
                  </button>
                  <div className="flex shrink-0">
                    <Button variant="ghost" size="icon" aria-label={`Download ${record.title}`} disabled={isBusy} onClick={() => download(record)} className="rounded-full text-brand">
                      <Download className="h-5 w-5" />
                    </Button>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" aria-label={`More for ${record.title}`} disabled={isBusy} className="rounded-full text-text-secondary">
                          <MoreVertical className="h-5 w-5" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end" className="w-60 p-1.5">
                        <DropdownMenuItem className={menuItem} onSelect={() => setOpen({ window: "edit", record })}>
                          <Pencil className="h-4 w-4" /> Change name or kind
                        </DropdownMenuItem>
                        <DropdownMenuItem className={cn(menuItem, "text-danger focus:text-danger")} onSelect={() => setOpen({ window: "delete", record })}>
                          <Trash2 className="h-4 w-4" /> Delete
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      ) : (
        <button
          type="button"
          onClick={() => setOpen({ window: "upload", file: null })}
          className="flex w-full cursor-pointer flex-col items-center gap-4 rounded-3xl border-2 border-dashed border-border-strong bg-surface px-5 py-14 text-center transition-colors hover:border-brand hover:bg-brand-light"
        >
          <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-light text-brand">
            <UploadCloud className="h-7 w-7" />
          </span>
          <span>
            <span className="block text-lg font-bold text-text-primary">Add your first record</span>
            <span className="mt-1 block text-sm text-text-secondary">Drop a file here, or tap to choose one. PDF, JPG or PNG, up to 10 MB.</span>
          </span>
        </button>
      )}

      {isDragging && (
        <div className="pointer-events-none absolute -inset-2 z-20 flex items-start justify-center rounded-3xl border-4 border-dashed border-brand bg-brand-light/90 pt-40 animate-fade-in">
          <p className="flex items-center gap-3 text-xl font-extrabold text-brand-dark">
            <UploadCloud className="h-7 w-7" /> Drop the file to add it
          </p>
        </div>
      )}

      <Dialog open={open?.window === "upload"} title="Add a record" onClose={() => setOpen(null)}>
        {open?.window === "upload" && (
          <RecordForm
            firstFile={open.file}
            onCancel={() => setOpen(null)}
            onSave={async (title, type, file) => {
              if (file) await uploadHealthDocument(title, type, file);
              setOpen(null);
              setShownType(null);
              await load();
            }}
          />
        )}
      </Dialog>

      {open?.window === "view" && <RecordViewer record={open.record} onClose={() => setOpen(null)} />}

      <Dialog open={open?.window === "edit"} title="Change this record" onClose={() => setOpen(null)}>
        {open?.window === "edit" && (
          <RecordForm
            record={open.record}
            onCancel={() => setOpen(null)}
            onSave={async (title, type) => {
              await updateHealthDocument(open.record.document_id, title, type);
              setOpen(null);
              await load();
            }}
          />
        )}
      </Dialog>

      <Dialog
        open={open?.window === "delete"}
        title="Delete this record?"
        description={open?.window === "delete" ? `"${open.record.title}" and its file will be deleted. This can't be undone.` : undefined}
        onClose={() => setOpen(null)}
      >
        {open?.window === "delete" && (
          <div className="flex gap-3">
            <Button variant="destructive" onClick={() => remove(open.record)}>Delete</Button>
            <Button variant="outline" onClick={() => setOpen(null)}>Keep</Button>
          </div>
        )}
      </Dialog>
    </div>
  );
}

function Count({ chosen, children }: { chosen: boolean; children: React.ReactNode }) {
  return <span className={cn("rounded-full px-2 text-xs font-bold", chosen ? "bg-white/20" : "bg-surface-muted")}>{children}</span>;
}
