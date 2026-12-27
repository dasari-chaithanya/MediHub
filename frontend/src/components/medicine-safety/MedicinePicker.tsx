"use client";

import React, { useEffect, useId, useState } from "react";
import { Plus, Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { fetchMedicines } from "@/lib/api";
import type { MedicineRecord } from "@/types/medicine";
import type { ChosenMedicine } from "@/types/medicine-safety";

const row = "w-full text-left py-3 px-4 text-sm transition-colors hover:bg-brand-light cursor-pointer";

/** Search Ayuva's medicines, or use the name as typed. */
export default function MedicinePicker({ label, onChoose }: { label: string; onChoose: (medicine: ChosenMedicine) => void }) {
  const id = useId();
  const [text, setText] = useState("");
  const [found, setFound] = useState<{ text: string; medicines: MedicineRecord[] } | null>(null);
  const typed = text.trim();

  useEffect(() => {
    if (typed.length < 2) return;
    let current = true;
    const timer = setTimeout(() => {
      fetchMedicines({ search: typed, limit: 6 })
        .then((page) => current && setFound({ text: typed, medicines: page.medicines }))
        .catch(() => current && setFound({ text: typed, medicines: [] }));
    }, 250);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [typed]);

  const choose = (medicine: ChosenMedicine) => {
    onChoose(medicine);
    setText("");
  };

  return (
    <div>
      <label htmlFor={id} className="block text-sm font-semibold text-text-primary mb-2">
        {label}
      </label>
      <div className="relative">
        <Search className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-brand" />
        <Input
          id={id}
          className="h-12 pl-11 text-base"
          placeholder="Such as Dolo 650 or warfarin 5 mg"
          autoComplete="off"
          value={text}
          maxLength={100}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && e.preventDefault()}
        />
      </div>
      {typed.length >= 2 && found?.text === typed && (
        <ul className="mt-2 overflow-hidden rounded-2xl border border-border divide-y divide-border animate-slide-up">
          {found.medicines.map((medicine) => (
            <li key={medicine.medicine_id}>
              <button
                type="button"
                className={row}
                onClick={() => {
                  const { medicine_id, product_name, dosage_form, generic_composition } = medicine;
                  choose({ medicine_id, name: product_name, dosage_form, generic_composition });
                }}
              >
                <span className="font-bold text-text-primary">{medicine.product_name}</span>
                <span className="block text-xs text-text-secondary">{medicine.generic_composition}</span>
              </button>
            </li>
          ))}
          <li>
            <button type="button" className={row} onClick={() => choose({ name: typed })}>
              <Plus className="inline w-3.5 h-3.5 mr-1.5" />
              Use &quot;{typed}&quot; as I typed it
            </button>
          </li>
        </ul>
      )}
    </div>
  );
}
