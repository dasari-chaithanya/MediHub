"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { checkMedicines } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { ChosenMedicine, SameName } from "@/types/medicine-safety";

/** Shows nothing unless the name is also sold in India for a different medicine. */
export default function SameNameWarning({ medicine, className }: { medicine: ChosenMedicine; className?: string }) {
  const { medicine_id, name } = medicine;
  const [found, setFound] = useState<{ name: string; others: SameName[] } | null>(null);

  useEffect(() => {
    if (name.trim().length < 4) return;
    let current = true;
    // Waits until the person stops typing
    const timer = setTimeout(() => {
      checkMedicines([{ medicine_id, name: name.trim() }])
        .then((result) => current && setFound({ name, others: result.medicines[0].same_name }))
        .catch(() => {}); // an extra warning: the page works without it
    }, 400);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [medicine_id, name]);

  if (!found || found.name !== name || found.others.length === 0) return null;
  return <SameNameNotice name={name} others={found.others} className={className} />;
}

export function SameNameNotice({ name, others, className }: { name: string; others: SameName[]; className?: string }) {
  return (
    <div role="status" className={cn("flex items-start gap-3 rounded-2xl bg-[#fef1e8] p-4 text-sm leading-relaxed text-text-primary", className)}>
      <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0 text-warning" />
      <div>
        <p className="font-bold">Other medicines use the name {name}</p>
        <ul className="mt-1">
          {others.map((other) => (
            <li key={other.product}>
              {other.product} is <span className="font-bold">{other.ingredient}</span> ({other.company})
            </li>
          ))}
        </ul>
        <p className="mt-1">Match the ingredient printed on your strip, not only the name.</p>
      </div>
    </div>
  );
}
