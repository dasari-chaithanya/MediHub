"use client";

import React, { useEffect, useState } from "react";
import { Droplet, FlaskConical, Hospital, Leaf, Loader2, LocateFixed, Phone, Pill, Search, Smile, Stethoscope, type LucideIcon } from "lucide-react";
import { PinsArt } from "@/components/art/page-art";
import PlaceRow from "@/components/care/PlaceRow";
import { Chip } from "@/components/ui/chip";
import { heroButton, heroButtonQuiet, heroInput, PageHero } from "@/components/ui/page-hero";
import { TickBox } from "@/components/ui/tick-box";
import { Card, CardContent } from "@/components/ui/card";
import { findCareAreas, findNearbyCare } from "@/lib/api";
import { currentPosition } from "@/lib/location";
import { TONES, type Tone } from "@/components/ui/tile";
import { cn, errorMessage } from "@/lib/utils";
import type { CareArea, CareKind, NearbyCare } from "@/types/care";
import styles from "@/components/ui/motion.module.css";

const KINDS: { kind: CareKind; name: string; icon: LucideIcon; tone: Tone }[] = [
  { kind: "hospital", name: "Hospitals", icon: Hospital, tone: "blue" },
  { kind: "clinic", name: "Clinics", icon: Stethoscope, tone: "green" },
  { kind: "pharmacy", name: "Pharmacies", icon: Pill, tone: "orange" },
  { kind: "lab", name: "Labs", icon: FlaskConical, tone: "violet" },
  { kind: "blood_bank", name: "Blood banks", icon: Droplet, tone: "red" },
  { kind: "dentist", name: "Dentists", icon: Smile, tone: "orange" },
  { kind: "ayush", name: "Ayurveda and homeopathy", icon: Leaf, tone: "green" },
];

export default function FindCarePage() {
  const [text, setText] = useState("");
  const [choices, setChoices] = useState<CareArea[]>([]);
  const [area, setArea] = useState<CareArea | null>(null);
  const [kind, setKind] = useState<CareKind>("hospital");
  const [government, setGovernment] = useState(false);
  const [result, setResult] = useState<NearbyCare | null>(null);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState("");

  const governmentOnly = government && kind === "hospital";

  useEffect(() => {
    if (!area) return;
    let current = true; // an older, slower reply must not replace a newer one
    findNearbyCare(area, kind, governmentOnly)
      .then((found) => current && setResult(found))
      .catch((e) => current && setError(errorMessage(e, "Something went wrong. Please try again.")));
    return () => {
      current = false;
    };
  }, [area, kind, governmentOnly]);

  const startSearch = () => {
    setResult(null);
    setError("");
  };

  const choose = (chosen: CareArea) => {
    startSearch();
    setChoices([]);
    setArea(chosen);
  };

  const locate = async () => {
    setError("");
    setLocating(true);
    try {
      choose(await currentPosition());
      setText("");
    } catch (e) {
      setError(errorMessage(e, "Something went wrong. Please try again."));
    } finally {
      setLocating(false);
    }
  };

  const searchArea = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setChoices([]);
    try {
      const found = await findCareAreas(text);
      if (found.length === 0) setError(`No area called "${text.trim()}" was found. Try a bigger place nearby, or a PIN code.`);
      else if (found.length === 1) choose(found[0]);
      else setChoices(found);
    } catch (e) {
      setError(errorMessage(e, "Something went wrong. Please try again."));
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 pb-12">
      <PageHero
        title="Find Care"
        text="Hospitals, pharmacies and labs near you. Your location isn't saved."
        art={<PinsArt />}
      >
        <form onSubmit={searchArea} className="space-y-3">
          <input
            aria-label="Area or PIN code"
            placeholder="Area or PIN code"
            value={text}
            onChange={(e) => setText(e.target.value)}
            minLength={2}
            maxLength={100}
            required
            className={heroInput}
          />
          <div className="flex flex-wrap gap-3">
            <button type="submit" className={heroButton}>
              <Search className="h-4 w-4" /> Search
            </button>
            <button type="button" className={heroButtonQuiet} onClick={locate} disabled={locating}>
              {locating ? <Loader2 className="h-4 w-4 animate-spin" /> : <LocateFixed className="h-4 w-4" />}
              Use my location
            </button>
          </div>
        </form>
      </PageHero>

      <a href="tel:112" className="flex items-center gap-3 rounded-2xl bg-danger-light px-5 py-4 text-sm font-bold text-danger transition-colors hover:bg-danger/10">
        <Phone className="h-5 w-5 shrink-0" /> In an emergency, call 112 first
      </a>

      {choices.length > 0 && (
        <div className="rounded-3xl border border-border bg-surface p-5 animate-slide-up">
          <p className="mb-2 text-sm text-text-secondary">
            <span className="font-bold">Which one?</span> If yours isn&apos;t here, add the district, such as Kandi, Sangareddy.
          </p>
          <ul className="divide-y divide-border">
            {choices.map((choice) => (
              <li key={`${choice.lat},${choice.lon}`}>
                <button
                  type="button"
                  onClick={() => choose(choice)}
                  className="w-full cursor-pointer rounded-lg px-3 py-3 text-left text-sm transition-colors hover:bg-brand-light"
                >
                  <span className="font-bold text-text-primary">{choice.name}</span>{" "}
                  <span className="text-text-secondary">{choice.inside}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {error && (
        <p role="alert" className="text-sm font-medium text-danger">
          {error}
        </p>
      )}

      {!area && choices.length === 0 && (
        <section>
          <h2 className="mb-3 text-xl font-extrabold tracking-tight text-text-primary">Near me</h2>
          <ul className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-4">
            {KINDS.map((option, i) => (
              <li key={option.kind} className={styles.rise} style={{ "--order": i / 2 } as React.CSSProperties}>
                <button
                  type="button"
                  disabled={locating}
                  onClick={() => {
                    setKind(option.kind);
                    locate();
                  }}
                  className={cn(styles.tile, "flex h-full w-full cursor-pointer flex-col items-start gap-4 rounded-3xl border border-border bg-surface p-4 text-left sm:p-5")}
                >
                  <span className={cn(styles.icon, "flex h-12 w-12 items-center justify-center rounded-2xl", TONES[option.tone])}><option.icon className="h-6 w-6" /></span>
                  <span className="text-base font-bold leading-snug text-text-primary">{option.name}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {area && choices.length === 0 && (
        <>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Kind of place">
            {KINDS.map((option) => (
              <Chip
                key={option.kind}
                chosen={kind === option.kind}
                onClick={() => {
                  if (option.kind === kind) return;
                  startSearch();
                  setKind(option.kind);
                }}
              >
                <option.icon className="h-4 w-4" /> {option.name}
              </Chip>
            ))}
          </div>

          {kind === "hospital" && (
            <TickBox
              className="w-fit"
              label="Government hospitals only"
              checked={government}
              onChange={(e) => {
                startSearch();
                setGovernment(e.target.checked);
              }}
            />
          )}

          <div aria-live="polite" className="space-y-3">
            {!result && !error && (
              <p className="flex items-center gap-2 text-sm text-text-secondary">
                <Loader2 className="w-4 h-4 animate-spin" /> Searching
              </p>
            )}
            {result && (
              <>
                <p className="text-base font-bold text-text-primary">
                  {result.places.length === 0
                    ? `Nothing on the list within ${result.radius_km} km of ${area.name}.`
                    : `Closest to ${area.name}${area.inside ? `, ${area.inside}` : ""}, in a straight line`}
                </p>
                {result.places.length > 0 && (
                  <Card className="overflow-hidden animate-slide-up">
                    <CardContent className="p-0 divide-y divide-border">
                      {result.places.map((place) => (
                        <PlaceRow key={place.place_id} place={place} />
                      ))}
                    </CardContent>
                  </Card>
                )}
              </>
            )}
          </div>
        </>
      )}

      <div className="space-y-2 text-sm leading-relaxed text-text-secondary">
        <p>
          Call before you go. Some places may be closed, missing or have no emergency ward.{governmentOnly && " Some government hospitals may not be recognised."}
        </p>
        <p className="text-xs">
          Places: Overture Maps Foundation{result ? ` (${result.release.split(".")[0]})` : ""}, with data from Meta, Microsoft and
          Foursquare. Copyright 2024 Foursquare Labs, Inc. All rights reserved. Areas: ©{" "}
          <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer" className="underline">
            OpenStreetMap contributors
          </a>
          , Overture Maps Foundation.
        </p>
      </div>
    </div>
  );
}
