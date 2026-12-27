"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Bell, CalendarDays, FileText, FolderHeart, MapPin, NotebookPen, Phone, Pill, QrCode, Search, ShieldAlert, ShieldCheck, Siren, Sparkles } from "lucide-react";
import { DayArt } from "@/components/art/page-art";
import LotusIcon from "@/components/art/LotusIcon";
import DoseRing from "@/components/reminders/DoseRing";
import DoseRow from "@/components/reminders/DoseRow";
import MedicineStrip from "@/components/reminders/MedicineStrip";
import { datesFrom, pocketOf, streakOf, useHistory } from "@/components/reminders/use-history";
import { useSetup, type Loaded, type SetupStep } from "@/components/settings/use-setup";

import { heroButton, heroButtonQuiet, heroInput, PageHero } from "@/components/ui/page-hero";
import { Tile, TONES, type Tone } from "@/components/ui/tile";
import MoodFace from "@/components/wellness/MoodFace";
import MoodPicker from "@/components/wellness/MoodPicker";
import WaterStepper from "@/components/wellness/WaterStepper";
import { useWeek } from "@/components/wellness/use-week";
import { useAuth } from "@/lib/auth-context";
import { useDoses } from "@/lib/doses-context";
import { cn, dayStart, formatDate, formatTime, getGreeting, localDate } from "@/lib/utils";
import type { SavedHealthProfile } from "@/types/health-profile";
import type { HealthDocument } from "@/types/medicine";
import type { Dose, DoseDay, Reminder } from "@/types/reminder";
import { MOODS, type WellnessDay } from "@/types/wellness";
import styles from "@/components/ui/motion.module.css";

const SHORTCUTS: { name: string; href: string; icon: React.ElementType; tone: Tone }[] = [
  { name: "MediDex", href: "/medidex", icon: Pill, tone: "green" },
  { name: "Medicine Safety", href: "/medicine-safety", icon: ShieldAlert, tone: "blue" },
  { name: "Wellness", href: "/wellness", icon: LotusIcon, tone: "violet" },
  { name: "Find Care", href: "/find-care", icon: MapPin, tone: "orange" },
];

export default function DashboardPage() {
  const router = useRouter();
  const { user } = useAuth();
  const { data, steps } = useSetup();
  const [query, setQuery] = useState("");
  const [hour] = useState(() => new Date().getHours());
  const { doses, due, isLoading: dosesLoading } = useDoses();
  const week = useWeek();
  const history = useHistory(28);

  const go = (page: "/assistant" | "/medidex") => {
    const text = query.trim();
    // With nothing typed, the page itself opens, so the buttons never seem dead
    router.push(text ? `${page}?q=${encodeURIComponent(text)}` : page);
  };

  return (
    <div className="mx-auto max-w-6xl space-y-5 pb-12">
      <PageHero title={`${getGreeting()}, ${user?.name}`} text={dosesLoading ? "How can Ayuva help you today?" : summary(doses, due)}
        art={<DayArt hour={hour} />}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            // Enter: a sentence is a question, and a word or two is most likely a medicine
            const isQuestion = query.includes("?") || query.trim().split(/\s+/).length > 3;
            go(isQuestion ? "/assistant" : "/medidex");
          }}
          className="space-y-3"
        >
          <input
            aria-label="Ask a health question or type a medicine name"
            placeholder="A question or a medicine name"
            value={query}
            maxLength={500}
            onChange={(e) => setQuery(e.target.value)}
            className={heroInput}
          />
          <div className="flex flex-wrap gap-3">
            <button type="button" onClick={() => go("/assistant")} className={heroButton}>
              <Sparkles className="h-4 w-4" /> Ask Ayuva
            </button>
            <button type="button" onClick={() => go("/medidex")} className={heroButtonQuiet}>
              <Search className="h-4 w-4" /> Find medicine
            </button>
          </div>
        </form>
      </PageHero>

      {/* Two columns, so a long list of doses doesn't leave a gap beside it */}
      <div className="grid items-stretch gap-5 lg:grid-cols-5">
        <div className="flex min-w-0 flex-col gap-5 lg:col-span-3">
          <DosesTile />
          <WeekTile className="flex-1" doseDays={history.days} wellnessDays={week.days} reminders={Array.isArray(data.activeReminders) ? data.activeReminders : []} loading={!(history.days || history.error) || !(week.days || week.error)} failed={!!(history.error && week.error)} />
        </div>
        <div className="flex min-w-0 flex-col gap-5 lg:col-span-2">
          <CheckInTile week={week} />
          <EmergencyTile profile={data.profile} className="flex-1" />
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-5">
        <LockerTile documents={data.documents} className="lg:col-span-3" />
        <SafetyTile steps={steps} className="lg:col-span-2" />
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-5 xl:grid-cols-4">
        {SHORTCUTS.map(({ name, href, icon: Icon, tone }, i) => (
          <div key={href} className={styles.rise} style={{ "--order": i + 6 } as React.CSSProperties}>
            <Link
              href={href}
              className={cn(styles.tile, "group flex h-full items-center gap-4 rounded-3xl border border-border bg-surface p-4 sm:p-5")}
            >
              <span className={cn(styles.icon, "flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl", TONES[tone])}>
                <Icon className="h-6 w-6" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block text-base font-bold text-text-primary">{name}</span>
              </span>
              <ArrowRight className="h-5 w-5 shrink-0 text-text-muted transition-transform group-hover:translate-x-1" />
            </Link>
          </div>
        ))}
      </div>

      <p className="px-1 text-sm leading-relaxed text-text-secondary">
        Ayuva gives general information and doesn&apos;t replace a doctor.
      </p>
    </div>
  );
}

/** What the day looks like, in one sentence. */
function summary(doses: Dose[], due: Dose[]): string {
  if (due.length === 1) return `${due[0].medicine_name} was due at ${formatTime(due[0].time)}.`;
  if (due.length > 1) return `${due.length} doses are due now.`;
  const next = doses.find((dose) => !dose.status);
  if (next) return `Your next dose is ${next.medicine_name} at ${formatTime(next.time)}.`;
  if (doses.length) return "You are done with today's doses.";
  return "How can Ayuva help you today?";
}

function DosesTile({ className }: { className?: string }) {
  const { doses, isLoading, error } = useDoses();
  const taken = doses.filter((dose) => dose.status === "taken").length;

  return (
    <Tile
      title="Today's doses"
      icon={Bell}
      iconClassName={styles.bell}
      tone="orange"
      order={1}
      className={cn("min-w-0", className)}
      action={
        <Link href="/reminders" className="text-sm font-semibold text-brand hover:underline">
          All reminders
        </Link>
      }
    >
      <div className="flex items-center gap-5">
        <DoseRing taken={taken} total={doses.length} />
        <div>
          <p className="text-lg font-bold leading-snug text-text-primary">
            {isLoading
              ? "Loading your doses"
              : (error ??
                (!doses.length ? "No doses today" : taken === doses.length ? "All taken today" : `${taken} of ${doses.length} taken`))}
          </p>
          {!isLoading && !error && !doses.length && (
            <Link href="/reminders/create" className="mt-1 inline-block text-sm font-semibold text-brand hover:underline">
              Add a reminder
            </Link>
          )}
        </div>
      </div>
      {doses.length > 0 && (
        <div className="-mx-2 mt-5 space-y-1">
          {doses.map((dose) => (
            <DoseRow key={`${dose.reminder_id}-${dose.time}`} dose={dose} />
          ))}
        </div>
      )}
    </Tile>
  );
}

/** The two quickest parts of the daily check-in. The Wellness page has the rest. */
function CheckInTile({ week, className }: { week: ReturnType<typeof useWeek>; className?: string }) {
  const today = week.days?.at(-1);
  return (
    <Tile
      title="How do you feel?"
      icon={NotebookPen}
      tone="violet"
      order={2}
      className={cn("min-w-0", className)}
      action={
        <Link href="/wellness" className="text-sm font-semibold text-brand hover:underline">
          Full check-in
        </Link>
      }
    >
      {today ? (
        <>
          <MoodPicker mood={today.mood} onChange={(mood) => week.change(today.date, { mood })} />
          <div className="mt-6">
            <WaterStepper glasses={today.water_glasses} onChange={(water_glasses) => week.change(today.date, { water_glasses })} />
          </div>
          {week.error && <p role="alert" className="mt-3 text-sm font-semibold text-danger">{week.error}</p>}
        </>
      ) : week.error ? (
        <p role="alert" className="text-sm font-semibold text-danger">{week.error}</p>
      ) : (
        <div className="h-40 animate-pulse rounded-2xl bg-surface-muted" role="status" aria-label="Loading your check-in" />
      )}
    </Tile>
  );
}

/** Doses and mood of seven days: the last ones, or the first ones for somebody who has just started. */
function WeekTile({ doseDays, wellnessDays, reminders, loading, failed, className }: {
  doseDays: DoseDay[] | null;
  wellnessDays: WellnessDay[] | null;
  reminders: Reminder[];
  loading: boolean;
  failed: boolean;
  className?: string;
}) {
  const streak = doseDays ? streakOf(doseDays) : 0;
  const today = localDate();
  const weekAgo = dayStart(today);
  weekAgo.setDate(weekAgo.getDate() - 6);
  const active = datesFrom(localDate(weekAgo), 7).find((date) => {
    const check = wellnessDays?.find((day) => day.date === date);
    return doseDays?.find((day) => day.date === date)?.doses.length || check?.mood || check?.water_glasses || check?.sleep_hours || check?.breathing_minutes;
  });
  const dates = datesFrom(active ?? today, 7);
  const hasMood = wellnessDays?.some((day) => day.mood && dates.includes(day.date));

  return (
    <Tile
      title="Your week"
      icon={CalendarDays}
      tone="green"
      order={3}
      className={cn("min-w-0", className)}
      action={
        <Link href="/reminders" className="text-sm font-semibold text-brand hover:underline">
          Dose history
        </Link>
      }
    >
      {failed ? (
        <p role="alert" className="text-sm font-semibold text-danger">Your week couldn&apos;t be loaded. Refresh to try again.</p>
      ) : loading ? (
        <div className="h-36 animate-pulse rounded-2xl bg-surface-muted" role="status" aria-label="Loading your week" />
      ) : (
        <>
          <MedicineStrip
            dates={dates}
            stateOf={(date) => pocketOf(date, doseDays ?? [], reminders)}
            below={!hasMood ? undefined : (date) => {
              const mood = wellnessDays?.find((day) => day.date === date)?.mood;
              return (
                <span className="flex h-6 items-center">
                  {mood && <MoodFace mood={mood} className="h-6 w-6 text-[#6b3fa0]" />}
                  {mood && <span className="sr-only">Mood {MOODS[mood].toLowerCase()}</span>}
                </span>
              );
            }}
          />
          {streak > 1 && <p className="mt-4 text-sm font-bold text-brand-dark">Every dose taken, {streak} days in a row.</p>}
        </>
      )}
    </Tile>
  );
}

/** What is needed first when something happens: 112, the person to call, and the card. */
function EmergencyTile({ profile, className }: { profile: Loaded<SavedHealthProfile | null>; className?: string }) {
  const saved = profile && profile !== "failed" ? profile : null;
  const contact = saved?.contacts[0];
  const row = "flex min-h-12 items-center gap-3 rounded-2xl px-4 py-2.5 text-sm font-bold transition-colors";

  return (
    <Tile
      title="In an emergency"
      icon={Siren}
      tone="red"
      order={4}
      className={cn("min-w-0", className)}
      action={
        <Link href="/emergency" className="text-sm font-semibold text-danger hover:underline">
          First aid
        </Link>
      }
    >
      <div className="space-y-2.5">
        <a href="tel:112" className={cn(row, "bg-danger text-white hover:bg-[#b91c1c]")}>
          <Phone className="h-5 w-5 shrink-0" /> Call 112
        </a>
        {contact ? (
          <a href={`tel:${contact.phone.replace(/[^+\d]/g, "")}`} className={cn(row, "min-w-0 bg-danger-light text-danger hover:bg-[#fde3e3]")}>
            <Phone className="h-5 w-5 shrink-0" />
            <span className="min-w-0 break-words">Call {contact.name}{contact.relation && ` (${contact.relation})`}</span>
          </a>
        ) : (
          profile === null || saved ? (
            <Link href="/health-profile" className={cn(row, "bg-surface-muted text-text-primary hover:bg-surface-hover")}>
              Add a person to call <ArrowRight className="ml-auto h-5 w-5 shrink-0 text-text-muted" />
            </Link>
          ) : null
        )}
        <div className="grid grid-cols-2 gap-2.5">
          {[["108", "Ambulance"], ["1800116117", "Poison helpline"]].map(([number, name]) => (
            <a key={number} href={`tel:${number}`} className={cn(row, "gap-2 bg-danger-light px-3 leading-tight text-danger hover:bg-[#fde3e3]")}>
              <Phone className="h-4 w-4 shrink-0" /> {name}
            </a>
          ))}
        </div>
        <Link href="/emergency-card" className={cn(row, "bg-surface-muted text-text-primary hover:bg-surface-hover")}>
          <QrCode className="h-5 w-5 shrink-0 text-text-secondary" /> My emergency card
          {saved?.blood_group && <span className="ml-auto rounded-full bg-surface px-3 py-1 text-xs font-extrabold text-danger">{saved.blood_group}</span>}
        </Link>
      </div>
    </Tile>
  );
}

/** The next safety step that isn't done yet. Settings lists all of them. */
function SafetyTile({ steps, className }: { steps: SetupStep[]; className?: string }) {
  const done = steps.filter((step) => step.status === "done").length;
  const isLoading = steps.some((step) => step.status === "loading");
  const next = steps.find((step) => step.status === "todo");

  return (
    <Tile
      title="Safety setup"
      icon={ShieldCheck}
      tone="green"
      order={6}
      className={cn("min-w-0", className)}
      action={
        <Link href="/settings" className="text-sm font-semibold text-brand hover:underline">
          See all
        </Link>
      }
    >
      <div className="flex gap-1.5" role="img" aria-label={isLoading ? "Checking what's set up" : `${done} of ${steps.length} steps done`}>
        {steps.map((step) => (
          <span
            key={step.key}
            className={cn("h-2.5 flex-1 rounded-full transition-colors duration-500", step.status === "done" ? "bg-brand" : "bg-mint", isLoading && "animate-pulse")}
          />
        ))}
      </div>
      {next && !isLoading ? (
        <Link
          href={next.href.startsWith("#") ? `/settings${next.href}` : next.href}
          className="group mt-4 flex items-center gap-3 rounded-2xl bg-brand-light p-4 transition-colors hover:bg-brand-muted"
        >
          <span className="flex-1">
            <span className="block text-sm font-bold text-brand-dark">Next: {next.label}</span>
            <span className="mt-0.5 block text-sm text-text-secondary">{next.reason}</span>
          </span>
          <ArrowRight className="h-5 w-5 shrink-0 text-brand transition-transform group-hover:translate-x-1" />
        </Link>
      ) : (
        <p className="mt-4 text-sm font-medium text-text-secondary">
          {isLoading ? "Checking what's set up…" : done === steps.length ? "Everything is set up." : "Some steps couldn't be checked. Refresh to try again."}
        </p>
      )}
    </Tile>
  );
}

/** The newest records, and how many there are. */
function LockerTile({ documents, className }: { documents: Loaded<HealthDocument[]>; className?: string }) {
  const newest = Array.isArray(documents) ? [...documents].sort((a, b) => b.uploaded_at.localeCompare(a.uploaded_at)).slice(0, 3) : [];

  return (
    <Tile
      title="Health Locker"
      icon={FolderHeart}
      tone="blue"
      order={6}
      className={cn("min-w-0", className)}
      action={
        <Link href="/health-locker" className="text-sm font-semibold text-brand hover:underline">
          {Array.isArray(documents) && documents.length > 3 ? `See all ${documents.length}` : "Open"}
        </Link>
      }
    >
      {newest.length > 0 ? (
        <ul className="grid gap-3 sm:grid-cols-3">
          {newest.map((record) => (
            <li key={record.document_id} className="flex items-start gap-3 rounded-2xl bg-[#f4f8fe] p-4">
              <FileText className="h-5 w-5 shrink-0 text-[#1d5fc4]" />
              <span className="min-w-0 flex-1">
                <span className="block break-words text-sm font-bold leading-snug text-text-primary">{record.title}</span>
                <span className="mt-1 block text-xs text-text-secondary">{formatDate(record.uploaded_at)}</span>
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <>
          <p className="text-lg font-bold text-text-primary">
            {documents === undefined ? "Loading your records" : documents === "failed" ? "Your records couldn't be loaded" : "No records yet"}
          </p>
          {Array.isArray(documents) && (
            <>
              <p className="mt-1 text-sm text-text-secondary">Keep prescriptions and reports in one place.</p>
              <Link href="/health-locker" className="mt-4 inline-flex min-h-11 items-center gap-2 rounded-2xl bg-[#e8f0fc] px-4 text-sm font-bold text-[#1d5fc4] transition-colors hover:bg-[#dbe7fa]">
                Add your first record <ArrowRight className="h-4 w-4" />
              </Link>
            </>
          )}
        </>
      )}
    </Tile>
  );
}
