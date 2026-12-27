import React from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { TONES } from "@/components/ui/tile";
import { cn } from "@/lib/utils";
import { MedicineRecord } from "@/types/medicine";
import { formLook } from "./form-look";
import styles from "@/components/ui/motion.module.css";

export function MedicineCard({ medicine, order = 0 }: { medicine: MedicineRecord; order?: number }) {
  const { icon: Icon, tone } = formLook(medicine.dosage_form);

  return (
    <div className={styles.rise} style={{ "--order": order } as React.CSSProperties}>
      <Link
        href={`/medicines/${encodeURIComponent(medicine.medicine_id)}`}
        className={cn(styles.tile, "group flex h-full flex-col rounded-3xl border border-border bg-surface p-5")}
      >
        <div className="flex items-start gap-3">
          <span className={cn(styles.icon, "flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl", TONES[tone])}>
            <Icon className="h-5 w-5" />
          </span>
          <div className="min-w-0">
            <h3 className="text-base font-bold leading-snug text-text-primary">{medicine.product_name}</h3>
            <p className="text-xs font-medium text-text-secondary">{medicine.dosage_form}</p>
          </div>
        </div>
        {/* Never shortened: a hidden second ingredient is how medicines get mixed up. */}
        <p className="mt-4 text-sm leading-relaxed text-text-primary">{medicine.generic_composition || "Ingredients not listed"}</p>
        <div className="mt-auto flex items-end justify-between gap-3 pt-4">
          <span className="text-xs text-text-secondary">{medicine.manufacturer || "Maker not listed"}</span>
          <ArrowRight className="h-5 w-5 shrink-0 text-brand transition-transform group-hover:translate-x-1" />
        </div>
      </Link>
    </div>
  );
}
