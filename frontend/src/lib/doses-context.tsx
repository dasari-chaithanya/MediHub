"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { listDoses, recordDose } from "@/lib/api";
import { errorMessage, formatTime, localDate } from "@/lib/utils";
import { Dose, DoseStatus, amountText } from "@/types/reminder";

const ALERTED_KEY = "ayuva_alerted_doses";

interface DosesContextValue {
  /** Today's doses, in time order. */
  doses: Dose[];
  /** Doses whose time has come and that nobody has marked yet. */
  due: Dose[];
  isLoading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  record: (dose: Dose, status: DoseStatus) => Promise<void>;
}

const DosesContext = createContext<DosesContextValue | null>(null);

const doseKey = (dose: Dose) => `${dose.reminder_id}|${dose.date}|${dose.time}`;

const clock = () => {
  const now = new Date();
  return { day: localDate(now), time: `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}` };
};

/** Shows a browser notification once for each due dose, if the user allowed notifications. */
function notify(due: Dose[]) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  let alerted: string[] = [];
  try {
    alerted = JSON.parse(localStorage.getItem(ALERTED_KEY) || "[]");
  } catch {}
  const fresh = due.filter((dose) => !alerted.includes(doseKey(dose)));
  if (!fresh.length) return;
  localStorage.setItem(ALERTED_KEY, JSON.stringify([...alerted, ...fresh.map(doseKey)].slice(-200)));
  for (const dose of fresh) {
    try {
      new Notification(`Time for ${dose.medicine_name}`, {
        body: `${amountText(dose)} at ${formatTime(dose.time)}`,
        tag: doseKey(dose),
      });
    } catch {
      // Chrome on Android can't show these from a page; the banner in the app still shows
    }
  }
}

export function DosesProvider({ children }: { children: ReactNode }) {
  const [doses, setDoses] = useState<Dose[]>([]);
  const [now, setNow] = useState(clock);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setDoses(await listDoses(localDate()));
      setError(null);
    } catch (err) {
      setError(errorMessage(err, "Could not load your reminders."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Load now, when the day changes, every 5 minutes, and when the user comes back to the tab
  useEffect(() => {
    const first = setTimeout(refresh, 0);
    const timer = setInterval(refresh, 5 * 60 * 1000);
    const onVisible = () => {
      if (document.visibilityState === "visible") {
        setNow(clock());
        refresh();
      }
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      clearTimeout(first);
      clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [refresh, now.day]);

  useEffect(() => {
    const timer = setInterval(() => {
      setNow((old) => {
        const next = clock();
        return next.time === old.time && next.day === old.day ? old : next;
      });
    }, 10 * 1000);
    return () => clearInterval(timer);
  }, []);

  const due = useMemo(
    () => doses.filter((dose) => dose.date === now.day && dose.time <= now.time && !dose.status),
    [doses, now]
  );

  useEffect(() => notify(due), [due]);

  const record = useCallback(
    async (dose: Dose, status: DoseStatus) => {
      await recordDose(dose, status);
      setDoses((all) => all.map((d) => (doseKey(d) === doseKey(dose) ? { ...d, status } : d)));
    },
    []
  );

  return (
    <DosesContext.Provider value={{ doses, due, isLoading, error, refresh, record }}>{children}</DosesContext.Provider>
  );
}

export function useDoses(): DosesContextValue {
  const context = useContext(DosesContext);
  if (!context) throw new Error("useDoses must be used inside DosesProvider");
  return context;
}
