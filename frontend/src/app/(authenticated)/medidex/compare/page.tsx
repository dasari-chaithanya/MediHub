"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, ArrowRightLeft, Search, ShieldAlert } from "lucide-react";
import { formLook } from "@/components/medidex/form-look";
import { BackLink } from "@/components/ui/back-link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { TONES } from "@/components/ui/tile";
import { fetchMedicineById, fetchMedicines } from "@/lib/api";
import { cn, errorMessage } from "@/lib/utils";
import { MedicineRecord } from "@/types/medicine";
import styles from "@/components/ui/motion.module.css";

/** A search box that picks one medicine from the database. */
function MedicinePicker({ onPick }: { onPick: (id: string) => void }) {
  const [text, setText] = useState("");
  const [found, setFound] = useState<{ text: string; medicines: MedicineRecord[]; error?: string } | null>(null);
  const query = text.trim();

  useEffect(() => {
    if (query.length < 2) return;
    let isCurrent = true;
    const timer = setTimeout(() => {
      fetchMedicines({ search: query, limit: 8 })
        .then((r) => isCurrent && setFound({ text: query, medicines: r.medicines }))
        .catch((err) => isCurrent && setFound({ text: query, medicines: [], error: errorMessage(err, "Search failed.") }));
    }, 300);
    return () => {
      isCurrent = false;
      clearTimeout(timer);
    };
  }, [query]);

  return (
    <div className="space-y-3">
      <div className="relative">
        <Search className="absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-brand" />
        <Input
          aria-label="Search for a medicine to compare"
          placeholder="Search for a medicine"
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="h-12 pl-11 text-base"
        />
      </div>
      {query.length >= 2 && found?.text === query && (
        <div className="max-h-80 divide-y divide-border overflow-y-auto rounded-2xl border border-border">
          {found.medicines.map((m) => (
            <button key={m.medicine_id} onClick={() => onPick(m.medicine_id)} className="w-full cursor-pointer p-3 text-left transition-colors hover:bg-brand-light">
              <span className="block text-sm font-bold text-text-primary">{m.product_name}</span>
              <span className="block text-xs text-text-secondary">{m.generic_composition}</span>
            </button>
          ))}
          {!found.medicines.length && <p className="p-3 text-sm text-text-secondary">{found.error ?? "No medicine found."}</p>}
        </div>
      )}
    </div>
  );
}

type Loaded = { medicine: MedicineRecord } | { error: string } | undefined;

function Compare() {
  const router = useRouter();
  const params = useSearchParams();
  const ids = [params.get("m1") ?? "", params.get("m2") ?? ""];
  const [loaded, setLoaded] = useState<Record<string, Loaded>>({});
  const missing = ids.filter((id) => id && !loaded[id]).join(",");

  useEffect(() => {
    if (!missing) return;
    let isCurrent = true;
    for (const id of new Set(missing.split(","))) {
      fetchMedicineById(id)
        .then((medicine) => isCurrent && setLoaded((all) => ({ ...all, [id]: { medicine } })))
        .catch((err) => isCurrent && setLoaded((all) => ({ ...all, [id]: { error: errorMessage(err, "Could not load it.") } })));
    }
    return () => {
      isCurrent = false;
    };
  }, [missing]);

  const pick = (slot: number, id: string) => {
    const next = ids.map((old, i) => (i === slot ? id : old));
    const query = new URLSearchParams();
    if (next[0]) query.set("m1", next[0]);
    if (next[1]) query.set("m2", next[1]);
    router.replace(`/medidex/compare?${query}`);
  };

  const medicines = ids.map((id) => {
    const entry = loaded[id];
    return entry && "medicine" in entry ? entry.medicine : null;
  });
  const [first, second] = medicines;

  const rows: { name: string; value: (m: MedicineRecord) => string | string[] }[] = [
    { name: "What's in it", value: (m) => m.generic_composition },
    { name: "Form", value: (m) => m.dosage_form },
    { name: "Made by", value: (m) => m.manufacturer },
    { name: "Used for", value: (m) => m.uses ?? [] },
    { name: "Possible side effects", value: (m) => m.side_effects ?? [] },
    { name: "Precautions", value: (m) => m.precautions ?? [] },
  ];

  return (
    <div className="mx-auto max-w-5xl space-y-5 pb-12">
      <BackLink href="/medidex">MediDex</BackLink>
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-text-primary">Compare medicines</h1>
        <p className="mt-1 text-sm text-text-secondary sm:text-base">See two medicines from MediDex side by side.</p>
      </div>

      <div className="relative grid grid-cols-1 gap-4 md:grid-cols-2">
        {ids.map((id, slot) => {
          const entry = loaded[id];
          const medicine = entry && "medicine" in entry ? entry.medicine : null;
          const { icon: Icon, tone } = formLook(medicine?.dosage_form);
          return (
            <div key={slot} className={styles.rise} style={{ "--order": slot + 1 } as React.CSSProperties}>
              <section
                aria-label={slot ? "Second medicine" : "First medicine"}
                className={cn("h-full rounded-3xl border p-5 sm:p-6", id ? "border-border bg-surface" : "border-dashed border-border-strong bg-surface-muted")}
              >
                {!id ? (
                  <>
                    <h2 className="mb-3 text-base font-bold text-text-primary">{slot ? "Second medicine" : "First medicine"}</h2>
                    <MedicinePicker onPick={(picked) => pick(slot, picked)} />
                  </>
                ) : !entry ? (
                  <div className="h-12 animate-pulse rounded-2xl bg-surface-muted" role="status" aria-label="Loading" />
                ) : (
                  <div className="flex items-center gap-4">
                    {medicine ? (
                      <>
                        <span className={cn("flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl", TONES[tone])}>
                          <Icon className="h-6 w-6" />
                        </span>
                        <h2 className="min-w-0 flex-1 text-lg font-extrabold leading-snug text-text-primary">{medicine.product_name}</h2>
                      </>
                    ) : (
                      <p className="flex flex-1 items-center gap-2 text-sm text-danger">
                        <AlertCircle className="h-4 w-4 shrink-0" /> {"error" in entry && entry.error}
                      </p>
                    )}
                    <Button size="sm" variant="outline" onClick={() => pick(slot, "")}>Change</Button>
                  </div>
                )}
              </section>
            </div>
          );
        })}
        <span className="absolute left-1/2 top-1/2 hidden h-12 w-12 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-4 border-background bg-brand-dark text-mint md:flex" aria-hidden="true">
          <ArrowRightLeft className="h-4 w-4" />
        </span>
      </div>

      {first && second && (
        <>
          <p className="flex items-start gap-3 rounded-3xl bg-[#fef1e8] p-5 text-sm leading-relaxed text-text-primary">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-warning" />
            <span>
              No doctor or pharmacist has checked these uses, side effects and precautions. Don&apos;t switch from one medicine to
              another because of this page. Ask your doctor or pharmacist first.
            </span>
          </p>
          <div className="divide-y divide-border overflow-hidden rounded-3xl border border-border bg-surface">
            {rows.map((row) => {
              const values = [first, second].map(row.value);
              const isSame = !!values[0].length && JSON.stringify(values[0]) === JSON.stringify(values[1]);
              return (
                <section key={row.name} className="space-y-3 p-5 sm:p-6">
                  <h3 className="flex items-center gap-3 text-sm font-bold text-brand-dark">
                    {row.name}
                    {isSame && <span className="rounded-full bg-brand-light px-2.5 py-0.5 text-xs font-semibold text-brand">Same in both</span>}
                  </h3>
                  <div className="grid grid-cols-1 gap-x-10 gap-y-4 md:grid-cols-2">
                    {[first, second].map((m, i) => {
                      const value = values[i];
                      return (
                        <div key={i} className="min-w-0 text-sm leading-relaxed text-text-primary">
                          <p className="mb-1 text-xs font-bold text-text-secondary md:hidden">{m.product_name}</p>
                          {Array.isArray(value) && value.length ? (
                            <ul className="list-disc space-y-1 pl-4 marker:text-brand">{value.map((v, j) => <li key={j}>{v}</li>)}</ul>
                          ) : (
                            <p>{(!Array.isArray(value) && value) || "Not in the database"}</p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </section>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}

export default function MedicineComparePage() {
  return (
    <Suspense>
      <Compare />
    </Suspense>
  );
}
