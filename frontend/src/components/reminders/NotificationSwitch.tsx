"use client";

import React from "react";
import { BellRing } from "lucide-react";
import { askForAlerts, useNotificationPermission } from "@/components/settings/use-notification-permission";
import { Button } from "@/components/ui/button";

/** Asks the browser for permission to show dose alerts, and says what those alerts can't do. */
export default function NotificationSwitch() {
  const permission = useNotificationPermission();

  return (
    <div className="flex flex-col gap-4 rounded-3xl bg-[#fef1e8] p-5 sm:flex-row sm:items-center sm:p-6">
      <BellRing className="h-6 w-6 shrink-0 text-[#c2570c]" />
      <div className="flex-1">
        <h2 className="text-base font-bold text-text-primary">Dose alerts in this browser{permission === "granted" && " are on"}</h2>
        <p className="mt-1 text-sm leading-relaxed text-text-secondary">
          {permission === "denied" && "Blocked. Allow notifications for this site in your browser settings to turn them on. "}
          {permission === "unsupported" && "This browser can't show alerts. "}
          Alerts only work while Ayuva is open in a tab, so keep a phone alarm for medicines you must not miss.
        </p>
      </div>
      {permission === "default" && (
        <Button className="shrink-0 self-start sm:self-auto" onClick={askForAlerts}>Turn on alerts</Button>
      )}
    </div>
  );
}
