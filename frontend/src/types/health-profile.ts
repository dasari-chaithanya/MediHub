export const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"] as const;

export interface EmergencyContact {
  name: string;
  relation: string;
  phone: string;
}

/** Lines of the emergency card that can be left off */
export type CardLine = "born" | "blood group" | "allergies" | "conditions" | "medicines" | "call";

export interface HealthProfile {
  date_of_birth: string | null;
  height_cm: number | null;
  weight_kg: number | null;
  blood_group: (typeof BLOOD_GROUPS)[number] | null;
  allergies: string[];
  no_known_allergies: boolean;
  /** Keys of the conditions list */
  conditions: string[];
  other_conditions: string[];
  medicines: string[];
  contacts: EmergencyContact[];
  hidden_on_card: CardLine[];
}

export type SavedHealthProfile = HealthProfile & { updated_at: string };

/** The part that can be sent back: the server sets the date itself */
export function editable(saved: SavedHealthProfile): HealthProfile {
  const profile: HealthProfile & { updated_at?: string } = { ...saved };
  delete profile.updated_at;
  return profile;
}

export interface HealthProfileReply {
  profile: SavedHealthProfile | null;
  /** Every condition that can be ticked, by key */
  conditions: Record<string, string>;
  /** What makes the adult limits on a label unsafe to rely on, such as "Under 18" */
  dose_risks: string[];
}

export interface EmergencyCard {
  lines: { label: string; text: string }[];
  updated_at: string;
  /** null when there is a problem */
  qr_svg: string | null;
  problem: string | null;
}

export interface FirstAidGuide {
  topic: string;
  title: string;
  signs: string | null;
  steps: string[];
  phone: { name: string; number: string } | null;
  sources: { title: string; url: string | null }[];
}
