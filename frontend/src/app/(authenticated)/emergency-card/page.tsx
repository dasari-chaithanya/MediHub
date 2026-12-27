"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Loader2, Printer } from "lucide-react";
import { Button } from "@/components/ui/button";
import { BackLink } from "@/components/ui/back-link";
import { TickBox } from "@/components/ui/tick-box";
import { fetchEmergencyCard, fetchHealthProfile, saveHealthProfile } from "@/lib/api";
import { errorMessage, formatDate } from "@/lib/utils";
import { editable } from "@/types/health-profile";
import type { CardLine, EmergencyCard, HealthProfile } from "@/types/health-profile";

const LINES: { line: CardLine; name: string; isFilled: (profile: HealthProfile) => boolean }[] = [
  { line: "born", name: "Birth year and age", isFilled: (p) => !!p.date_of_birth },
  { line: "blood group", name: "Blood group", isFilled: (p) => !!p.blood_group },
  { line: "allergies", name: "Allergies", isFilled: (p) => p.allergies.length > 0 || p.no_known_allergies },
  { line: "conditions", name: "Conditions", isFilled: (p) => p.conditions.length + p.other_conditions.length > 0 },
  { line: "medicines", name: "Medicines", isFilled: (p) => p.medicines.length > 0 },
  { line: "call", name: "People to call", isFilled: (p) => p.contacts.length > 0 },
];

export default function EmergencyCardPage() {
  const [profile, setProfile] = useState<HealthProfile | null>(null);
  const [card, setCard] = useState<EmergencyCard | null>(null);
  const [state, setState] = useState<"loading" | "empty" | "ready" | "saving">("loading");
  const [error, setError] = useState("");

  const load = useCallback(
    () =>
      Promise.all([fetchHealthProfile(), fetchEmergencyCard().catch(() => null)])
        .then(([reply, made]) => {
          if (reply.profile && !made) throw new Error("Your card couldn't be made. Please try again.");
          setProfile(reply.profile && editable(reply.profile));
          setCard(made);
          setState(reply.profile ? "ready" : "empty");
        })
        .catch((e) => setError(errorMessage(e, "Your card couldn't be loaded."))),
    []
  );

  useEffect(() => {
    load();
  }, [load]);

  const toggle = async (line: CardLine, onCard: boolean) => {
    if (!profile) return;
    const hidden = onCard ? profile.hidden_on_card.filter((other) => other !== line) : [...profile.hidden_on_card, line];
    const changed = { ...profile, hidden_on_card: hidden };
    setProfile(changed);
    setState("saving");
    setError("");
    try {
      await saveHealthProfile(changed);
      await load();
    } catch (e) {
      setProfile(profile);
      setError(errorMessage(e, "The card couldn't be changed."));
      setState("ready");
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6 pb-12 print:p-0">
      <BackLink href="/health-profile">Health Profile</BackLink>
      <div className="print:hidden">
        <h1 className="text-3xl font-extrabold text-text-primary tracking-tight">Emergency card</h1>
        <p className="text-sm text-text-secondary mt-1">
          Print it for your wallet, or keep a screenshot on your lock screen. Any phone can read the code, even offline.
        </p>
      </div>

      {error && (
        <p role="alert" className="text-sm font-medium text-danger print:hidden">
          {error}
        </p>
      )}

      {state === "loading" && !error && (
        <p className="flex items-center gap-2 text-sm text-text-secondary">
          <Loader2 className="w-4 h-4 animate-spin" /> Loading
        </p>
      )}

      {state === "empty" && (
        <p className="text-sm text-text-primary">
          The card is made from your health profile.{" "}
          <Link href="/health-profile" className="font-bold text-brand underline">
            Fill in your health profile
          </Link>
          .
        </p>
      )}

      {card && profile && (
        <>
          <section
            aria-label="Your emergency card"
            className="break-inside-avoid overflow-hidden rounded-3xl border-2 border-danger bg-surface print:max-w-2xl print:rounded-xl"
          >
            <p className="bg-danger text-white font-extrabold px-6 py-3 print:text-danger print:bg-surface print:border-b-2 print:border-danger">
              EMERGENCY CARD
            </p>
            <div className="flex flex-col gap-5 p-6 sm:flex-row print:flex-row">
              <dl className="flex-1 min-w-0 space-y-2 text-base text-text-primary print:text-sm">
                {card.lines.map((line, i) => (
                  <div key={i} className="break-words">
                    <dt className="inline font-bold">{line.label}:</dt> <dd className="inline">{line.text}</dd>
                  </div>
                ))}
                <p className="text-xs text-text-secondary pt-1">Updated on {formatDate(card.updated_at)}</p>
              </dl>
              {card.qr_svg && (
                <div
                  role="img"
                  aria-label="QR code with the details on this card"
                  className="w-52 shrink-0 mx-auto sm:mx-0 [&_svg]:w-full [&_svg]:h-auto"
                  // Made by Ayuva's own server: only the squares, none of the person's text
                  dangerouslySetInnerHTML={{ __html: card.qr_svg }}
                />
              )}
            </div>
          </section>

          <div className="space-y-6 print:hidden">
            {card.problem && (
              <p role="alert" className="text-sm font-medium text-danger">
                {card.problem}
              </p>
            )}

            <Button type="button" size="lg" onClick={() => window.print()} disabled={state === "saving"}>
              <Printer className="w-4 h-4 mr-2" /> Print the card
            </Button>

            <fieldset disabled={state === "saving"}>
              <legend className="font-bold text-text-primary mb-1">What should be on it?</legend>
              <p className="text-sm text-text-secondary mb-3">
                Anyone who finds the card can read it. After a change, print it again.
              </p>
              <div className="grid sm:grid-cols-2 gap-3">
                {LINES.map(({ line, name, isFilled }) => (
                  <TickBox
                    key={line}
                    label={isFilled(profile) ? name : `${name} (not filled in)`}
                    checked={isFilled(profile) && !profile.hidden_on_card.includes(line)}
                    disabled={!isFilled(profile)}
                    onChange={(e) => toggle(line, e.target.checked)}
                  />
                ))}
              </div>
            </fieldset>

          </div>
        </>
      )}
    </div>
  );
}
