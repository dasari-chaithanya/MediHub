"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Loader2, Plus, Trash2, X } from "lucide-react";
import MedicinePicker from "@/components/medicine-safety/MedicinePicker";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input, selectStyle } from "@/components/ui/input";
import { TickBox } from "@/components/ui/tick-box";
import { canITakeIt, deleteLoggedDose, fetchHealthProfile, listLoggedDoses, logDose } from "@/lib/api";
import { cn, errorMessage, localDate } from "@/lib/utils";
import type { ChosenMedicine, DoseAnswer, DoseDecision, LoggedDose } from "@/types/medicine-safety";

const AMOUNTS: { value: number; name: string }[] = [
  { value: 0.5, name: "Half" },
  { value: 1, name: "1" },
  { value: 1.5, name: "1 and a half" },
  { value: 2, name: "2" },
  { value: 3, name: "3" },
  { value: 4, name: "4" },
];

const RISKS = [
  "Under 18, or weighs less than 50 kg",
  "Pregnant or breastfeeding",
  "Liver, kidney or heart disease",
  "Stomach ulcer or bleeding, now or before",
  "Asthma, or an allergy to a painkiller",
  "Taking a blood thinner",
  "Drinks alcohol often, or has hardly eaten for days",
  "Might have dengue",
];

const ANSWERS: Record<DoseAnswer, { title: string; style: string }> = {
  allergy: { title: "No, your profile lists an allergy to this", style: "bg-danger-light border-danger/30" },
  too_much: { title: "No, that is too much at once", style: "bg-danger-light border-danger/30" },
  daily_limit: { title: "No, that goes over the daily limit", style: "bg-danger-light border-danger/30" },
  too_early: { title: "Not yet, it's too early", style: "bg-danger-light border-danger/30" },
  ask: { title: "Ask a doctor or pharmacist first", style: "bg-[#fef1e8] border-warning/30" },
  not_enough: { title: "Ayuva can't tell", style: "bg-[#fef1e8] border-warning/30" },
  label_allows: { title: "The label's limits for adults allow this dose now", style: "bg-brand-light border-brand/30" },
};

const labelStyle = "block text-xs font-semibold text-text-secondary mb-1.5";

/** "today at 2:05 pm" */
function when(text: string): string {
  const date = new Date(text);
  const time = date.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
  const days = Math.round((Date.parse(localDate(date)) - Date.parse(localDate())) / 86_400_000);
  const day = { "-1": "yesterday", 0: "today", 1: "tomorrow" }[days] ?? date.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
  return `${day} at ${time}`;
}

const localDateTime = (date: Date) =>
  `${localDate(date)}T${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;

export default function CanITakeIt() {
  const [medicine, setMedicine] = useState<ChosenMedicine | null>(null);
  const [amount, setAmount] = useState(1);
  const [doses, setDoses] = useState<LoggedDose[] | null>(null);
  const [adding, setAdding] = useState(false);
  const [logIsComplete, setLogIsComplete] = useState(false);
  const [risk, setRisk] = useState<boolean | null>(null);
  const [profileRisks, setProfileRisks] = useState<string[]>([]);
  const [decision, setDecision] = useState<DoseDecision | null>(null);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");

  const loadDoses = useCallback(
    () =>
      listLoggedDoses()
        .then(setDoses)
        .catch((e) => setError(errorMessage(e, "Your doses couldn't be loaded."))),
    []
  );

  useEffect(() => {
    loadDoses();
    // Only a reminder on the page: the server checks the profile again before it answers
    fetchHealthProfile()
      .then((reply) => {
        setProfileRisks(reply.dose_risks);
        if (reply.dose_risks.length > 0) setRisk(true);
      })
      .catch(() => {});
  }, [loadDoses]);

  // Any change makes the last answer out of date
  const change = (update: () => void) => {
    setDecision(null);
    setError("");
    update();
  };

  const ask = async () => {
    if (!medicine || risk === null) return;
    setAsking(true);
    setError("");
    try {
      setDecision(await canITakeIt(medicine, amount, risk, logIsComplete));
    } catch (e) {
      setError(errorMessage(e, "The check didn't work. Please try again."));
    } finally {
      setAsking(false);
    }
  };

  const remove = async (id: string) => {
    try {
      await deleteLoggedDose(id);
      change(() => {});
      await loadDoses();
    } catch (e) {
      setError(errorMessage(e, "The dose couldn't be removed."));
    }
  };

  const tookIt = async () => {
    if (!medicine) return;
    try {
      await logDose(medicine, amount, new Date());
      change(() => {
        setMedicine(null);
        setLogIsComplete(false);
      });
      await loadDoses();
    } catch (e) {
      setError(errorMessage(e, "The dose couldn't be saved."));
    }
  };

  return (
    <div className="space-y-6">
      <p className="text-sm text-text-secondary">
        For adults, and only for paracetamol and ibuprofen tablets. For any other medicine, Ayuva tells you to ask.
      </p>

      <Card>
        <CardContent className="space-y-4 p-5 sm:p-6">
          <StepTitle number={1}>What did you take in the last 24 hours?</StepTitle>
          {doses?.length === 0 && <p className="text-sm text-text-secondary">Nothing written down yet.</p>}
          {doses && doses.length > 0 && (
            <ul className="divide-y divide-border">
              {doses.map((dose) => (
                <li key={dose.dose_id ?? `${dose.medicine_name}${dose.taken_at}`} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <span>
                    <span className="font-bold text-text-primary">{dose.medicine_name}</span>{" "}
                    <span className="text-text-secondary">
                      {dose.amount} {dose.unit}, {when(dose.taken_at)}
                    </span>
                  </span>
                  {dose.dose_id ? (
                    <button
                      type="button"
                      aria-label={`Remove ${dose.medicine_name}, ${when(dose.taken_at)}`}
                      onClick={() => remove(dose.dose_id!)}
                      className="flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-full text-text-secondary hover:bg-danger-light hover:text-danger"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  ) : (
                    <span className="text-xs text-text-muted">from Reminders</span>
                  )}
                </li>
              ))}
            </ul>
          )}
          {adding ? (
            <AddDose
              onClose={() => setAdding(false)}
              onAdded={() => {
                change(() => setAdding(false));
                loadDoses();
              }}
            />
          ) : (
            <Button type="button" variant="outline" onClick={() => setAdding(true)}>
              <Plus className="mr-2 h-4 w-4 text-brand" /> Add a dose
            </Button>
          )}
          <TickBox
            label="This is everything I took, including cold, fever and pain medicines"
            checked={logIsComplete}
            onChange={(e) => change(() => setLogIsComplete(e.target.checked))}
          />
        </CardContent>
      </Card>

      <Card>
        <CardContent className="space-y-4 p-5 sm:p-6">
          <StepTitle number={2}>What do you want to take now?</StepTitle>
          {medicine ? (
            <div className="flex flex-wrap items-end gap-3">
              <p className="flex h-11 items-center gap-1 rounded-full bg-brand-dark pl-4 pr-1.5 text-sm font-bold text-white">
                {medicine.name}
                <button
                  type="button"
                  aria-label={`Change ${medicine.name}`}
                  onClick={() => change(() => setMedicine(null))}
                  className="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-mint hover:bg-white/15"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </p>
              <AmountSelect id="amount-now" value={amount} onChange={(value) => change(() => setAmount(value))} />
            </div>
          ) : (
            <MedicinePicker label="Medicine" onChoose={(m) => change(() => setMedicine(m))} />
          )}
        </CardContent>
      </Card>

      <Card>
        <CardContent className="space-y-4 p-5 sm:p-6">
          <StepTitle number={3}>Is any of this true for you?</StepTitle>
          <ul className="list-disc pl-5 text-sm leading-relaxed text-text-primary marker:text-brand grid sm:grid-cols-2 gap-x-6 gap-y-1">
            {RISKS.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          {profileRisks.length > 0 && (
            <p className="text-sm text-text-primary">
              <span className="font-bold">Your health profile says:</span> {profileRisks.join(", ")}. So Ayuva will tell you to ask
              first. <Link href="/health-profile" className="underline">Change your profile</Link>
            </p>
          )}
          <div className="grid gap-3 sm:grid-cols-2" role="radiogroup" aria-label="Is any of this true for you?">
            {[
              { value: true, name: "Yes, or not sure" },
              { value: false, name: "No, none" },
            ].map((option) => (
              <TickBox
                key={option.name}
                type="radio"
                name="risk"
                label={option.name}
                className="font-bold"
                checked={risk === option.value}
                onChange={() => change(() => setRisk(option.value))}
              />
            ))}
          </div>
        </CardContent>
      </Card>

      <Button type="button" size="lg" className="w-full sm:w-auto" onClick={ask} disabled={!medicine || risk === null || asking}>
        {asking && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
        Can I take it now?
      </Button>

      {error && (
        <p role="alert" className="text-sm font-medium text-danger">
          {error}
        </p>
      )}

      <div aria-live="polite">
        {decision && (
          <div className={cn("space-y-3 rounded-3xl border p-5 text-sm leading-relaxed text-text-primary animate-slide-up sm:p-6", ANSWERS[decision.answer].style)}>
            <p className="text-xl font-extrabold leading-snug">{ANSWERS[decision.answer].title}</p>
            {decision.wait_until && <p className="font-bold">Wait until at least {when(decision.wait_until)}, then check again.</p>}
            {decision.problems.length > 0 && (
              <ul className="list-disc pl-5 space-y-1">
                {decision.problems.map((problem) => (
                  <li key={problem.text}>{problem.text}</li>
                ))}
              </ul>
            )}
            {decision.answer === "label_allows" && (
              <>
                <p>
                  Take it only if you need it, and follow your own strip and doctor if they say less. See a doctor if the fever or
                  pain lasts more than 3 days.
                </p>
                <Button type="button" onClick={tookIt}>
                  I took it, write it down
                </Button>
              </>
            )}
          </div>
        )}
      </div>

      <div className="space-y-4">
        <p className="rounded-3xl bg-danger-light p-5 text-sm leading-relaxed text-text-primary">
          <span className="font-bold text-danger">Took too much?</span> Go to a hospital now, even if you feel fine. Too much
          paracetamol can damage the liver before you feel anything.
        </p>
        <p className="text-xs leading-relaxed text-text-secondary">
          Fixed rules, not AI, from the Indian labels of Calpol, Crocin Advance and Combiflam. Paracetamol: at least 4 hours apart, at
          most 1,000 mg at once and 4,000 mg in 24 hours. Ibuprofen: at least 6 hours apart, at most 400 mg at once and 1,200 mg in 24
          hours. No doctor or pharmacist has reviewed this page yet.
        </p>
      </div>
    </div>
  );
}

function StepTitle({ number, children }: { number: number; children: React.ReactNode }) {
  return (
    <h2 className="flex items-center gap-3 text-base font-bold text-text-primary">
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-light text-sm font-extrabold text-brand">{number}</span>
      {children}
    </h2>
  );
}

function AmountSelect({ id, value, onChange }: { id: string; value: number; onChange: (value: number) => void }) {
  return (
    <div className="w-40">
      <label htmlFor={id} className={labelStyle}>
        Tablets or capsules
      </label>
      <select id={id} className={selectStyle} value={value} onChange={(e) => onChange(Number(e.target.value))}>
        {AMOUNTS.map((a) => (
          <option key={a.value} value={a.value}>
            {a.name}
          </option>
        ))}
      </select>
    </div>
  );
}

function AddDose({ onAdded, onClose }: { onAdded: () => void; onClose: () => void }) {
  const [medicine, setMedicine] = useState<ChosenMedicine | null>(null);
  const [amount, setAmount] = useState(1);
  const [time, setTime] = useState(() => localDateTime(new Date()));
  const [error, setError] = useState("");

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!medicine) return;
    try {
      await logDose(medicine, amount, new Date(time));
      onAdded();
    } catch (e) {
      setError(errorMessage(e, "The dose couldn't be saved."));
    }
  };

  return (
    <form onSubmit={save} className="space-y-4 rounded-2xl bg-surface-muted p-4 animate-slide-up">
      {medicine ? (
        <>
          <p className="font-bold text-text-primary text-sm">{medicine.name}</p>
          <div className="flex flex-wrap gap-3">
            <AmountSelect id="amount-taken" value={amount} onChange={setAmount} />
            <div>
              <label htmlFor="taken-at" className={labelStyle}>
                When
              </label>
              <Input id="taken-at" type="datetime-local" value={time} onChange={(e) => setTime(e.target.value)} required />
            </div>
          </div>
        </>
      ) : (
        <MedicinePicker label="Medicine you took" onChoose={setMedicine} />
      )}
      {error && (
        <p role="alert" className="text-sm font-medium text-danger">
          {error}
        </p>
      )}
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={!medicine}>
          Save dose
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
