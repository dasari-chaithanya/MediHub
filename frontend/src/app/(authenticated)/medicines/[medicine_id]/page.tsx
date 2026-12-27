"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { AlertCircle, Archive, ArrowRightLeft, Bell, Check, Copy, FlaskConical, ShieldAlert } from "lucide-react";
import ItemDialog from "@/components/cabinet/ItemDialog";
import { fetchMedicineById, listCabinet, listSameMedicines } from "@/lib/api";
import SameNameWarning from "@/components/medicine-safety/SameNameWarning";
import { MedicineRecord } from "@/types/medicine";
import { formLook } from "@/components/medidex/form-look";
import { BackLink } from "@/components/ui/back-link";
import { Button } from "@/components/ui/button";
import { Ground, heroButton, heroButtonQuiet } from "@/components/ui/page-hero";
import { Tile, TONES } from "@/components/ui/tile";
import { cn } from "@/lib/utils";
import styles from "@/components/ui/motion.module.css";

export default function MedicineDetailPage() {
  const params = useParams();
  const medicineId = (params?.medicine_id as string) || "";
  // The key starts the page afresh when it moves from one medicine to another
  return <MedicineDetail key={medicineId} medicineId={medicineId} />;
}

function MedicineDetail({ medicineId }: { medicineId: string }) {
  const router = useRouter();

  const [medicine, setMedicine] = useState<MedicineRecord | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!medicineId) return;

    let isMounted = true;
    fetchMedicineById(medicineId)
      .then((data) => {
        if (isMounted) {
          setMedicine(data);
          setIsLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message || "Failed to load medicine details");
          setIsLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [medicineId]);

  // Both are extras: the page works without them
  const [isInCabinet, setIsInCabinet] = useState(false);
  const [isAdding, setIsAdding] = useState(false);
  const [same, setSame] = useState<MedicineRecord[]>([]);
  useEffect(() => {
    if (!medicine) return;
    let isMounted = true;
    listCabinet().then((all) => isMounted && setIsInCabinet(all.some((item) => item.medicine_id === medicine.medicine_id))).catch(() => {});
    listSameMedicines(medicine.medicine_id).then((all) => isMounted && setSame(all)).catch(() => {});
    return () => {
      isMounted = false;
    };
  }, [medicine]);

  if (isLoading) {
    return (
      <div className="mx-auto max-w-5xl animate-pulse space-y-5" role="status" aria-label="Loading the medicine">
        <div className="h-5 w-24 rounded-md bg-surface-muted" />
        <div className="h-48 rounded-3xl bg-surface-muted" />
        <div className="grid gap-5 md:grid-cols-2">
          <div className="h-40 rounded-3xl bg-surface-muted" />
          <div className="h-40 rounded-3xl bg-surface-muted" />
        </div>
      </div>
    );
  }

  if (error || !medicine) {
    const isNotFound = error?.toLowerCase().includes("not found");
    return (
      <div className="mx-auto max-w-xl space-y-5 py-12 text-center">
        <AlertCircle className="mx-auto h-12 w-12 text-danger" />
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-text-primary">
            {isNotFound ? "This medicine isn't in MediDex" : "This medicine couldn't be loaded"}
          </h1>
          <p className="mt-2 text-sm text-text-secondary">
            {isNotFound ? "The link may be old. Search for the medicine by name instead." : "Check your connection and try again."}
          </p>
        </div>
        <div className="flex justify-center gap-3">
          {!isNotFound && (
            <Button
              onClick={() => {
                setIsLoading(true);
                setError(null);
                fetchMedicineById(medicineId)
                  .then(setMedicine)
                  .catch((err) => setError(err.message || "Failed to load medicine details"))
                  .finally(() => setIsLoading(false));
              }}
            >
              Try again
            </Button>
          )}
          <Button variant="outline" onClick={() => router.push("/medidex")}>Back to MediDex</Button>
        </div>
      </div>
    );
  }

  const { icon: Icon, tone } = formLook(medicine.dosage_form);
  // "A 500mg + B 5mg" as one line each
  const ingredients = medicine.generic_composition?.split(" + ") ?? [];

  return (
    <div className="mx-auto max-w-5xl space-y-5 pb-12">
      <BackLink href="/medidex">MediDex</BackLink>

      <section className={cn(styles.rise, "relative overflow-hidden rounded-3xl bg-brand-dark p-6 text-white sm:p-8")}>
        <Ground />
        <div className="relative flex flex-wrap items-center gap-5">
          <span className={cn("flex h-16 w-16 shrink-0 items-center justify-center rounded-3xl sm:h-20 sm:w-20", TONES[tone])}>
            <Icon className="h-8 w-8 sm:h-10 sm:w-10" />
          </span>
          <div className="min-w-0 flex-1 basis-60">
            <h1 className="break-words text-3xl font-extrabold tracking-tight sm:text-4xl">{medicine.product_name}</h1>
            <p className="mt-1 text-sm text-mint sm:text-base">
              {[medicine.dosage_form, medicine.manufacturer].filter(Boolean).join(", made by ")}
            </p>
          </div>
        </div>
        <div className="relative mt-6 flex flex-wrap gap-3">
          <button className={heroButton} onClick={() => router.push(`/medicine-safety?medicine=${medicine.medicine_id}&mine=1`)}>
            <ShieldAlert className="h-4 w-4" /> Check with my other medicines
          </button>
          {isInCabinet ? (
            <Link href="/medidex" className={heroButtonQuiet}><Check className="h-4 w-4" /> In my cabinet</Link>
          ) : (
            <button className={heroButtonQuiet} onClick={() => setIsAdding(true)}><Archive className="h-4 w-4" /> Add to my cabinet</button>
          )}
          <button
            className={heroButtonQuiet}
            onClick={() => router.push(`/reminders/create?medicine=${encodeURIComponent(medicine.product_name)}`)}
          >
            <Bell className="h-4 w-4" /> Set a reminder
          </button>
          <button className={heroButtonQuiet} onClick={() => router.push(`/medidex/compare?m1=${medicine.medicine_id}`)}>
            <ArrowRightLeft className="h-4 w-4" /> Compare
          </button>
        </div>
      </section>

      <SameNameWarning medicine={{ medicine_id: medicine.medicine_id, name: medicine.product_name }} className="rounded-3xl p-5" />

      <Tile title={ingredients.length > 1 ? `What's in it: ${ingredients.length} ingredients` : "What's in it"} icon={FlaskConical} tone="green" order={1}>
        {ingredients.length ? (
          <ul className="flex flex-wrap gap-3">
            {ingredients.map((ingredient) => (
              <li key={ingredient} className="rounded-2xl bg-brand-light px-4 py-3 text-base font-bold text-brand-dark">
                {ingredient}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-text-secondary">The ingredients are not listed.</p>
        )}
        <p className="mt-4 text-sm leading-relaxed text-text-secondary">
          {medicine.ingredients_checked
            ? "Matches a public list of Indian medicines, but not reviewed by a doctor or pharmacist."
            : "Not checked against a second source yet."}{" "}
          For how much to take, follow your doctor or the strip.
        </p>
      </Tile>

      {same.length > 0 && (
        <Tile title={`${same.length} other ${same.length === 1 ? "brand" : "brands"} with the same ingredients`} icon={Copy} tone="blue" order={2}>
          <ul className="grid gap-3 sm:grid-cols-2">
            {same.map((other) => (
              <li key={other.medicine_id}>
                <Link href={`/medicines/${encodeURIComponent(other.medicine_id)}`} className="block h-full rounded-2xl bg-surface-muted p-4 transition-colors hover:bg-brand-light">
                  <span className="block text-sm font-bold text-text-primary">{other.product_name}</span>
                  <span className="block text-xs text-text-secondary">{other.manufacturer || "Maker not listed"}</span>
                </Link>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-sm leading-relaxed text-text-secondary">
            Don&apos;t take two of these together, because the doses add up. Ask your doctor or pharmacist before you change brands.
          </p>
        </Tile>
      )}

      {isAdding && (
        <ItemDialog
          draft={{ medicine_id: medicine.medicine_id, name: medicine.product_name, dosage_form: medicine.dosage_form, generic_composition: medicine.generic_composition }}
          onClose={() => setIsAdding(false)}
          onSaved={() => {
            setIsAdding(false);
            setIsInCabinet(true);
          }}
        />
      )}
    </div>
  );
}
