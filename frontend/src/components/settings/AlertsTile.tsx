"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Bell, BellOff } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useDoses } from "@/lib/doses-context";
import { cn, formatTime } from "@/lib/utils";
import { amountText } from "@/types/reminder";
import DoseRing from "@/components/reminders/DoseRing";
import { Tile } from "@/components/ui/tile";
import { askForAlerts, useNotificationPermission, type AlertPermission } from "./use-notification-permission";
import styles from "@/components/ui/motion.module.css";

const STATUS: Record<AlertPermission, { label: string; colour: string }> = {
  granted: { label: "On", colour: "bg-brand-light text-brand" },
  default: { label: "Off", colour: "bg-surface-muted text-text-secondary" },
  denied: { label: "Blocked", colour: "bg-danger-light text-danger" },
  unsupported: { label: "Not available", colour: "bg-surface-muted text-text-secondary" },
};

/** Turns on dose alerts, and shows today's doses and what the next alert will look like. */
export default function AlertsTile({ id, order }: { id: string; order: number }) {
  const permission = useNotificationPermission();
  const { doses, isLoading, error } = useDoses();
  const [tested, setTested] = useState<"shown" | "failed" | null>(null);

  const taken = doses.filter((dose) => dose.status === "taken").length;
  const next = doses.find((dose) => !dose.status);
  const on = permission === "granted";

  const test = () => {
    try {
      new Notification("Ayuva test alert", { body: "Your dose alerts will look like this." });
      setTested("shown");
    } catch {
      // Chrome on Android can't show these from a page
      setTested("failed");
    }
  };

  return (
    <Tile
      id={id}
      title="Dose alerts"
      icon={Bell}
      iconClassName={styles.bell}
      tone="orange"
      order={order}
      action={
        permission && (
          <span className={cn("rounded-full px-3 py-1 text-xs font-bold", STATUS[permission].colour)}>
            {STATUS[permission].label}
          </span>
        )
      }
    >
      <div className="flex items-center gap-5">
        <DoseRing taken={taken} total={doses.length} />
        <div className="min-w-0">
          <p className="text-sm font-bold text-text-primary">
            {isLoading
              ? "Loading today's doses"
              : error
                ? "Today's doses couldn't be loaded"
                : doses.length
                  ? `${taken} of ${doses.length} taken today`
                  : "No doses today"}
          </p>
          <Link href="/reminders" className="mt-1 inline-block text-sm font-semibold text-brand hover:underline">
            {doses.length ? "See today's doses" : "Open reminders"}
          </Link>
        </div>
      </div>

      {next && (
        <div
          className={cn(
            "mt-5 flex items-start gap-3 rounded-2xl border border-border bg-background p-3.5 transition-opacity duration-300",
            !on && "opacity-60"
          )}
        >
          <span
            className={cn(
              "flex h-9 w-9 shrink-0 items-center justify-center rounded-xl",
              on ? "bg-brand text-white" : "bg-border text-text-secondary"
            )}
          >
            {on ? <Bell className={cn("h-4 w-4", styles.bell, styles.ringing)} /> : <BellOff className="h-4 w-4" />}
          </span>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-text-primary">Time for {next.medicine_name}</p>
            <p className="text-xs text-text-secondary">
              {amountText(next)} at {formatTime(next.time)}
            </p>
          </div>
        </div>
      )}

      <div className="mt-5 space-y-3">
        {permission === "default" && <Button onClick={askForAlerts}>Turn on alerts</Button>}
        {on && (
          <Button variant="outline" onClick={test}>
            Send a test alert
          </Button>
        )}
        {tested && (
          <p role="status" className="text-xs font-medium text-text-primary">
            {tested === "shown"
              ? "Sent. If you didn't see it, check that notifications are on for your browser and that Do Not Disturb is off."
              : "This browser can't show alerts from a page. Due doses still show inside Ayuva."}
          </p>
        )}
        <p className="text-xs leading-relaxed text-text-secondary">
          {permission === "denied" && "Allow notifications for this site in your browser settings to turn them on. "}
          {permission === "unsupported" && "This browser can't show alerts. "}
          Alerts only work while Ayuva is open in a tab, so keep a phone alarm for medicines you must not miss.
        </p>
      </div>
    </Tile>
  );
}
