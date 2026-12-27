"use client";

import React, { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import CanITakeIt from "@/components/medicine-safety/CanITakeIt";
import CheckTogether from "@/components/medicine-safety/CheckTogether";
import { ShieldArt } from "@/components/art/page-art";
import { PageHero } from "@/components/ui/page-hero";
import { cn } from "@/lib/utils";

const TABS = [
  { id: "together", name: "Check medicines together" },
  { id: "now", name: "Can I take it now?" },
] as const;

export default function MedicineSafetyPage() {
  return (
    <Suspense>
      <MedicineSafety />
    </Suspense>
  );
}

function MedicineSafety() {
  const params = useSearchParams();
  const medicineId = params.get("medicine");
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("together");

  return (
    <div className="mx-auto max-w-4xl space-y-6 pb-12">
      <PageHero
        title="Medicine Safety"
        text="See if your medicines clash, and if you can take the next dose yet. It can miss things, so ask your doctor or pharmacist too."
        art={<ShieldArt />}
      />

      <div className="relative grid grid-cols-2 rounded-2xl bg-surface-hover p-1.5" role="tablist">
        {/* Slides under the chosen tab */}
        <span
          aria-hidden="true"
          className={cn(
            "absolute inset-y-1.5 left-1.5 w-[calc(50%-6px)] rounded-xl bg-surface shadow-sm transition-transform duration-300 ease-out",
            tab === "now" && "translate-x-full"
          )}
        />
        {TABS.map(({ id, name }) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`tab-${id}`}
            aria-selected={tab === id}
            aria-controls={`panel-${id}`}
            onClick={() => setTab(id)}
            className={cn(
              "relative min-h-11 cursor-pointer rounded-xl px-3 py-2 text-sm font-bold leading-tight transition-colors sm:text-base",
              tab === id ? "text-brand-dark" : "text-text-secondary hover:text-text-primary"
            )}
          >
            {name}
          </button>
        ))}
      </div>

      {/* Both stay on the page, so switching tabs doesn't clear what was entered */}
      <div role="tabpanel" id="panel-together" aria-labelledby="tab-together" hidden={tab !== "together"}>
        <CheckTogether key={medicineId} firstMedicineId={medicineId} startWithMine={params.has("mine")} />
      </div>
      <div role="tabpanel" id="panel-now" aria-labelledby="tab-now" hidden={tab !== "now"}>
        <CanITakeIt />
      </div>
    </div>
  );
}
