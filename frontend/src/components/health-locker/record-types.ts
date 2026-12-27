import { File, FileText, FlaskConical, ScanLine, ShieldPlus, Stethoscope, Syringe, type LucideIcon } from "lucide-react";
import type { Tone } from "@/components/ui/tile";
import type { HealthDocumentType } from "@/types/medicine";

/** Every kind of record, with the icon and colour it has everywhere. */
export const RECORD_TYPES: { type: HealthDocumentType; many: string; icon: LucideIcon; tone: Tone }[] = [
  { type: "Prescription", many: "Prescriptions", icon: FileText, tone: "green" },
  { type: "Lab Report", many: "Lab reports", icon: FlaskConical, tone: "blue" },
  { type: "Medical Report", many: "Medical reports", icon: Stethoscope, tone: "orange" },
  { type: "Scan / Imaging", many: "Scans", icon: ScanLine, tone: "violet" },
  { type: "Vaccination Record", many: "Vaccinations", icon: Syringe, tone: "green" },
  { type: "Insurance", many: "Insurance", icon: ShieldPlus, tone: "blue" },
  { type: "Other", many: "Other", icon: File, tone: "violet" },
];

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} bytes`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
