"use client";

import React, { useEffect } from "react";
import AccountTile from "@/components/settings/AccountTile";
import AlertsTile from "@/components/settings/AlertsTile";
import DataTile from "@/components/settings/DataTile";
import SecurityTile from "@/components/settings/SecurityTile";
import SetupHero from "@/components/settings/SetupHero";
import styles from "@/components/ui/motion.module.css";
import { useSetup } from "@/components/settings/use-setup";

const ALERTS_ID = "dose-alerts";

/** Brings the alerts tile into view and marks it, for the last setup step. */
function showAlerts() {
  const tile = document.getElementById(ALERTS_ID);
  if (!tile) return;
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  tile.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "center" });
  tile.focus({ preventScroll: true });
  tile.classList.add(styles.found);
  tile.addEventListener("animationend", () => tile.classList.remove(styles.found), { once: true });
}

export default function SettingsPage() {
  const { data, steps } = useSetup();

  useEffect(() => {
    // The home page links straight to the alerts
    if (window.location.hash === `#${ALERTS_ID}`) showAlerts();
  }, []);

  return (
    <div className="mx-auto max-w-6xl space-y-5 pb-12">
      <SetupHero steps={steps} onShowAlerts={showAlerts} />

      {/* Two columns, so a tile that opens doesn't leave a gap beside it */}
      <div className="grid items-stretch gap-5 lg:grid-cols-2">
        <div className="flex min-w-0 flex-col gap-5">
          <AccountTile order={1} />
          <AlertsTile id={ALERTS_ID} order={3} />
        </div>
        <div className="flex min-w-0 flex-col gap-5">
          <SecurityTile order={2} />
          <DataTile data={data} order={4} />
        </div>
      </div>
    </div>
  );
}
