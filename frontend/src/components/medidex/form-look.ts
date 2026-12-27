import { Droplet, Eye, Milk, Package, Pill, SprayCan, Syringe, Tablets, type LucideIcon } from "lucide-react";
import type { Tone } from "@/components/ui/tile";
import type { MedicineKind } from "@/types/medicine";

/** In the order of the filter in MediDex */
export const KINDS: { kind: MedicineKind; name: string; icon: LucideIcon; tone: Tone }[] = [
  { kind: "tablet", name: "Tablets", icon: Tablets, tone: "green" },
  { kind: "capsule", name: "Capsules", icon: Pill, tone: "blue" },
  { kind: "liquid", name: "Syrups and liquids", icon: Milk, tone: "violet" },
  { kind: "drops", name: "Drops", icon: Eye, tone: "blue" },
  { kind: "skin", name: "Creams and gels", icon: Droplet, tone: "violet" },
  { kind: "inhaler", name: "Inhalers", icon: SprayCan, tone: "orange" },
  { kind: "injection", name: "Injections", icon: Syringe, tone: "orange" },
  { kind: "other", name: "Other", icon: Package, tone: "blue" },
];

/** The same rules as FORM_KINDS in backend/main.py */
export function kindOf(form: string | undefined): MedicineKind {
  const name = (form ?? "").toLowerCase();
  if (/inject|infusion|syringe/.test(name)) return "injection";
  if (/inhal|nebuli|respule/.test(name)) return "inhaler";
  if (name.includes("drop")) return "drops";
  if (/cream|topical|ointment|lotion|shampoo|face wash|cleanser|hydrogel/.test(name)) return "skin";
  if (/syrup|suspension|liquid|solution|emulsion|mouthwash/.test(name)) return "liquid";
  if (name.includes("capsule")) return "capsule";
  if (name.includes("tablet")) return "tablet";
  return "other";
}

/** The icon and colour for a dosage form, the same everywhere a medicine is shown. */
export function formLook(form: string | undefined): { icon: LucideIcon; tone: Tone } {
  const kind = kindOf(form);
  return KINDS.find((one) => one.kind === kind)!;
}
