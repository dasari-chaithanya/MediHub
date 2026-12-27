"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ChevronDown, ExternalLink, Loader2, LocateFixed, Phone, QrCode } from "lucide-react";
import PlaceRow from "@/components/care/PlaceRow";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { fetchFirstAidGuides, findNearbyCare } from "@/lib/api";
import { currentPosition } from "@/lib/location";
import { cn, errorMessage } from "@/lib/utils";
import type { NearbyCare } from "@/types/care";
import type { FirstAidGuide } from "@/types/health-profile";
import styles from "@/components/ui/motion.module.css";

const MOST_HOSPITALS = 5;

const WARNING_SIGNS = [
  "Chest pain or pressure that lasts more than a few minutes",
  "Trouble breathing",
  "Fainting, or not responding",
  "Bleeding that won't stop",
  "Weakness or numbness on one side, or a drooping face",
  "Seizure (fits)",
  "Swelling of the face or throat after food, a medicine or a sting",
  "Sudden confusion or slurred speech",
];

export default function EmergencyPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-8 pb-12">
      <section className={cn(styles.rise, "space-y-3")}>
        <a
          href="tel:112"
          className="group relative block overflow-hidden rounded-3xl bg-danger p-6 text-white transition-colors hover:bg-[#c81e1e] focus-visible:outline-danger sm:p-10"
        >
          <Phone className="absolute -bottom-10 -right-6 h-52 w-52 fill-white/10 text-transparent transition-transform duration-500 group-hover:-rotate-12 sm:h-72 sm:w-72" />
          <h1 className="relative text-lg font-bold sm:text-xl">Emergency</h1>
          <span className="relative mt-1 block text-6xl font-extrabold leading-none tracking-tight sm:text-8xl">Call 112</span>
          <span className="relative mt-4 block text-base font-medium sm:text-lg">Ambulance, police and fire, anywhere in India</span>
        </a>
        <div className="grid gap-3 sm:grid-cols-2">
          <CallLink number="108" name="Ambulance, in most states" />
          <CallLink number="1800116117" shown="1800 116 117" name="Poison advice, day and night (AIIMS)" />
        </div>
        <p className="text-sm leading-relaxed text-text-secondary">
          If nothing happens when you press one, dial the number on a phone.
        </p>
      </section>

      <Guides />
      <Hospitals />

      <Card>
        <CardContent className="p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center gap-4">
          <div className="flex-1">
            <h2 className="text-lg font-bold text-text-primary">Your emergency card</h2>
            <p className="text-sm text-text-secondary mt-1">
              What a helper needs to know about you, with a QR code.
            </p>
          </div>
          <Button asChild variant="secondary" className="shrink-0">
            <Link href="/emergency-card">
              <QrCode className="w-4 h-4 mr-2" /> Open my card
            </Link>
          </Button>
        </CardContent>
      </Card>

      <section className="rounded-3xl bg-danger-light p-5 sm:p-6">
        <h2 className="mb-3 text-xl font-extrabold tracking-tight text-text-primary">Call 112 at once for any of these</h2>
        <ul className="list-disc pl-5 grid sm:grid-cols-2 gap-x-8 gap-y-2 text-base text-text-primary marker:text-danger">
          {WARNING_SIGNS.map((sign) => (
            <li key={sign}>{sign}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function CallLink({ number, shown = number, name }: { number: string; shown?: string; name: string }) {
  return (
    <a
      href={`tel:${number}`}
      className="flex items-center gap-3 rounded-2xl bg-danger-light p-5 text-danger transition-colors hover:bg-danger/10"
    >
      <Phone className="w-5 h-5 shrink-0" />
      <span>
        <span className="block text-xl font-extrabold leading-tight">Call {shown}</span>
        <span className="block text-sm text-text-primary">{name}</span>
      </span>
    </a>
  );
}

function Guides() {
  const [guides, setGuides] = useState<FirstAidGuide[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchFirstAidGuides()
      .then(setGuides)
      .catch((e) => setError(errorMessage(e, "The first-aid guides couldn't be loaded. Call 112 for help.")));
  }, []);

  return (
    <section>
      <h2 className="text-xl font-extrabold tracking-tight text-text-primary">First aid while help is coming</h2>
      <p className="mb-4 mt-1 max-w-3xl text-sm leading-relaxed text-text-secondary">
        From medical guidelines, but not reviewed by a doctor yet. If the person on the phone says something else, follow them.
      </p>
      {error && (
        <p role="alert" className="text-sm font-medium text-danger">
          {error}
        </p>
      )}
      {!guides && !error && (
        <p className="flex items-center gap-2 text-sm text-text-secondary">
          <Loader2 className="w-4 h-4 animate-spin" /> Loading
        </p>
      )}
      <div className="grid items-start gap-3 md:grid-cols-2">
        {guides?.map((guide) => (
          // The shared name lets only one be open at a time
          <details key={guide.topic} name="first-aid" className="group rounded-3xl border border-border bg-surface transition-colors open:border-danger/40 hover:border-danger/40">
            <summary className="flex items-center justify-between gap-3 rounded-3xl px-5 py-4 text-base font-bold text-text-primary cursor-pointer list-none [&::-webkit-details-marker]:hidden">
              {guide.title}
              <ChevronDown className="w-5 h-5 shrink-0 text-text-secondary transition-transform group-open:rotate-180" />
            </summary>
            <div className="space-y-4 px-5 pb-6 animate-slide-up">
              {guide.signs && <p className="text-sm text-text-secondary">{guide.signs}</p>}
              <ol className="list-decimal pl-5 space-y-3 text-base leading-relaxed text-text-primary marker:font-bold marker:text-danger">
                {guide.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
              {guide.phone && (
                <Button asChild variant="outline" size="sm">
                  <a href={`tel:${guide.phone.number}`}>
                    <Phone className="w-3.5 h-3.5 mr-1.5" /> Call the {guide.phone.name}
                  </a>
                </Button>
              )}
              <p className="text-xs text-text-secondary">
                From:{" "}
                {guide.sources.map((source, i) => (
                  <React.Fragment key={source.title}>
                    {i > 0 && "; "}
                    {source.url ? (
                      <a href={source.url} target="_blank" rel="noopener noreferrer" className="underline">
                        {source.title}
                        <ExternalLink className="inline w-3 h-3 ml-0.5" />
                      </a>
                    ) : (
                      source.title
                    )}
                  </React.Fragment>
                ))}
              </p>
            </div>
          </details>
        ))}
      </div>
    </section>
  );
}

function Hospitals() {
  const [found, setFound] = useState<NearbyCare | null>(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");

  const search = async () => {
    setSearching(true);
    setError("");
    try {
      setFound(await findNearbyCare(await currentPosition(), "hospital", false));
    } catch (e) {
      setError(errorMessage(e, "The hospitals couldn't be loaded. Please try again."));
    } finally {
      setSearching(false);
    }
  };

  return (
    <section>
      <h2 className="text-xl font-extrabold tracking-tight text-text-primary">Nearest hospitals</h2>
      <p className="mb-4 mt-1 max-w-3xl text-sm leading-relaxed text-text-secondary">
        Call before you go, because some may be closed or have no emergency ward.
      </p>
      <div className="flex flex-wrap gap-3">
        <Button type="button" onClick={search} disabled={searching}>
          {searching ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <LocateFixed className="w-4 h-4 mr-2" />}
          Find hospitals near me
        </Button>
        <Button asChild variant="outline">
          <Link href="/find-care">Type an area instead</Link>
        </Button>
      </div>
      <div aria-live="polite" className="mt-4">
        {error && <p className="text-sm font-medium text-danger">{error}</p>}
        {found && found.places.length === 0 && (
          <p className="text-sm text-text-primary">No hospital on the list within {found.radius_km} km. Call 112.</p>
        )}
        {found && found.places.length > 0 && (
          <Card className="overflow-hidden animate-slide-up">
            <CardContent className="p-0 divide-y divide-border">
              {found.places.slice(0, MOST_HOSPITALS).map((place) => (
                <PlaceRow key={place.place_id} place={place} />
              ))}
            </CardContent>
          </Card>
        )}
      </div>
    </section>
  );
}
