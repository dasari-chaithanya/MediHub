"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Archive, Loader2, X } from "lucide-react";
import MedicinePicker from "@/components/medicine-safety/MedicinePicker";
import { SameNameNotice } from "@/components/medicine-safety/SameNameWarning";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { checkMedicines, fetchMedicineById, listCabinet, listReminders } from "@/lib/api";
import { cn, errorMessage } from "@/lib/utils";
import type { ChosenMedicine, Clash, SafetyCheck, Severity } from "@/types/medicine-safety";

const MOST = 20;

const SEVERITY: Record<Severity, { name: string; style: string; card: string }> = {
  Major: { name: "Serious", style: "bg-danger text-white", card: "border-danger/30 bg-danger-light" },
  Moderate: { name: "Moderate", style: "bg-[#fbd9c0] text-[#7c3203]", card: "border-[#f7d3b8] bg-[#fef6f0]" },
  Minor: { name: "Minor", style: "bg-surface-muted text-text-secondary", card: "" },
  Unknown: { name: "Seriousness not known", style: "bg-surface-muted text-text-secondary", card: "" },
};

const keyOf = (medicine: ChosenMedicine) => medicine.medicine_id ?? medicine.name.toLowerCase();

const add = (list: ChosenMedicine[], more: ChosenMedicine[]) =>
  more.reduce((all, one) => (all.some((m) => keyOf(m) === keyOf(one)) ? all : [...all, one]), list).slice(0, MOST);

export default function CheckTogether({ firstMedicineId, startWithMine }: { firstMedicineId: string | null; startWithMine?: boolean }) {
  const [chosen, setChosen] = useState<ChosenMedicine[]>([]);
  const [result, setResult] = useState<{ chosen: ChosenMedicine[]; check: SafetyCheck } | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!firstMedicineId) return;
    let current = true;
    fetchMedicineById(firstMedicineId)
      .then((m) => current && setChosen((old) => add(old, [{ medicine_id: m.medicine_id, name: m.product_name }])))
      .catch((e) => current && setMessage(errorMessage(e, "That medicine couldn't be loaded.")));
    return () => {
      current = false;
    };
  }, [firstMedicineId]);

  useEffect(() => {
    if (chosen.length === 0) return;
    let current = true; // an older, slower reply must not replace a newer one
    checkMedicines(chosen)
      .then((check) => current && setResult({ chosen, check }))
      .catch((e) => current && setMessage(errorMessage(e, "The check didn't work. Please try again.")));
    return () => {
      current = false;
    };
  }, [chosen]);

  const change = (list: ChosenMedicine[]) => {
    setMessage("");
    setChosen(list);
  };

  /** Everything in the cabinet and in the active reminders */
  const addMine = useCallback(async () => {
    setMessage("");
    try {
      const [cabinet, reminders] = await Promise.all([listCabinet(), listReminders()]);
      const mine: ChosenMedicine[] = [
        ...cabinet.map(({ medicine_id, name }) => ({ medicine_id: medicine_id ?? undefined, name })),
        ...reminders.filter((r) => r.is_active).map((r) => ({ name: r.medicine_name })),
      ];
      // A reminder has only a name, so one that is in the cabinet too is the same medicine
      const single = mine.filter((m, i) => mine.findIndex((o) => o.name.toLowerCase() === m.name.toLowerCase()) === i);
      setChosen((old) => add(old, single.filter((m) => m.medicine_id || !old.some((o) => o.name.toLowerCase() === m.name.toLowerCase()))));
      if (single.length === 0) setMessage("You have no medicines in your cabinet or reminders yet.");
      else if (single.length > MOST) setMessage(`Only ${MOST} medicines can be checked at once.`);
    } catch (e) {
      setMessage(errorMessage(e, "Your medicines couldn't be loaded."));
    }
  }, []);

  useEffect(() => {
    if (!startWithMine) return;
    const timer = setTimeout(addMine, 0);
    return () => clearTimeout(timer);
  }, [startWithMine, addMine]);

  const check = result?.chosen === chosen ? result.check : null; // never show a result for another list

  return (
    <div className="space-y-6">
      <Card>
        <CardContent className="space-y-4 p-5 sm:p-6">
          <MedicinePicker label="Add each medicine you take" onChoose={(m) => change(add(chosen, [m]))} />
          <Button type="button" variant="outline" onClick={addMine}>
            <Archive className="mr-2 h-4 w-4 text-brand" /> Add my medicines
          </Button>
          {chosen.length > 0 && (
            <ul className="flex flex-wrap gap-2" aria-label="Medicines to check">
              {chosen.map((medicine) => (
                <li key={keyOf(medicine)} className="flex items-center gap-1 rounded-full bg-brand-dark py-1 pl-4 pr-1 text-sm font-bold text-white animate-slide-up">
                  {medicine.name}
                  <button
                    type="button"
                    aria-label={`Remove ${medicine.name}`}
                    onClick={() => change(chosen.filter((m) => m !== medicine))}
                    className="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-mint hover:bg-white/15"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {message && (
        <p role="alert" className="text-sm font-medium text-danger">
          {message}
        </p>
      )}

      {chosen.length > 0 && (
        <div aria-live="polite" className="space-y-4">
          {check ? (
            <Result check={check} />
          ) : (
            !message && (
              <p className="flex items-center gap-2 text-sm text-text-secondary">
                <Loader2 className="w-4 h-4 animate-spin" /> Checking
              </p>
            )
          )}
        </div>
      )}

      <div className="space-y-2 text-sm text-text-secondary">
        <p>Food, alcohol and your illnesses are not checked.</p>
        <details>
          <summary className="cursor-pointer font-bold">Where this comes from</summary>
          <p className="mt-1">
            Clashes:{" "}
            <a href="https://ddinter2.scbdd.com" target="_blank" rel="noopener noreferrer" className="underline">
              DDInter 2.0
            </a>{" "}
            (CC BY-NC-SA 4.0), through the{" "}
            <a href="https://github.com/pbiondich/openmrs-ddi-knowledge-base" target="_blank" rel="noopener noreferrer" className="underline">
              OpenMRS DDI knowledge base
            </a>
            . Allergies: <Link href="/health-profile" className="underline">your health profile</Link>.
          </p>
        </details>
      </div>
    </div>
  );
}

function Result({ check }: { check: SafetyCheck }) {
  const unknown = check.medicines.filter((m) => m.ingredients.length === 0);
  const notCovered = [...new Set(check.medicines.flatMap((m) => m.not_covered))];
  const clashes = check.clashes.filter((c) => c.severity !== "Unknown");
  const unrated = check.clashes.filter((c) => c.severity === "Unknown");
  const sameNames = check.medicines.filter((m) => m.same_name.length > 0);
  const nothing = clashes.length === 0 && check.same_ingredient.length === 0;
  const { recorded, warnings: allergic, not_checked: allergiesNotChecked } = check.allergies;

  return (
    <>
      {allergic.map((w) => (
        <Card key={`${w.allergy}${w.medicine}${w.ingredient}`} className={w.how === "related" ? "border-[#f7d3b8] bg-[#fef6f0]" : "border-danger/30 bg-danger-light"}>
          <CardContent className="p-5 sm:p-6">
            <p className="font-bold text-text-primary">
              {w.how === "related" ? "Possible allergy" : "Allergy"}: {w.medicine}
            </p>
            <p className="mt-2 text-sm leading-relaxed text-text-primary">
              Your health profile lists an allergy to {w.allergy}.{" "}
              {w.how === "same" && `This medicine has ${w.ingredient}. Don't take it before you ask your doctor.`}
              {w.how === "family" &&
                `${w.ingredient} is in the same family: ${w.family}. Don't take it before you ask your doctor.`}
              {w.how === "related" && `Some people with it also react to ${w.ingredient}. Tell your doctor or pharmacist first.`}
            </p>
          </CardContent>
        </Card>
      ))}

      {sameNames.map((m) => (
        <SameNameNotice key={m.name} name={m.name} others={m.same_name} className="rounded-3xl p-5" />
      ))}

      {check.same_ingredient.map((same) => (
        <Card key={same.names.join()} className="border-danger/30 bg-danger-light">
          <CardContent className="p-5 sm:p-6">
            <p className="font-bold text-text-primary">Same ingredient twice: {same.names.join(" and ")}</p>
            <p className="mt-2 text-sm leading-relaxed text-text-primary">
              It is in {same.medicines.join(", ")}. Taking them together adds the doses up and can become an overdose. Ask your
              doctor or pharmacist before taking both.
            </p>
          </CardContent>
        </Card>
      ))}

      {clashes.map((clash) => (
        <ClashCard key={clash.ingredients.join()} clash={clash} />
      ))}

      {check.medicines.length === 1 ? (
        <p className="text-sm text-text-secondary">Add another medicine to compare it with.</p>
      ) : (
        nothing && (
          <p className="text-sm font-bold text-text-primary">
            {unrated.length > 0 ? "The clash list has no serious, moderate or minor warning." : "No warning found in the clash list."} That doesn&apos;t prove they are safe together, so ask a pharmacist if you aren&apos;t sure.
          </p>
        )
      )}

      {!nothing && (
        <p className="text-sm text-text-primary">
          <span className="font-bold">Don&apos;t stop a prescribed medicine on your own.</span> Show this to your doctor or
          pharmacist. They may have chosen the two on purpose.
        </p>
      )}

      {unrated.length > 0 && (
        <details className="text-sm text-text-secondary">
          <summary className="cursor-pointer font-bold">
            {unrated.length === 1 ? "1 pair" : `${unrated.length} pairs`} listed without a seriousness
          </summary>
          <ul className="mt-2 list-disc pl-5">
            {unrated.map((c) => (
              <li key={c.ingredients.join()}>{c.ingredients.join(" with ")}</li>
            ))}
          </ul>
        </details>
      )}

      {(unknown.length > 0 || notCovered.length > 0 || allergiesNotChecked.length > 0 || !recorded) && (
        <div className="space-y-2 rounded-3xl bg-surface-muted p-5 text-sm leading-relaxed text-text-primary">
          <p className="font-bold">Not checked</p>
          {unknown.length > 0 && (
            <p>
              Ayuva doesn&apos;t know what is in {unknown.map((m) => m.name).join(", ")}. Add the ingredients printed on the strip
              instead.
            </p>
          )}
          {notCovered.length > 0 && <p>The clash list doesn&apos;t have {notCovered.join(", ")}, so ask a pharmacist about them.</p>}
          {allergiesNotChecked.length > 0 && (
            <p>
              Ayuva doesn&apos;t know a medicine or medicine family called {allergiesNotChecked.join(", ")}, from your allergies. If it
              is a medicine, check the spelling in <Link href="/health-profile" className="underline">your health profile</Link>.
            </p>
          )}
          {!recorded && (
            <p>
              Allergies. Add yours to <Link href="/health-profile" className="underline">your health profile</Link>, and Ayuva will
              warn you about them here.
            </p>
          )}
        </div>
      )}
    </>
  );
}

function ClashCard({ clash }: { clash: Clash }) {
  const severity = SEVERITY[clash.severity];
  return (
    <Card className={severity.card}>
      <CardContent className="p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-2">
          <span className={cn("rounded-full px-3 py-1 text-xs font-bold", severity.style)}>{severity.name}</span>
          <p className="font-bold text-text-primary">{clash.ingredients.join(" with ")}</p>
        </div>
        <p className="mt-2 text-sm leading-relaxed text-text-primary">
          {clash.medicines.map((pair) => pair.join(" and ")).join("; ")}
          {clash.outside_only && ". One of them isn't swallowed, and the list is about the swallowed form."}
        </p>
        {clash.reason && (
          <details className="mt-2 text-sm text-text-secondary">
            <summary className="cursor-pointer font-bold">Why, in medical words</summary>
            <p className="mt-1">{clash.reason}</p>
          </details>
        )}
      </CardContent>
    </Card>
  );
}
