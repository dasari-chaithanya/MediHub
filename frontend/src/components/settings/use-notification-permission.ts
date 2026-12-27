"use client";

import { useSyncExternalStore } from "react";

export type AlertPermission = NotificationPermission | "unsupported";

const listeners = new Set<() => void>();
const tellAll = () => listeners.forEach((listener) => listener());

function subscribe(listener: () => void) {
  listeners.add(listener);
  // Also notice when the person changes it in the browser's own settings
  let status: PermissionStatus | null = null;
  let stopped = false;
  navigator.permissions
    ?.query({ name: "notifications" })
    .then((found) => {
      if (stopped) return;
      status = found;
      status.addEventListener("change", listener);
    })
    .catch(() => {});
  return () => {
    stopped = true;
    listeners.delete(listener);
    status?.removeEventListener("change", listener);
  };
}

const read = (): AlertPermission => ("Notification" in window ? Notification.permission : "unsupported");

/** Whether this browser may show alerts, kept up to date. null until the page has loaded. */
export function useNotificationPermission(): AlertPermission | null {
  return useSyncExternalStore<AlertPermission | null>(subscribe, read, () => null);
}

export async function askForAlerts(): Promise<void> {
  await Notification.requestPermission();
  tellAll();
}
