/** One of Ayuva's medicines, or a name as the person typed it */
export interface ChosenMedicine {
  medicine_id?: string;
  name: string;
  /** Only known for a medicine that was found in MediDex */
  dosage_form?: string;
  generic_composition?: string;
}

/** Another medicine sold in India under the same brand name */
export interface SameName {
  ingredient: string;
  product: string;
  company: string;
}

export interface CheckedMedicine {
  name: string;
  medicine_id: string | null;
  /** Empty when Ayuva doesn't know what is in it */
  ingredients: string[];
  not_covered: string[];
  same_name: SameName[];
}

export type Severity = "Major" | "Moderate" | "Minor" | "Unknown";

export interface Clash {
  ingredients: [string, string];
  severity: Severity;
  reason: string | null;
  /** Pairs of medicine names */
  medicines: [string, string][];
  /** One of them is used on the skin, eye, ear or nose, but the list only has the swallowed form */
  outside_only: boolean;
}

export interface AllergyWarning {
  medicine: string;
  ingredient: string;
  /** As the person wrote it */
  allergy: string;
  how: "same" | "family" | "related";
  family: string | null;
}

export interface SafetyCheck {
  medicines: CheckedMedicine[];
  same_ingredient: { names: string[]; medicines: string[] }[];
  clashes: Clash[];
  /** Compared with the allergies in the person's health profile */
  allergies: {
    /** false when the profile says nothing about allergies */
    recorded: boolean;
    warnings: AllergyWarning[];
    /** Allergies that Ayuva doesn't know as a medicine */
    not_checked: string[];
  };
}

export interface LoggedDose {
  /** null for a dose ticked in Reminders */
  dose_id: string | null;
  medicine_name: string;
  amount: number | string;
  unit: string;
  taken_at: string;
}

export type DoseAnswer = "allergy" | "too_much" | "daily_limit" | "too_early" | "ask" | "not_enough" | "label_allows";

export interface DoseDecision {
  answer: DoseAnswer;
  wait_until: string | null;
  problems: { answer: DoseAnswer; text: string }[];
}
