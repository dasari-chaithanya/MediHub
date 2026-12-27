"use client";

import { useEffect, useState } from "react";
import { fetchHealthProfile, listAssistantMessages, listHealthDocuments, listReminders } from "@/lib/api";
import type { SavedHealthProfile } from "@/types/health-profile";
import type { HealthDocument } from "@/types/medicine";
import type { Reminder } from "@/types/reminder";
import { useNotificationPermission } from "./use-notification-permission";

/** undefined while loading, "failed" when it couldn't be read */
export type Loaded<T> = T | undefined | "failed";

export interface StoredData {
  profile: Loaded<SavedHealthProfile | null>;
  documents: Loaded<HealthDocument[]>;
  /** How many */
  questions: Loaded<number>;
  activeReminders: Loaded<Reminder[]>;
}

export interface SetupStep {
  key: "basics" | "allergies" | "contact" | "reminder" | "alerts";
  label: string;
  /** Why it is worth doing, shown while it isn't done */
  reason: string;
  href: string;
  status: "loading" | "done" | "todo" | "unknown";
}

const settled = <T, U>(result: PromiseSettledResult<T>, pick: (value: T) => U): U | "failed" =>
  result.status === "fulfilled" ? pick(result.value) : "failed";

/** Reads what the person has stored, and works out which setup steps are done. */
export function useSetup(): { data: StoredData; steps: SetupStep[] } {
  const permission = useNotificationPermission();
  const [data, setData] = useState<StoredData>({
    profile: undefined,
    documents: undefined,
    questions: undefined,
    activeReminders: undefined,
  });

  useEffect(() => {
    Promise.allSettled([fetchHealthProfile(), listHealthDocuments(), listAssistantMessages(), listReminders()]).then(
      ([profile, documents, chat, reminders]) =>
        setData({
          profile: settled(profile, (reply) => reply.profile),
          documents: settled(documents, (reply) => reply.documents),
          questions: settled(chat, (reply) => reply.messages.length),
          activeReminders: settled(reminders, (all) => all.filter((r) => r.is_active)),
        })
    );
  }, []);

  const status = <T,>(value: Loaded<T>, isDone: (value: T) => boolean): SetupStep["status"] => {
    if (value === undefined) return "loading";
    if (value === "failed") return "unknown";
    return isDone(value as T) ? "done" : "todo";
  };

  const steps: SetupStep[] = [
    {
      key: "basics",
      label: "Blood group and age",
      reason: "Used on your emergency card and in dose checks",
      href: "/health-profile",
      status: status(data.profile, (p) => !!p?.blood_group && !!p.date_of_birth),
    },
    {
      key: "allergies",
      label: "Allergies",
      reason: "So Medicine Safety can warn you",
      href: "/health-profile",
      status: status(data.profile, (p) => !!p && (p.no_known_allergies || p.allergies.length > 0)),
    },
    {
      key: "contact",
      label: "Emergency contact",
      reason: "Someone to call, on your emergency card",
      href: "/health-profile",
      status: status(data.profile, (p) => !!p?.contacts.length),
    },
    {
      key: "reminder",
      label: "Medicine reminder",
      reason: "So you don't miss a dose",
      href: data.activeReminders?.length ? "/reminders" : "/reminders/create",
      status: status(data.activeReminders, (active) => active.length > 0),
    },
    {
      key: "alerts",
      label: "Dose alerts",
      reason: "A pop-up when a dose is due",
      href: "#dose-alerts",
      status: permission === null ? "loading" : permission === "granted" ? "done" : "todo",
    },
  ];

  return { data, steps };
}
